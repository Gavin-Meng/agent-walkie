# macOS Apple Silicon 部署

MacBook Pro 承担日常产品研发、部署和验收。现有快捷启动使用 Chromium 界面、
本机 sherpa-onnx CPU 转录和本机 Codex App Server。Codex 执行任务仍使用其
既有账号与模型服务。Linux 集群只在需要时跑独立实验。
[Linux SSH 实验流程](remote-experiments.md)

## 1. 确认终端和账号

在 Warp 的本机标签页执行。预期 `uname -s` 为 `Darwin`，`uname -m`
为 `arm64`。若看到 Linux 或 `x86_64`，先切回 Mac 原生 arm64 终端。
本次依赖验证以 macOS 14 和 Python 3.13 为目标。额外评估 Voxt 2 时按上游
要求使用 macOS 15 或更新版本。[Voxt 官方发布](https://github.com/sgl-project/sglang-omni/releases)

~~~bash
uname -s
uname -m
sw_vers
git --version
~~~

准备已有的 Chromium 系浏览器和 Codex CLI。下方 Homebrew 命令仅用于缺少
`gh` 或 Python 3.13 的机器。以可读私有仓库的账号登录 GitHub，
Codex 则使用 Mac 自己的登录与配置。

~~~bash
brew install gh python@3.13
gh auth status --hostname github.com ||
  gh auth login --hostname github.com --git-protocol https --web
gh api user --jq .login
gh auth setup-git --hostname github.com

git clone --branch main https://github.com/Gavin-Meng/agent-walkie.git
cd agent-walkie
git fetch --tags
git rev-parse HEAD
git rev-parse origin/review/final-acceptance
~~~

冻结对照为 `b953db8e189081eaf4c7ef43a5bad712bcb14e7d`。日常研发从
`main` 开自己的分支。需要比较冻结版时，可用 Git worktree 单独检出并建
独立 .venv。

## 2. 安装与运行

~~~bash
python3.13 -m venv .venv
source .venv/bin/activate
python -c 'import platform; print(platform.machine(), platform.python_version())'
python -m pip install -e .
python scripts/fetch_asr.py
agent-walkie transcribe benchmark/audio/a01.wav
codex --version
codex login status
~~~

首次下载模型约 838 MiB，默认缓存位于 `~/.cache/agent-walkie/`。
官方模型档案由 [下载脚本](../scripts/fetch_asr.py) 核对 SHA-256。
`transcribe` 可以独立验证本机模型载入和 WAV 推理。已有相同模型缓存时可按
`--model-dir` 使用，Python 环境仍在 Mac 重新安装。

以当前仓库作为会话目标的完整启动命令如下。该目录尚无会话时，在里面运行
`codex` 完成一轮，再刷新面板。若想操作另一个项目，填写 Codex 会话所用的
绝对工作目录。Mac 先用 stdio，浏览器是本机地址。

~~~bash
walkie_project="$(pwd -P)"
agent-walkie serve --stdio --no-browser --project "$walkie_project"
~~~

将终端打印的完整地址复制到 Chromium。启动地址含此进程的访问凭据，
仅用于当前浏览器。端口被占用时可加 `--port 0` 重启。Ctrl+C 关闭
Walkie 及本次独立 App Server，退出前先确认活动任务状态。

## 3. Mac 自动化与实机验收

在激活的 .venv 内安装测试依赖。Playwright 自带浏览器用于自动化，日常
运行可继续用已安装的 Chromium 系浏览器。

~~~bash
python -m pip install -e '.[test]'
python -m playwright install chromium
python -m unittest discover -s tests -v
PYTHONPATH=. python tests/browser_optimizer.py
~~~

先在 Chromium 的 Walkie 页面点 Record，允许站点使用麦克风。同时检查
macOS 的「系统设置 → 隐私与安全性 → 麦克风」已授权该浏览器。
F8 在 Walkie 页内开始或停止录制，Esc 丢弃。若功能键被系统用作媒体控制，
试用 Fn+F8 或页面 Record 按钮。测试输入、低声、否定词、会话确认、中断、
权限及迟到建议时，按[实机验收单](mac-final-acceptance.md)记录 SHA、
环境、输入、目标会话和实际状态。
[Apple 麦克风权限](https://support.apple.com/en-bw/guide/mac-help/mchla1b1e1fe/mac)

## 4. 兼容性与最小迁移改动

| 部位 | 当前实现与迁移做法 |
| --- | --- |
| ASR 依赖 | `numpy`、`sherpa-onnx`、其 native core 和 `websockets` 已在 Linux 成功解析并下载 macOS 14 arm64 / CPython 3.13 wheels。实际 Mac 载入仍待运行。 |
| 浏览器与音频 | `getUserMedia`、AudioWorklet 和 16 kHz PCM 路径位于浏览器。`capture.js` 在浏览器无法提供 16 kHz 时提示错误。物理设备与权限需要 Mac 实测。 |
| Codex 传输 | 默认连接 Unix socket，依赖对应 App Server 及 socket 路径。`--stdio` 以本地 Codex 子进程交换 JSONL，Mac 首跑无需配置默认 socket。 |
| 文件路径与会话 | 使用 `pathlib` 和原生绝对工作目录精确匹配。首跑用 `pwd -P`。会话数据沿用本机 Codex，Mac 与 Linux 的会话和权限各自验收。 |
| ASR 对照工具 | `benchmark/asr_compare.py` 用 POSIX `resource` 测 RSS，已对 Darwin 与 Linux 使用不同单位。额外模型、FFmpeg 与 PyArrow 属于离线评测流程。Windows 运行此对照前需隔离资源采集。 |
| 可选计算 | 现有产品 ASR 固定 CPU。SSH、tmux、GPU、GPU 框架及实验模型只用于指定实验。 |

现有链路迁移到 Mac 的最小做法是本机安装 arm64 依赖、用 `--stdio`、确认绑定
目录和浏览器权限。这轮保留现有业务代码，是否需要进一步修复以真实 Mac 结果
决定。Windows 优先试验同一核心、浏览器和 stdio 传输，后续核对原生 Codex
启动、路径规范、权限与资源采集。Linux 浏览器及 sherpa-onnx 是保留的可选路径。

- **Linux** 已有 x86_64 自动化、公开音频和原生 Codex 的实测记录。
- **macOS** 已获 arm64 wheel 解析证据。自动化、物理麦克风、Warp、会话和
  产品体验仍待 Mac 运行回执。
- **Windows** 已识别移植边界，等待自动化和真机验证。

[依赖解析回执](evidence/macos-wheel-resolution.json) ·
[当前架构](architecture.md) · [Linux 实测](product-acceptance.md)

## 5. 新后端和 CI 次序

先在 Mac 对比现有浏览器链路、Voxt 与 Handy，记录转录结果桥接方式、原文、
延迟、全局快捷键、词典、权限和失败回退。Voxt 保持可选。Handy 上游已有
macOS、Windows 和 Linux 的录音转文字产品，Agent Walkie 接入方式仍需验证。
采用项目源码时先复核许可、模型权利、商标和品牌资产边界。
[Handy 官方源码](https://github.com/cjpais/Handy) · [复用审计](../REUSE.md)

Optimizer、路由、Skills、会话控制及评分共用。只为给出确凿需求的音频、热键、
窗口、权限、路径或原生进程差异增加薄适配。后续三平台 CI 复用同一核心测试，
再为各平台增加安装、传输、浏览器和真机验收记录。
