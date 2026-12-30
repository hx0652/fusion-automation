# 四孔安装底座的可重复算例

仅在需要此几何族时使用。其余模型依据 [建模方法](modeling.md) 开发。脚本需要 Fusion 桌面官方 MCP 支持 Python 脚本，外部准备器使用 Python 3.10+ 标准库。每条命令从 Skill 根目录运行，**每条命令的标准输出分别作为一次 `fusion_mcp_execute` 的工具参数**。按步骤解析返回值，勿一次性提交整组写请求。准备器不发起网络请求。

## 参数

`--mm L W T D E R` 依次为长度、宽度、厚度、孔直径、孔心边距和四角半径，全部为毫米。使用 XY 平面，底面左下理论尖角为原点，厚度沿 +Z。孔位取两组 X 和 Y 的笛卡尔积。要求 E ≥ R、E > D/2、min(L,W) > 2E + D。底座材料为普通 6061。算例专用约束不能替代负载、强度或加工规范校核。

## 顺序

1. `python -B scripts/prepare.py inspect`。记录原文档的活动状态。检查指令为只读时到此停止。
2. `python -B scripts/prepare.py plate --mm 120 80 10 6.5 10 3`。在新文档内建立两张完全约束草图和三项实体特征，执行后取得新文档的 `guard`。不会自动保存。再次 inspect 核对目标。下文 PowerShell 变量 `$doc` 取该返回值原文，`$stem` 为确认过的绝对文件主名，父目录须存在且文件主名不含点。别从其他会话复制标识。
3. `python -B scripts/prepare.py check --document "$doc" --mm 120 80 10 6.5 10 3`。只读核对几何、材料、参数与时间线。预期孔心 X 为 10/110，Y 为 10/70，体积约 94595.420443 mm³。
4. 需要验证联动时，仅对临时新件或授权副本依次执行以下两次。先确认前一次返回的实体满足新参数，再恢复。第二组设计故意使孔半径和外圆角半径均为 4 mm。检查器依据圆柱面方向和圆边类型区分它们。

```powershell
python -B scripts/prepare.py change --document "$doc" --before 120 80 10 6.5 10 3 --mm 150 90 12 8 12 4
python -B scripts/prepare.py change --document "$doc" --before 150 90 12 8 12 4 --mm 120 80 10 6.5 10 3
```

5. `python -B scripts/prepare.py export --document "$doc" --stem "$stem" --formats f3d step`。仅按用户要求指定格式，已有文件会报错。核实目标文件本轮新增和大小。
6. `python -B scripts/prepare.py roundtrip --document "$doc" --stem "$stem" --mm 120 80 10 6.5 10 3 --formats f3d step`。本例检查两种格式。只导出 STEP 时，导出和回读两条命令均只传 `--formats step`，只核对该格式的记录。先核对源设计，依次导入独立副本。F3D 时间线移动到第 2、4、5 项，面数应为 6、10、14。每个通过的临时副本在同一次调用内关闭且不保存，保留源设计。结果应有两条 verified 记录。中途失败先核查当前活动文档，不能把副本当成源件。

## 判据

体积为 `(L*W - (4-π)*R² - π*D²)*T`。算例要求长度偏差 ≤ 0.00001 mm，体积偏差 ≤ 0.001 mm³；用于检查此解析几何的数值一致性，不是加工公差。若其他导入器拆分了圆柱面，拓扑检查可能拒绝几何等价的实体，需独立核实。新件、修改和回放都要按实际结果检查，禁止放宽误差掩盖失败。
