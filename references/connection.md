# 连接与调用

- 服务由正在运行的 Fusion 桌面程序提供。查看首选项 → 常规 → API 中启用状态和**实际公布的完整 URL**。首选客户端里已经注册的服务。客户端前缀、端口和工具清单可能变化。不要硬编码端口或向公网开放。仅用户要求安装或调整时才改配置。
- 区分桌面会话、云端数据查询和远程 Compute。用户指定本机时不要把设计传到远程服务。若当前会话尚未加载已配好的服务，优先刷新工具或使用该客户端已有的 MCP 调用能力。仍不可用则报告具体缺口。
- 路径指向运行 Fusion 的机器。外部 Python 只准备参数、核查文件，内嵌 Python 执行 `adsk`。同一个 Fusion 会话串行操作，避免多个客户端同时修改或切换文档。

## 请求

以实时工具 schema 为准。当前版本可用的只读查询示例：

```json
{"queryType":"apiDocumentation","apiCategory":"class","searchPattern":"ExtrudeFeatures"}
```

查成员时将 `apiCategory` 设为 `member`，给出方法名和必要的命名空间过滤条件。需要看几何细节时可请求 `{"queryType":"screenshot","direction":"current","width":1400,"height":950}`。只读时不用改变方向的截图操作。需要电子设计时另查 `fusion_mcp_electronics_read` 的实际枚举。

向 `fusion_mcp_execute` 传递的最小工具参数如下。优先读取生成器的 JSON 作为对象传入，不要把 JSON 字符串再嵌套一层。

```json
{"featureType":"script","object":{"language":"python","readOnly":true,"script":"import adsk.core as c\ndef run(_context):\n    print(c.Application.get().version)\n"}}
```

- 每次发送自包含源码，不依赖上一次请求的变量、对象或函数。仅传送已审阅的代码。不要将用户文本拼进可执行语句；以安全序列化的值传入。使用显式异常，避免把有副作用的操作放在 assert 中。
- 只读脚本不执行重算、保存、导入、导出、命令行指令、相机移动和时间线回退。处于草图或特征编辑中时，先读活动命令，避免替用户确认或取消。
- 对自定义 Python 源可从 Skill 根目录运行 `python -B -c "from scripts.prepare import preflight; from pathlib import Path; import sys; preflight(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))" script.py`。它检查语法与入口，不构成沙箱或安全证明。

## 如何判读返回值

先排除传输错误及 MCP `isError=true`，再解析 `content` 中的 text JSON。脚本要有 `success=true`，其 `message` 包含打印结果；配套脚本每行打印一条 JSON。缺少预期行、输出截断、错误消息或空结果都需要进一步检查。图像响应按实际内容处理，不要把敏感文档标识、许可数据或原始回执写进公共仓库。

超时后查询打开的文档、历史末端、实体和导出路径。记录失败的操作、参数、错误类型与堆栈。核实目标后只补做缺失步骤。不要自动撤销、重启或反复提交。

[Autodesk 桌面 MCP](https://help.autodesk.com/cloudhelp/ENU/ADSKMCP-FusionDesktopMcp/files/ADSKMCP_FusionDesktopMcp_autodesk_fusion_mcp_server_html.html) · [Fusion API](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/)
