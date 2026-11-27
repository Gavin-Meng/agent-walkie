# Agent Walkie 竞品源码调研

核查时间是 2026-11-27 下午（Asia/Shanghai）。八个用户给出的地址均返回
公开仓库。通过 GitHub 元数据查默认分支、提交、发布记录、Issues 和 PR，
随后下载对应提交的源码快照。下面的源码链接固定到本次审阅的提交。

## 能力矩阵

| 项目 | 语音入口 | 已有会话 | 事件或硬件 |
| --- | --- | --- | --- |
| Voxt / SGLang-Omni | Dictation、文件 CLI、ASR HTTP | 语音应用内历史 | macOS 热键与录音状态 |
| T3 Code | 进编辑框的听写 | 导入或 ACP 加载 | CLI、MCP、WebSocket |
| Qwen Audio Agent | 实时通话、本地和远端模型 | ACP 任务与续作 | 任务事件、输入和审批 |
| Nexting | Host PTT、设备音频 | 多 Agent 远控 | 按键、状态、屏显 |
| AgentDeck | Apple Speech、唤醒 | 观察、选中、投递 | App、WebSocket、HID |
| Anya | 设备语音 | 原生/ACP 会话加载 | 设备、审批和流事件 |
| Heard | TTS 反馈 | 监听现有 Agent | Hook、桌面观察、语音总结 |
| Handy | 热键、CLI、离线 ASR | 转录历史 | 转录 hook |

## 逐项源码与试跑

### Voxt / SGLang-Omni

- **版本与维护。** Apache-2.0。HEAD 0f70d9c，稳定 Voxt 发布
  voxt-v2.1.4，另有 2.1.5 beta。Voxt 2 要求 Apple silicon 和
  macOS 15 起。旧 hehehai/voxt 已指向该目录。
  [发布记录](https://github.com/sgl-project/sglang-omni/releases/tag/voxt-v2.1.4) ·
  [系统要求](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/README.md#requirements) ·
  [实时预览 PR #4740](https://github.com/sgl-project/sglang-omni/pull/4740)
- **输入与结果。** 原生热键驱动录音状态。v2.1.4 标签中也存在
  **Voxt transcribe --format txt FILE** 对已运行的 App 调 Unix socket，
  有可读退出码和标准输出。可用作 Mac 文件转录适配器。未在公开源码找到
  稳定的通用外部麦克风 start/stop/cancel RPC 契约。SGLang-Omni 服务
  独立暴露 **POST /v1/audio/transcriptions** 接收已有音频。
  [转录 CLI](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/transcribe_cli.go) ·
  [v2.1.4 CLI](https://github.com/sgl-project/sglang-omni/blob/voxt-v2.1.4/Voxt/transcribe_cli.go) ·
  [录音热键](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/session_hotkeys.go) ·
  [ASR 服务实现](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/sglang_omni/serve/transcriptions.py)
- **实测。** Go 1.27.1 在 Linux 通过 internal/fileasr 和 internal/hotkey
  两个包的测试。文件转录套件包含实际 Unix socket 输入和回传、合法性及
  短音频测试。Voxt 的 macOS 音频采集、权限和 UI 未运行。
  [文件转录测试](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/internal/fileasr/fileasr_test.go)

### T3 Code

- **版本与维护。** MIT。HEAD 8124f2e，稳定 0.1.13，已发布 0.1.14 nightly。
  本次核查包含工作树绑定前状态可能挂起的 Issue 以及回滚重试修复 PR。
  [Release 0.1.13](https://github.com/pingdotgg/t3code/releases/tag/v0.1.13) ·
  [#44106](https://github.com/pingdotgg/t3code/issues/44106) ·
  [#44109](https://github.com/pingdotgg/t3code/pull/44109)
- **管理接口。** 外部 OAuth MCP 具备线程列表、读取、启动、发送、停止和事件
  订阅，操作范围受访问授权限制。主机 CLI 有 thread list/show/send 等。
  onboarding 从磁盘扫描 Codex、Claude Code 和 Pi 历史并导入近期会话。
  ACP 提供者也可列出并导入其会话。导入受近期窗口、消息裁剪和来源兼容性限制。
  [MCP 和 CLI](https://github.com/pingdotgg/t3code/blob/8124f2e9735059afc190ae4a1d418efb41d9b5fb/docs/user/outside-agents.md) ·
  [导入限制](https://github.com/pingdotgg/t3code/blob/8124f2e9735059afc190ae4a1d418efb41d9b5fb/docs/user/welcome-page.md) ·
  [Codex provider](https://github.com/pingdotgg/t3code/blob/8124f2e9735059afc190ae4a1d418efb41d9b5fb/apps/server/src/orchestration-v2/Adapters/CodexAdapterV2.ts)
- **语音与试跑。** 已有听写、术语字典和本地/远端 ASR，默认把文本填入草稿。
  校验 v0.1.13 Linux 包 SHA256 后，在临时目录启动 loopback 服务，UI 返回
  HTML，创建项目后 thread list 返回真实空列表。这次未实测 OAuth 或外部会话
  导入。该版本运行时拒绝一个帮助中列出的启动标志，去掉该标志后启动成功。
  [听写文档](https://github.com/pingdotgg/t3code/blob/8124f2e9735059afc190ae4a1d418efb41d9b5fb/docs/user/voice-input.md)

### Qwen Audio Agent

- **版本与维护。** Apache-2.0。HEAD e43cf3f，最新正式发布 2.1.0。源树支持
  Linux 构建，检查的 2.1.0 Release 资产主要面向 macOS 和 Windows。
  审阅了被新轮次覆盖的审批请求和 Google Live 音频取消修复。
  [2.1.0](https://github.com/QwenAudio/qwen-audio-agent/releases/tag/v2.1.0) ·
  [#610](https://github.com/QwenAudio/qwen-audio-agent/pull/610) ·
  [#611](https://github.com/QwenAudio/qwen-audio-agent/issues/611) ·
  [#612](https://github.com/QwenAudio/qwen-audio-agent/pull/612)
- **架构与实测。** 前台通话和后台执行分离。Gateway 为语音连接管理异步任务、
  ACP/A2A backend、会话注册、续作、审批和取消。Codex 与 Claude 是外部 ACP
  驱动。运行选定注册、任务协调、审批套件，在补齐锁定的 Node 依赖后
  **27/27** 通过。覆盖重连重发待处理输入、取消和防止审批串会话。
  这组运行通过源码测试验证语义，未开启供应商实时语音服务。
  [架构](https://github.com/QwenAudio/qwen-audio-agent/blob/e43cf3f3a4c9c89c2f3cc211fe26ebf27a171da5/docs/architecture/overview.md) ·
  [状态注册](https://github.com/QwenAudio/qwen-audio-agent/blob/e43cf3f3a4c9c89c2f3cc211fe26ebf27a171da5/server/src/backend/adapters/acp/session-registry.mjs) ·
  [任务协调](https://github.com/QwenAudio/qwen-audio-agent/blob/e43cf3f3a4c9c89c2f3cc211fe26ebf27a171da5/server/src/orchestration/session-task-coordinator.mjs)

### Nexting

- **版本与维护。** HEAD 3acb2c1，仓库 MIT，Devices SDK Apache-2.0。
  公共设备导出为 0.4.0-experimental.1。发布资产含 mac-0.2.46、
  Windows 0.5.5 测试版、Android 3.1.10。公开源树包含硬件、Agent Bridge、
  插件、协议和参考实现。完整 macOS/Windows Host 的实现与授权需单独核验。
  [发布记录](https://github.com/Nexting-ai/nexting/releases) ·
  [SDK 导出 PR #41](https://github.com/Nexting-ai/nexting/pull/41) ·
  [Windows 运行问题 #45](https://github.com/Nexting-ai/nexting/issues/45)
- **协议与实测。** 官方 Codex 集成已覆盖会话、审批和流事件。SDK 中
  approval/1 用一次性、有 TTL 的许可，status/1 表示多个 Agent 槽位，
  voice/1 控制 Host 麦克风的开始、结束、取消。device-audio/1 单独传设备的
  麦克风音频，有流控和取消。运行参考 JS 套件，**64/64** 通过。
  [Codex 官方集成指南](https://nexting.ai/doc/sdk/codex) ·
  [协议、C99/JS 实现与向量](https://github.com/Nexting-ai/nexting/tree/3acb2c1ec7affa84fda6e7acce76bace98cdb2ab/devices)

### AgentDeck

- **版本与维护。** 给定地址 leonj1/agentdeck 是 MIT fork，HEAD df89c43。
  GitHub Release 列表为空，PR #1 去掉 fork 的 Actions。原项目
  puritysb/AgentDeck 在这次核查时已有 npm-v2.1.5 发布，版本边界需按平台看。
  [Fork PR](https://github.com/leonj1/agentdeck/pull/1) ·
  [原项目版本记录](https://github.com/puritysb/AgentDeck/releases/tag/npm-v2.1.5) ·
  [发布状态](https://github.com/puritysb/AgentDeck/blob/20dbbdb474b79df27f916a1c8fe3272aac3186c2/RELEASING.md)
- **重叠点。** 有本地语音、会话聚合、终端投递、WebSocket 状态和 D200H HID。
  原项目已发布面向观察到的 Claude Code 终端会话的听写投递。复用时要按
  App Server、Hook 和各终端投递路由分别核验，不能从一个设备的展示推导所有
  后端的原生控制能力。未运行厂商固件、Apple 客户端或实体设备。
  [语音说明](https://github.com/leonj1/agentdeck/blob/df89c43ed165fa33c0bf53ab03a27a4276c6d6a6/docs/voice-setup.md) ·
  [状态聚合](https://github.com/leonj1/agentdeck/blob/df89c43ed165fa33c0bf53ab03a27a4276c6d6a6/apple/AgentDeck/Daemon/Session/SessionAggregator.swift) ·
  [HID](https://github.com/leonj1/agentdeck/blob/df89c43ed165fa33c0bf53ab03a27a4276c6d6a6/bridge/src/d200h/hid-protocol.ts)

### Anya

- **版本与维护。** HEAD d5878e3，最新 v0.1.18 有 macOS 和 Windows 包。
  核查时 Issues、PR 列表为空，GitHub license 元数据为空，源码无顶层许可证；
  源码作为接口调研参考，复制前需确认授权。
  [v0.1.18](https://github.com/DivXPro/Anya/releases/tag/v0.1.18) ·
  [仓库元数据](https://api.github.com/repos/DivXPro/Anya)
- **重叠点。** ESP32 设备配套桌面应用，支持真实会话发现和恢复。Codex
  Adapter 内有 LoadSession、ListAgentSessions、native thread/resume
  及 App Server 事件处理。Linux 通过了 internal/acp 与
  internal/acp/agentsessions 两个 Go 包。桌面程序和设备未运行。
  [Codex adapter](https://github.com/DivXPro/Anya/blob/d5878e31e9b45f170e24c72af472f9cbacfde8f1/desktop/internal/acp/adapters/codex.go) ·
  [设备与会话说明](https://github.com/DivXPro/Anya/blob/d5878e31e9b45f170e24c72af472f9cbacfde8f1/README.md)

### Heard

- **版本与维护。** Apache-2.0，HEAD f544507。最新 macOS 包 v2.0.16。
  核查时存在语音播放失败后 worker 退出的修复 PR。
  [v2.0.16](https://github.com/heardlabs/heard/releases/tag/v2.0.16) ·
  [#67](https://github.com/heardlabs/heard/pull/67)
- **反馈与实测。** Hook 与 Codex App 观察器把已有会话事件转成语音反馈。
  可作为完成、失败或待操作时的反馈参考。未找到从麦克风定位会话并提交任务的
  对应接口。Linux 跑了 Codex adapter 和 Codex App observer 套件，
  **23/23** 通过。macOS 托盘和播放未运行。
  [Codex Hook](https://github.com/heardlabs/heard/blob/f544507baf6a1803369f1aa74a62f1ce8eebff70/docs/codex.md) ·
  [桌面观察器](https://github.com/heardlabs/heard/blob/f544507baf6a1803369f1aa74a62f1ce8eebff70/heard/codex_app.py)

### Handy

- **版本与维护。** MIT，HEAD e95d488，稳定 v0.10.2。有 macOS、Windows
  和 Linux 发布。核查了本地后处理路径和 PulseAudio 录音修复。
  [v0.10.2](https://github.com/cjpais/Handy/releases/tag/v0.10.2) ·
  [#2576](https://github.com/cjpais/Handy/issues/2576) ·
  [#2579](https://github.com/cjpais/Handy/pull/2579)
- **输入与结果。** CLI 的 toggle-transcription 和 cancel 控制已运行的实例。
  可选转录命令 hook 通过 stdin 接收文本、通过 stdout 返回要粘贴的文本。
  这个接口适合桥接听写结果，需要另行处理关联、回传和用户确认语义。
  本次检查源码，未运行 Handy GUI。
  [CLI 与集成](https://github.com/cjpais/Handy/blob/e95d488805ed95268f5f0e7482b806c4d9851d51/README.md) ·
  [转录 hook](https://github.com/cjpais/Handy/blob/e95d488805ed95268f5f0e7482b806c4d9851d51/src-tauri/src/transcription_hook.rs) ·
  [结果 CLI 讨论](https://github.com/cjpais/Handy/discussions/1854)

## 跨 Agent 协议与已有产品

- **ACP** 定义初始化、可选的 session/list 和历史 load/resume 能力，以及
  session/prompt、session/update、取消与请求权限。它是很好的后端扩展接口。
  客户端必须按具体 Agent 宣告的能力使用，已有运行进程的接管及工作目录范围
  仍需分别验证。[ACP v1 session setup](https://agentclientprotocol.com/protocol/v1/session-setup) ·
  [ACP session list](https://agentclientprotocol.com/protocol/v1/session-list)
- **Codex App Server** 提供 thread/list、thread/read、thread/resume、
  turn/start、运行事件和原生审批。本次用 0.172.0 生成的 schema 验证字段，
  并通过真实持久化会话验证。Unix socket 需要 WebSocket，stdio 使用 JSONL。
  [官方协议](https://learn.chatgpt.com/docs/app-server) ·
  [v0.172.0 CLI 源码](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/cli/src/main.rs)
- **Claude Agent SDK** 的 listSessions/getSessionMessages 与 resume 支持访问
  存盘历史，持续 stream 使用 SDK 管理的会话。对运行中的独立 Claude CLI 的
  状态观察及控制仍需另外设计和验证。此仓库暂无该后端。
  [官方 sessions 文档](https://code.claude.com/docs/en/agent-sdk/sessions)
- **已经存在的替代品。** Nexting、AgentDeck、Anya 覆盖了语音或硬件加已有
  会话控制的多段路径。Codex Micro 已经把麦克风键、切换任务和审批反馈带进
  Codex。voicebridge 提供对现有 Claude 会话语音投递和 fleet 控制源码；
  MicroBridge 提供开源 HID 与多 harness 适配。这里的市场判断依据已检查的
  项目和文档，功能覆盖随版本变化。
  [Codex Micro](https://learn.chatgpt.com/docs/features/codex-micro) ·
  [voicebridge fleet 源码](https://github.com/cc-vb/voicebridge/blob/9ed3bb7ff43decd005fd110fe6155556f93188f4/vb/fleet.py) ·
  [MicroBridge](https://github.com/DevVig/microbridge/tree/09f8edd333c5e98549641f3a4e3e1dd2e4539a8c)

## 选型和产品边界

P0 的目标是复用普通麦克风和原生 Codex，把可核对的中文、英文和混合语音
解析为一个已有会话的具体操作。用户在送出前看到目标、ID 和载荷，团队能用
同一套公开样例测语言、定位、误触和真实执行。这个范围仍与上述产品有重叠，
当前证据支持做小规模独立验证，硬件协议和多 Agent 编排有明确的复用入口。

- 使用浏览器原生音频采集、已有 sherpa-onnx / Qwen3-ASR、Codex App Server。
  沿用当前 Codex 存储和执行器，新增实现集中在意图、目标绑定、确认和反馈。
- 需要 T3 已管理的多 Agent 会话时，优先试其现有 CLI 或 OAuth MCP。
  直接使用 ACP 之前为每个 Adapter 验证会话发现、恢复和权限能力。
- Mac 上优先尝试 Voxt 文件转录与 Handy 的接入方式。设备有样机后先复用
  Nexting 已公开的协议和测试向量，评估贡献上游的可行性。
- 待解决的是独立客户端的实时状态可见性、物理麦克风验收、非确定指代、
  低音量技术词识别、以及跨设备按键与反馈的可靠同步。
