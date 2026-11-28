# 旧版 Walkie Harness

历史原型资料。当前产品入口见 [Agent Walkie](../README.zh-CN.md)。

![Agent Walkie](assets/agent-walkie.svg)

**Speak naturally. Code precisely.**

**Early Development / Alpha（早期开发）**

Agent Walkie 是面向 Vibe Coding 的轻量语音原生 Agent Harness 控制层。
先显示原始转录，按需提供小范围修改，再把任务交给用户正在使用的 Codex
会话。已有工具、模型和权限配置沿用原生客户端。

[English](README.md) · [Linux 合成音频演示](docs/demo.mp4) · [评测](benchmark/README.md)

Linux 原型已验证本地转录、合成音频注入的录音流程，以及对真实 Codex 会话的确认
执行。Mac 真机和系统全局快捷键待验收，Windows 与更多语音和 Agent 后端属于
研发目标。[已验收范围及证据](docs/product-acceptance.md)

## 快速启动

当前产品研发、部署与设备验收以 Apple Silicon Mac 为主。
[macOS 安装与兼容性](docs/macos-apple-silicon.md) · [Linux 按需实验](docs/remote-experiments.md)

需要 Python 3.11–3.14、已登录的 Codex CLI 和 Chromium 系浏览器。
协议验收使用 Codex CLI 0.172.0。

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python scripts/fetch_asr.py
agent-walkie serve --stdio --project /path/to/project
~~~

ASR 模型下载约 838 MiB。第一次转录会加载模型。如果浏览器没有自动打开，
用终端打印的完整本地地址。这个地址含当前进程的访问凭据，仅供本人使用。

**--project** 填 Codex 会话记录的工作目录。对于尚无会话的项目，
先在该目录启动 Codex 并完成一轮对话。

1. 在当前浏览器标签页内按 **F8** 开始和结束录音。按 **Esc** 丢弃输入。
   两键均为页面内快捷键，切到其他应用后由该应用处理。
2. 说出命令，核对转录、会话名称、会话 ID 和即将发送的任务。
3. 普通任务点 **Send**。续作或中断确认具体 ID 后，在 **Codex activity** 中查看真实事件。

编辑模式默认 **Minimal**，只提出可校验的局部修改。**Raw** 保留转录，
**Structured** 由用户主动选择。澄清前，界面保留用户听到或编辑过的文字。
当前路径在本机运行，Optimizer 无额外模型调用。

| 命令 | 操作 |
| --- | --- |
| 现在有哪些 Agent 正在运行？ | 查询所连接 App Server 的活动状态。 |
| 选择第二个会话。 | 绑定列表中的第二行，供之后的命令使用。 |
| 让第二个 Agent 继续刚才的任务。 | 为第二条已有会话准备一轮续作。 |
| 让 Codex 修复这个 Bug。 | 为已选择的会话准备新任务。 |
| 解释 parser.py 怎么处理空输入。 | 用 Ask Skill 准备只读问答。 |
| 中断第二个会话。 | 核对当前观测到的原生活动 turn，确认后中断。 |
| 发送给第二个会话：检查 HTTP 解析。 | 明确目标并生成任务预览。 |

**Open WAV** 可以输入 16 kHz、单声道、16 位 PCM WAV。转录文本可直接编辑，
也可以键盘输入命令。

## 控制链路

~~~text
麦克风或 WAV
  -> sherpa-onnx / Qwen3-ASR 本地转录
  -> 原文先显示，局部修改建议随后可用
  -> 从原文识别场景并定位真实 Codex 会话
  -> 主动确认目标和任务
  -> Codex App Server 恢复线程并发起新一轮
  -> 面板显示原生执行事件
~~~

如已有托管 App Server，启动时省去 **--stdio**。
自定义本地 Unix socket 通过 **--socket** 指定。界面的 **Stored** 表示该会话尚未
被当前 App Server 加载。独立运行的 Codex 进程可能有该服务看不到的活动。

原始语音只经浏览器和本地进程内存。确认后的任务文本交给 Codex，后续由 Codex
原生审批策略处理。面板显示等待原生输入或审批的状态。

## 当前兼容性

- **Linux** 已通过两条已有 Codex CLI 会话的 Linux 浏览器续作测试。麦克风路径使用公开合成音频注入。
- **macOS Apple Silicon** 已解析依赖 wheels，本机安装、物理麦克风、权限和快捷键等待验收。
- **Windows** 为计划目标，本机安装和运行待验证。
- **USB Audio / Bluetooth Audio** 通过操作系统默认输入使用，真实样机待测。
- **实体按键、电量、屏显、指示灯** 需设备协议或 SDK，并完成真机验证。
- **Claude Code** 已调查 SDK，实际运行返回登录错误。
- **Kimi Code / OpenCode** 已核对接口与 Skills 目录，适配待验证。
- **Voxt、Handy、DSPy** 为开源复用候选，处于验证阶段。

[产品体验与 Mac 验收](docs/product-acceptance.md) · [复用决策](REUSE.md) · [场景与客户端](docs/scenarios.md) · [架构与边界](docs/architecture.md) · [技术审计](docs/technical-dossier.md) · [路线图](docs/roadmap.md) · [贡献](CONTRIBUTING.md) · [厂商合作](docs/hardware-partnership.md)

代码采用 [Apache License 2.0](LICENSE)。模型与运行依赖见 [第三方说明](THIRD_PARTY_NOTICES.md)。
