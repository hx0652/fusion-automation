import re


def run(_context):
    app, doc, d = target()
    old, new = CONFIG["before"], CONFIG["mm"]
    inspect_plate(d, old, True)
    # 先扩大包络、缩小孔和圆角，最后收缩包络，避免中间状态让孔重叠。
    plan = (
        "PlateLength",
        "PlateWidth",
        "BoreDia",
        "CornerRadius",
        "EdgeOffset",
        "PlateThickness",
    )
    first = [k for k in plan[:4] if (new[k] > old[k]) == (k in plan[:2])]
    changes = [
        k
        for k in first + list(plan[4:]) + [k for k in plan[:4] if k not in first]
        if new[k] != old[k]
    ]
    for k in changes:
        expression = d.userParameters.itemByName(k).expression.strip()
        require(
            re.fullmatch(r"[0-9]+(?:[.,][0-9]+)?\s*mm", expression),
            "非简单毫米表达式，保留原设计意图 " + k,
        )
    for k in changes:
        d.userParameters.itemByName(k).expression = str(new[k]) + " mm"
    require(d.computeAll(), "重建失败")
    emit(inspect_plate(d, new, True))
