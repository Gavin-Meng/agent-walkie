# 场景、权限和客户端

结合真实需求选择流程。主入口读取原始指令，只有明确场景才加载所需 Skill。
用户可用 Ask、Iterate、Debug、Verify 等显式前缀，也可以用自然表达。
一个任务可以带两个明确场景，例如以下指令。

~~~text
Ask: 解释 parse_v2(42) 的返回值；然后 Debug: 复现 E503，先不要修改代码。
~~~

识别结果、文本优化结果和执行授权各自独立。支持的普通任务在内联预览中
点一次 **Send**，控制操作需核对具体线程 ID，涉及中断时还显示 turn ID。

| 场景 | 适用和执行边界 | 验收与 Skill |
| --- | --- | --- |
| Ask | 技术问题，可按需读取代码和日志 | 给出有来源的解释，walkie-ask |
| Plan | 需求和设计，保留未决事项 | 复核约束与方案，当前按原文交付 |
| Build | 明确获准实现的变更 | 检查改动范围，当前按原文交付 |
| Iterate | 沿用当前会话和仍有效的约束 | 只改请求部分，walkie-iterate |
| Debug | 先找原因，修复取决于明确请求 | 复现和复测证据，walkie-debug |
| Review | 筛查 diff、风险和缺陷 | 有具体位置和依据，当前按原文交付 |
| Verify | 运行所要求的检查 | 命令、结果与缺失证据，walkie-verify |
| Control | 列表、定位、续作和中断 | 原生会话 ID、turn ID 与事件 |
| General | 目标或场景无法可靠识别 | 保留文本。显式发送命令可生成任务预览 |

场景权限通过发送给 harness 的任务范围表达。实际工具权限、沙箱以及
命令或文件审批仍由原生客户端配置决定。Control 的校验在 Walkie 内完成，
审批请求回到原生客户端。暂停和中断语义不同，暂停提示改用明确支持的动作。
Codex 的 `turn/start.sandboxPolicy` 覆盖设置会延续到后续 turn，
因此 Walkie 提交任务时沿用当前沙箱。Ask 验收在原生只读沙箱中执行。
[Codex App Server 协议](https://learn.chatgpt.com/docs/app-server)

## 能力矩阵

| 能力 | Codex CLI | Claude Code |
| --- | --- | --- |
| 发现历史会话 | 实测目录限定、真实线程 | SDK 接口与代码已查 |
| 发送和恢复 | 实测已有线程，旧上下文复用 | CLI 登录失败，成功调用待验证 |
| 执行状态 | 同一 App Server 的动态状态和真实事件 | SDK 可读自己发起的流，外部活动待查 |
| 中断 | 实测指定线程、指定活跃 turn、原生 interrupted | SDK 支持其自身连接的 interrupt，待验证 |
| 暂停 | 当前协议保留中断语义 | 未验证 |
| 审批 | 原生面板处理，Walkie 显示状态 | 保留原生模式，适配待完成 |
| Skills | 工作流提示按需加载，支持标准文件导出 | 支持文件导出，运行态待验证 |

Claude Code 是下一个 P0 目标。Kimi Code、OpenCode 的公开接口和
导出位置已核查，P1 连接仍待验证。模型供应方可以由各个 harness 配置。

~~~bash
agent-walkie skills --client codex --project /path/to/project
agent-walkie skills --client claude --project /path/to/project --name walkie-debug --install
~~~

省略 **--install** 只生成目录和文件路径。四个客户端共用同一套
SKILL.md。Walkie 发任务时只读取选中的正文，安装文件供原生客户端发现，
两条路径都保留当前用户和 Agent 的权限。

[复用证据](../REUSE.md) · [架构与边界](architecture.md) · [实验记录](optimizer-validation.md)
