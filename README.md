# Fusion Automation

用自然语言驱动 Autodesk Fusion 桌面版，把尺寸、孔位和设计历史保存在可编辑的零件里。适用于已接入 Autodesk 官方本地 MCP 的 Codex、Claude Code 和 Antigravity。操作指南使用中文，代码和字段保留 Fusion 原名。

## 从一次只读检查开始

1. 打开 Fusion，在首选项 → 常规 → API 中查看本地 MCP 的实际地址，按 [Autodesk 说明](https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-FusionDesktopMcp/files/ADSKMCP_FusionDesktopMcp_connecting_to_the_fusion_mcp_server_html.html) 接入客户端。
2. 通过 CC Switch 的 Skills 管理安装本仓库根目录的 Skill，选择需要的客户端。也可以将整个目录作为一个 Skill 安装。保留 scripts 和 references 的相对位置。安装 Skill 本身不会启用服务器。
3. 打开一个设计，在客户端新会话中试用以下请求。

> 使用 fusion-automation 只读检查当前 Fusion 文档。列出用户参数、未完全约束草图和异常特征，按毫米报告根组件实体范围，不改变模型或视图。

需要新建时可以这样说：

> 在新文档中建 120 × 80 × 10 mm 的 6061 安装板，四个 Ø6.5 通孔，孔心距相邻边 10 mm，四角 R3。用参数驱动，检查改长后孔位是否跟随，恢复尺寸，再导出本地 F3D 和 STEP 到本次工作目录并重新导入核对。

## 内置工具

[SKILL.md](SKILL.md) 是智能体入口。[能力表](capabilities.yaml) 区分实测功能、特定失败和待复核任务。外部 Python 3.10+ 仅使用标准库。运行 `python -B scripts/prepare.py inspect` 会输出官方 MCP 工具所需的 JSON。由智能体将它传给 `fusion_mcp_execute`，Fusion 内嵌 Python 才能执行其中的 adsk 代码。

| 模式 | 适用范围 | 影响 |
| --- | --- | --- |
| inspect | 当前设计 | 只读，分页提示 |
| plate | 参数化 6061 底座 | 新建文档 |
| check | 同一底座几何族 | 只读测量 |
| change | 同一底座几何族 | 校验旧尺寸后改参 |
| export | 当前设计 | 按所选格式写入新文件 |
| roundtrip | 同一底座的 F3D 和 STEP | 重新导入副本，回放原生特征 |

[真机操作与判据](references/plate.md) · [通用几何建模](references/modeling.md) · [交付验证](references/delivery.md) · [工程任务范围](references/engineering.md)

本地测试运行 `python -B -m unittest discover -s tests -v`。离线测试覆盖请求与参数校验，无法取代真机几何验证。装配、仿真和制造等能力要按具体任务实测。

## 设计参考

- [giorberr/fusion-skill](https://github.com/giorberr/fusion-skill) 提供了按运行时 API、文档上下文和实际几何组织工作的方法。
- [MkGut/fusion-master-skill](https://github.com/MkGut/fusion-master-skill) 启发了脚本入口预检、改参复测和独立尺寸检查。
- [wzyn20051216/solidworks-automation-skill](https://github.com/wzyn20051216/solidworks-automation-skill) 启发了按证据记录能力、区分执行与验收的做法。

本仓库独立编写，基于 Fusion 的桌面 API 实现，无需 SolidWorks、额外 MCP 服务或硬编码的本地端口。
