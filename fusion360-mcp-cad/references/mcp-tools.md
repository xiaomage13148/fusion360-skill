# 当前 Fusion MCP 适配注意事项

以下针对 `fusion_mcp_read` / `fusion_mcp_execute` / `fusion_mcp_update` 风格的服务。工具名称、参数和限制以实时 schema 为准。

## 升级后只读复核

1. 用 Read 的 `document` + `operation="open"` 从已打开列表找 `isActive`，记录文档身份和 `isModified`。Execute 的同名操作会实际打开文件。再读 `activeCommand`，返回顶层 `isDefaultCommand=true` 的选择命令表示空闲；遇到交互命令时保留用户输入。
2. 核对当前脚本说明和所用 API。用 `apiDocumentation` 查成员时，宽泛查询可能只返回部分匹配。漏项时按单个成员和所属类重查，继承属性查基类，例如 `BaseComponent.bRepBodies`。
3. 需要复查版本与设计状态时，读取 [只读检查脚本](../scripts/inspect_design.py) 全文，以 `featureType="script"` 提交，设置 `object.script` 为源码、`object.readOnly=true`。脚本依赖 Fusion 内置的 `adsk`，不在本机命令行直接运行。只需查询版本时可仅读取 `Application.version`。
4. 解析 `message` 内的 JSON 并复读活动文档。若返回 `no_active_design`，先核对活动产品，不能当作空设计。核对前后文档与修改标记，变化时重新定位。需要截图时用 `direction="current"`，宿主可能已将 PNG 转为图像内容块。

`rootOnly` 仅统计根组件直属 B-Rep 和草图，有子实例时按任务另查。时间线按返回条目计数，不展开组，最多附前 5 条警告或错误。直接建模时跳过时间线。结果反映当前状态，不触发重算，也不证明写入能力。

## 脚本与响应

默认提交 Python，入口为 `def run(_context: str):`，`print()` 输出随执行结果返回。当用户明确要求且服务支持 TypeScript 时，使用顶层语句和 `adsk.log()`，结构化输出可用 `adsk.result`。不要为绕过脚本错误切换语言。

根据真实响应解析外层 MCP `isError`、文本内的 JSON 和业务 `success`。失败前的输出也可能保留在 `message` 中。日志和序列化结果合计有大小限制，优先返回汇总与少量异常。

对纯测量脚本使用服务提供的只读标记。只读脚本不创建、修改或删除几何，不通过文本命令绕过限制。改相机、隐藏草图或切换可见性也可能改变会话状态，应与只读几何测量分开，并按需恢复视图。

当前服务要求 Python 的 `run` 内不捕获异常，保留 traceback。交互对话框打开时允许纯只读脚本；需写入时等用户结束命令，再核对目标。

## 状态与恢复

- 修改前检查活动文档和交互命令；用户正在编辑时，不自动取消其未完成输入。只读检查能否执行以当前服务约束为准。
- undo 作用于活动文档最近一次已提交事务。一次脚本调用与事务数的关系尚未通过本仓库的真实建模测试，不保证“一次 undo 恰好恢复一步”。
- `canUndo` 只说明有可撤销事务，不说明它属于本次操作。报错或超时后先读取状态，再依 [恢复流程](error-recovery.md) 决定动作。
- 文档切换、用户手动修改、重连后重新确认目标与引用；不并发重发修改。
- 保存、关闭和导出遵守工具的具体授权字段和用户意图，不将用户未做出的确认填为 true。

## 接入诊断

优先复用宿主连接。桌面内置服务默认端点为 `http://127.0.0.1:27182/mcp`，端口以 Fusion 首选项为准。可选 `scripts/check_mcp_server.py` 仅诊断其明确支持的 Streamable HTTP 子集，不支持 stdio、旧式 HTTP+SSE 双端点、OAuth 或服务端向客户端发起的 RPC。

版本相同不保证 schema 不变；以实际工具定义为依据。schema 快照可用于维护对比，不默认加载进建模上下文。若当前服务说明已覆盖本文件所有有效信息，可删除本文件并同步更新索引。
