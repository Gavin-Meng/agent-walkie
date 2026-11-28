# Agent Walkie — Master Development Specification

本文整理项目研发总纲及 Reuse First 补充要求。当前工程指令见 [AGENTS.md](AGENTS.md)。
候选选型、研发目标和计划阶段按各节记载。已经验证的实际实现、实验结果与原纲要
逐项对照见 [中文技术审计](docs/technical-dossier.md)。

## 1. 项目基本信息

- 项目名称为 Agent Walkie，仓库名称为 `agent-walkie`。
- 产品口号为 **Speak naturally. Code precisely.**
- 技术定位为 **Precision-first Voice-native Coding Harness**。
- 中文定位为面向 Vibe Coding 的轻量级、高精度、语音原生 Agent Harness 控制层。

A lightweight, precision-first voice workflow for coding agents. Speak naturally, preserve
your intent, and control your agents without changing your existing development workflow.

产品覆盖语音指令优化、场景工作流增强与 Agent 控制。

## 2. 产品愿景与核心价值

用户继续使用原本的 Codex CLI、Claude Code、Kimi Code、OpenCode 等 Agent 客户端。
用户通过麦克风自然表达需求，Agent Walkie 仅在必要时保守优化，根据明确的开发
场景选择 Skills，并将指令交给正确的 Agent 和会话。

语音输入包括技术问答、需求澄清、方案设计、功能开发、多轮修改、故障排查、代码
审查和测试验收。语音控制包括进度查询、切换会话、恢复任务、暂停或中断、确认或
拒绝操作以及获取真实执行结果。以开发者日常使用为产品目标。

## 3. 四大产品原则

- **Precision First**：宁可不优化，也不要错误修改意图、权限、约束或操作目标。
- **Latency First**：清晰输入直接透传，默认不为优化额外调用模型。
- **Scenario-aware**：围绕真实的高频开发场景按需加载 Skills，允许用户组合场景。
- **Lightweight**：复用已有 ASR、IDE 和 Coding Agent Harness。普通使用以标准音频设备
  和 CPU 为基线，保持安装与操作简单。

## 4. 项目资源与环境

MacBook Pro 是当前唯一主要产品研发、部署和验收环境，承担语音后端和客户端适配、
ASR 与 Optimizer、Skills、Hooks、Harness、UI、Logo、中英日国际化、本地测试
和产品发布。GitHub 项目所有者为 Gavin-Meng。已有 Claude Scholar 开源实践可
作为工作流参考。

Linux 集群按需承担大规模 ASR 与 Optimizer 评测、DSPy GEPA 或 MIPROv2
等离线优化、GPU 推理及有证据支持的后训练。使用前检查资源、调度规范和任务
边界。日常运行在本机完成。Linux 音频文件结果与 macOS 物理麦克风验收分别
记录。[Apple Silicon 部署](docs/macos-apple-silicon.md) ·
[SSH 实验流程](docs/remote-experiments.md)

## 5. 竞品调研与开源复用

独立核验候选仓库、源码、官方文档、许可证、版本、维护状况、Issues、PR 和运行
方式。优先运行最相关实现，用实际能力决定直接依赖、按许可复用、贡献上游或填补缺口。

- 语音：[Voxt / SGLang-Omni](https://github.com/sgl-project/sglang-omni)、
  [Handy](https://github.com/cjpais/Handy)、
  [OpenWhispr](https://github.com/OpenWhispr/openwhispr)、
  [Qwen Audio Agent](https://github.com/QwenAudio/qwen-audio-agent)。
- 控制与硬件：[T3 Code](https://github.com/pingdotgg/t3code)、
  [Nexting](https://github.com/Nexting-ai/nexting)、
  [AgentDeck](https://github.com/leonj1/agentdeck)、
  [Anya](https://github.com/DivXPro/Anya)、[Heard](https://github.com/heardlabs/heard)。
- Skills：[Claude Scholar](https://github.com/Galaxy-Dawn/claude-scholar)、
  [Superpowers](https://github.com/obra/superpowers)、
  [GSD](https://github.com/gsd-build/get-shit-done)、
  [Agent Skills 开放标准](https://agentskills.io/)。
- Optimizer：Voxt 增强和词典、
  [ASR Error Correction](https://github.com/zk2/asr_error_correction)、
  [GECToR](https://github.com/grammarly/gector)、
  [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz)、
  [MAPIE](https://github.com/scikit-learn-contrib/MAPIE)。

重点确认成熟实现能否覆盖产品核心需求、哪些组件可直接复用、哪些缺口需要
自行实现、许可证是否允许，以及在真实工作流中是否有新增价值。已有成熟方案
满足需求时，优先扩展或贡献上游。证据及选型见 [REUSE.md](REUSE.md)。

## 6. 整体技术架构

候选链路为 Audio Input → ASR → Raw Transcript → Optimization Gate →
Fast Path / Selective Optimization → Scenario Router → Optional Skills →
Agent Adapter → Native Agent Harness → Execution Feedback。

Optimizer 负责保真编辑，Router 负责场景与 Skills，控制层负责真实会话操作。
原生 Agent 继续负责工具调用、推理、上下文管理和代码执行。

长期目标为 macOS、Windows、Linux 共用一份核心和评分逻辑。音频采集、系统热键、
窗口交互、路径、权限和原生传输由薄适配层承担。Voxt 是 macOS 候选输入，Handy
是跨平台候选，保留浏览器及 sherpa-onnx 路径。后续建立三平台 CI，分别记录
理论兼容、自动化通过及实机通过。当前优先完成 Mac 产品体验。

## 7. Conservative Optimizer

定位为 **Precision-first Conservative Editor**，坚持 **Minimum Necessary Optimization**。
已经清晰的输入可以一个字都不修改。保存不可覆盖的原始转录。

- **Minimal** 为默认模式，仅做有充分依据的局部编辑。
- **Raw** 完全保留原始转录。
- **Structured** 由用户明确要求，按已给出的需求、约束、步骤和验收结构整理。

允许编辑包括确定无语义作用的填充词、明确的标点排版问题、具有可靠词典或
上下文证据的技术术语，以及有充分依据的口头自我修正。保留否定、目标、范围、
数字、时间、路径、文件名、标识符、过去仍有效的约束、会话身份和授权范围。
禁止扩写需求、补造技术方案和验收条件、将问答改成实施、猜测关键术语或绕过审批。
“先分析一下这个问题，不要修改代码”应保留只分析的要求。

先比较原始 ASR、Voxt 原生增强、Voxt 自定义保守 Prompt 和经过校验的局部补丁。
简单方案已满足要求时停止增加优化复杂度。需要局部编辑时，每项建议记录原片段、
替换文本、类型和可验证依据，逐条独立校验修改边界及关键约束。

决策为 `OPTIMIZE`、`PASSTHROUGH` 和 `CLARIFY`。透传只描述文本处理。
关键语义、控制目标或权限有歧义时应澄清。LLM 自报置信度不得单独决定是否采纳。
对于 ASR 漏掉否定词等文本难以检出的情况，使用可得的音频、识别候选、上下文或
人工证据。

## 8. 性能及低延迟架构

ASR 原文尽快显示。Fast Path 处理清晰输入和确定性清理，额外延迟初步目标为
P95 ≤ 100 ms。Selective Optimization 只在有收益时调用模型，尽可能一次推理
给出局部建议和场景提示，校验及场景决策保持解耦。额外延迟初步目标为
P95 ≤ 800 ms，默认硬超时为 1000 ms，允许配置。

普通输入超时时返回原文。含糊或高风险的控制动作停止并请求确认。新录音、编辑
和提交使迟到结果失效，保护用户草稿和幂等提交。避免串行推理及无意义重试。
Skills 按需加载，会话上下文增量读取，原生执行结果异步反馈。

独立记录 ASR、优化器、场景路由、Agent 首次响应、任务总耗时、超时率与 Token
消耗。预算是研发目标，验收以实际 P50/P95 和清晰的计量边界为准。

## 9. 场景化 Skills 体系

| 场景 | 使用范围及约束 |
| --- | --- |
| Ask | 技术问答、代码解释和探索，默认只读。 |
| Plan | 澄清需求和设计，独立授权后才能实施。 |
| Build | 功能实现、重构与代码修改，保留用户范围。 |
| Iterate | 多轮续作，保留此前有效约束并精确绑定会话。 |
| Debug | 故障复现与根因定位，区分诊断与获准修复。 |
| Review | 检查 Diff、质量、并发和安全风险，审查本身不授予修改权限。 |
| Verify | 基于真实测试、日志、环境状态和独立证据验收。 |
| Control | 用原生接口查询、切换、暂停、中断、恢复或确认，目标有歧义时澄清。 |
| General | 分类不可靠时保持通用路径，跳过强制路由与 Skills。 |

多个明确场景可组合，无需遍历完整开发生命周期。优先 Agent Skills 开放标准，
复用许可允许的成熟指导，一份通用源码按客户端导出。渐进式加载，将原生 Agent
擅长的研发流程留在原生客户端。

## 10. 跨 Agent 客户端支持

- P0 为 Codex CLI、Claude Code。先完成真实 Codex 闭环再扩展。
- P1 为 Kimi Code CLI、OpenCode。
- P2 为 Cursor 等 Agent 客户端。DeepSeek 等模型后端与客户端适配分开考虑。

调查原生 SDK、ACP、MCP、Hooks、Codex App Server 及公开会话接口。逐客户端
记录文本输入、查询、恢复、发送、状态、中断、审批和 Skills 能力，复用现有登录、
配置、会话及原生权限。未验证能力保持待验收。

## 11. 轻量化产品体验

第一版提供麦克风输入、快捷键、原文与建议预览、极简状态、Raw / Minimal
切换、显式 Structured、按需 Skills、确认后提交及异步反馈。
普通输入采取轻量的发送操作。关键控制、权限或不明确的目标需要明确确认。

优先通过正式接口复用 Voxt 等成熟界面。缺接口时评估最小上游改动。
页内按键、原生全局快捷键、模拟声源和真实物理设备单独验收。

## 12. 独立评测体系

用人工可核验的小规模样本覆盖清晰输入、中英混合、技术术语、路径/标识符、
填充词、自我修正、否定、数值与单位、模糊术语、历史约束、多轮指代、多个会话、
低音量和噪声、取消、副作用操作、模型超时及迟到结果。

划分开发、校准与独立测试集。冻结独立集及评分规则。使用人工标注、可复现评分器
和原生执行状态。调整阈值后需要新的独立检验。

- 优化器比较原始 ASR、Voxt 原生增强、普通 LLM Prompt、保守 Prompt、
  局部编辑加校验和弃权。
- 产品比较原生 Coding Agent、Voxt 配合成熟 Skills、Agent Walkie。
  尽量固定任务、底层模型、环境及推理预算。
- 指标包括正确修改率、错改率、清晰原文破坏率、原始错录修复率、关键约束保留率、
  覆盖率、弃权率、场景路由、会话定位、操作成功率、未授权执行、人工操作与纠正次数、
  Token 及延迟 P50/P95、下游验收和任务完成耗时。报告分母、样本量和不确定性。

初步目标为接受修改准确率 ≥ 99.5%，独立集无关键约束破坏和未授权执行，
快路径 P95 ≤ 100 ms、选择性路径 P95 ≤ 800 ms、下游任务成功率至少达到
原始输入基线。覆盖率与可验证收益一起报告。

## 13. 后训练与 GPU 实验

先完成成熟模型、简单 Prompt、确定性校验和现有开源基线。只有发现稳定且
可修复的错误模式，再评估局部编辑、保守 ASR 纠错、Selective Prediction、
Abstention、Confidence Calibration、小模型路由或 SFT / GRPO。

奖励强调正确且有价值的修改，容许保留原文和主动弃权，对无意义修改给予轻微
惩罚，对新增未授权需求、破坏约束、语义反转或错误执行给予更大惩罚或硬拒绝。
权重按基线确定，监测全部弃权、机械匹配等奖励投机。

## 14. 硬件生态合作

基线为操作系统可识别的标准音频输入。验证 USB Audio、Bluetooth Audio、HID
及有文档的厂商 SDK，区分基础音频、真实硬件控制和厂商支持依赖。

候选包括 DJI、Insta360、Hollyland、RØDE、BOYA、Saramonic、Sennheiser 和
Nexting。按真实样机验证按键启动/停止/取消、指示灯、震动、屏幕和 Agent 状态联动。
合作材料以真实 Demo、公开代码、技术提案、评测计划和授权提供的简历为基础。
不承诺正面评测，也不代表雇主开展合作。

## 15. 开源工程组织

保持可简单安装、可测试、可维护、可复现和便于跨客户端扩展的结构。
按实际需要组织核心、Optimizer、场景、Skills、适配器、Hooks、评测、测试与
文档。维护 `AGENTS.md`、双语 README、贡献指南、开源许可、复用记录和进度，
在使用证据与架构文档中记录关键决策及阻塞。

## 16. 品牌与视觉

采用对讲机、声波和圆角方形标识，沿用现有暖色 Logo。色彩候选为 Warm Orange
`#FF842E`、Golden Yellow `#FFC65B`、Coral `#EB4863`、Cream `#FFF4DB` 和
Dark Brown `#542B20`。提供适合 README、应用图标、社交头像和明暗主题的资产。
优先完成实际使用路径，再进行必要视觉整理。

## 17. 开源发布与增长

首发 README 包含 Logo、一句话价值介绍、30–60 秒真实演示、快速安装、最小
示例、定位与差异、已验证兼容性、实际 Benchmark、架构、Roadmap、许可、
贡献指南和厂商合作入口。通过真实开源贡献、产品使用和社区反馈增长。

发布前核对命名、许可、隐私及密钥。公开创建、公开推送、Release 和厂商联络
需要明确授权。星标是反馈之一，禁止购买或制造增长数据。

## 18. 研发阶段与验收门槛

1. **Phase 0** 调研和差异化验证。运行关键竞品并提供带源码证据的矩阵。
2. **Phase 1** Optimizer MVP。交付 Raw / Minimal、原文保留、弃权与限时回退，
   用真实或公开测试音频及独立集验证。
3. **Phase 2** Coding Workflow MVP。先实现 Codex，验收 Ask、Iterate、Debug、
   Verify 等场景的真实语音、确认、执行和结果。
4. **Phase 3** Agent Control。真实定位、查询、续作和中断，验证权限和会话隔离。
5. **Phase 4** 跨客户端。优先 Claude Code，后续按接口证据加入 Kimi、OpenCode。
6. **Phase 5** 产品实测及开源准备。真人试用、产品对照、真实 Demo、安装包、
   README、技术报告和合作材料。
7. **Phase 6** 硬件与模型优化。拿到样机后验收硬件，按错误分析决定模型训练价值。

## 19. 研发原则及禁止事项

目标 → 评估 → 实验 → 迭代。准确率优先、做最小必要优化、低延迟、复用优先、
轻量化。用源码、真实进程、试验日志和独立评分验证。不得虚构接口、性能、验收
和执行状态。不得盲目训练、堆叠无益模块、为覆盖率增加错改或夸大能力。
账号、内部资料、私人录音和未经脱敏的敏感运行数据留在授权范围。

## 20. 首轮执行与阶段交付

先核对现有仓库、客户端环境和计算资源，保留已验证实现。依次做竞品核查、
Voxt 原生和保守 Prompt 基线、独立 Optimizer 评测、保守编辑及低延迟回退、
原始 ASR 对照，跑通真实 Codex 语音开发。

每次阶段验收提供代码变化、安装和运行方式、测试原始结果、实验数据、能力与
阻塞、下一步。缺少 Mac 时验证 Linux 可做范围并列出最小 Mac 补验项目。

## 最高工程约束 — Reuse First

1. 搜索成熟开源项目、官方 SDK、标准协议和第三方库。
2. 阅读真实源码，核对许可证、维护状态与功能边界。
3. 优先直接使用。
4. 再考虑配置、插件、适配器或最小上游改动。
5. 经过实际测试确认不能满足准确率、速度、稳定性或产品需求后才自研。

Optimizer 按 Voxt 原生、自定义保守 Prompt、成熟纠错和局部编辑的顺序验证。
简单方案达到要求时停止增加复杂度。在 [REUSE.md](REUSE.md) 记录候选、源码、
许可证、执行证据、选型及必要的自研理由。默认保持原文，尽可能一次推理，
以实证收益决定是否引入训练、推理框架或复杂工作流。
