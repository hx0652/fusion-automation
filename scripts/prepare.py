"""生成 Fusion 官方 MCP 的工具参数，不连接服务，不执行生成的代码。"""

import argparse
import ast
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = {
    "inspect": ("inspect_design",),
    "plate": ("plate_geometry", "make_plate"),
    "check": ("plate_geometry", "check_plate"),
    "change": ("plate_geometry", "change_plate"),
    "export": ("export_design",),
    "roundtrip": ("plate_geometry", "roundtrip"),
}
FIELDS = (
    "PlateLength",
    "PlateWidth",
    "PlateThickness",
    "BoreDia",
    "EdgeOffset",
    "CornerRadius",
)


def valid_dims(values):
    if len(values) != 6 or not all(math.isfinite(v) and v > 0 for v in values):
        raise ValueError("需要六个正的有限毫米数值")
    length, width, _, diameter, margin, radius = values
    if (
        margin <= diameter / 2
        or margin < radius
        or min(length, width) <= 2 * margin + diameter
    ):
        raise ValueError(
            "示例限孔心位于角圆弧中心线以内或线上，孔之间、孔与板边必须有余量"
        )
    return dict(zip(FIELDS, values))


def preflight(src):
    tree = ast.parse(src, filename="<fusion-payload>")
    compile(tree, "<fusion-payload>", "exec")
    entries = [
        n
        for n in tree.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "run"
    ]
    if len(entries) != 1 or isinstance(entries[0], ast.AsyncFunctionDef):
        raise ValueError("必须有且仅有一个顶层同步 run 函数")
    a = entries[0].args
    if (
        len(a.args) != 1
        or a.defaults
        or a.vararg
        or a.kwarg
        or a.kwonlyargs
        or a.posonlyargs
    ):
        raise ValueError("run 需要恰好一个普通位置参数")
    if any(isinstance(n, ast.Assert) for n in ast.walk(tree)):
        raise ValueError("脚本请使用显式异常，避免断言在优化模式被跳过")


def prepare(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for key in ACTIONS:
        p = sub.add_parser(key)
        if key in ("plate", "change", "check", "roundtrip"):
            p.add_argument(
                "--mm",
                nargs=6,
                type=float,
                required=True,
                metavar=("L", "W", "T", "D", "E", "R"),
            )
        if key in ("change", "check", "export", "roundtrip"):
            p.add_argument("--document", required=True, help="inspect 返回的 guard 值")
        if key == "change":
            p.add_argument("--before", nargs=6, type=float, required=True)
        if key in ("export", "roundtrip"):
            p.add_argument(
                "--stem",
                type=Path,
                required=True,
                help="Fusion 主机上的绝对路径，不含扩展名",
            )
            p.add_argument(
                "--formats", required=True, nargs="+", choices=["f3d", "step"]
            )
    args = parser.parse_args(argv)
    config = {}
    if hasattr(args, "document"):
        if not args.document.strip():
            raise ValueError("目标文档不能为空")
        config["guard"] = args.document
    if hasattr(args, "mm"):
        config["mm"] = valid_dims(args.mm)
    if hasattr(args, "before"):
        config["before"] = valid_dims(args.before)
    if hasattr(args, "stem"):
        stem = args.stem
        if (
            not stem.is_absolute()
            or stem.suffix
            or not stem.name
            or not stem.parent.is_dir()
        ):
            raise ValueError("需要已有文件夹内无扩展名的绝对路径")
        formats = args.formats
        if len(set(formats)) != len(formats):
            raise ValueError("格式重复")
        config["files"] = {fmt: str(stem.with_suffix("." + fmt)) for fmt in formats}
        for v in config["files"].values():
            path = Path(v)
            if args.action == "export" and (path.exists() or path.is_symlink()):
                raise FileExistsError(v)
            if args.action == "roundtrip" and (
                not path.is_file() or not path.stat().st_size
            ):
                raise ValueError(v)
    parts = ["CONFIG = " + repr(config)]
    for mod in ("common", *ACTIONS[args.action]):
        parts.append((HERE / "fusion" / (mod + ".py")).read_text(encoding="utf-8"))
    src = "\n\n".join(parts)
    preflight(src)
    return {
        "featureType": "script",
        "object": {
            "language": "python",
            "readOnly": args.action in {"inspect", "check"},
            "script": src,
        },
    }


if __name__ == "__main__":
    print(json.dumps(prepare(None), ensure_ascii=True))
