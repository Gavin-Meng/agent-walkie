# Mac 本机最终验收

当前交付来自 Linux。本页是进入 Mac 本机后的验收单。安装、自动化及回合证据由
Codex 执行，真实说话和体验结论由用户记录。将录屏或私人音频留在本机。

## 1. 在 Warp 运行自动化准备

在 Mac 的 Warp 本机标签页执行。记录系统、架构、Warp 版本、浏览器版本和输入
设备类别。`uname -s` 必须返回 `Darwin`，这样可以排除 Warp 内的远程 Linux shell。
终端负责启动，麦克风由浏览器获得授权。 [Warp 安装文档](https://docs.warp.dev/getting-started/readme-1/installation-and-setup)

从本地审核 bundle 取得代码，在 Python 3.13 venv 安装。下列命令由本机 Codex
执行。已有浏览器和 Codex 登录沿用本机配置，自动化依赖只安装到测试 venv。

~~~bash
uname -s
uname -m
sw_vers
git clone --branch review/final-acceptance /path/to/agent-walkie-technical-review.bundle agent-walkie-review
cd agent-walkie-review
git rev-parse HEAD
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python scripts/fetch_asr.py
python -m playwright install chromium
python -m unittest discover -s tests -v
PYTHONPATH=. python tests/browser_optimizer.py
agent-walkie transcribe benchmark/audio/a01.wav
codex --version
codex login status
~~~

在实际账号登录有效后，创建独立试验项目与两条会话。用原生 CLI 建立不同的
历史标记。两个会话采用本机同一原生配置，按页面顺序选择并核对 ID 及指定标记。

~~~bash
pilot_project=$(mktemp -d -t walkie-mac)
pilot_project=$(cd "$pilot_project" && pwd -P)
codex exec -C "$pilot_project" --skip-git-repo-check --sandbox read-only \
  'Remember UMBER-513 in this session. When asked to continue, reply with that marker. For now reply ACK.'
codex exec -C "$pilot_project" --skip-git-repo-check --sandbox read-only \
  'Remember COBALT-924 in this session. When asked to continue, reply with that marker. For now reply ACK.'
agent-walkie serve --stdio --project "$pilot_project"
~~~

回环地址包含本次访问凭据。操作人用它打开本地浏览器，录屏从地址 fragment
清空后的界面开始。真实测试过程中若出现原生审批，用原生客户端处理。

## 2. 真人项目

| 项目 | 操作与记录 |
| --- | --- |
| Warp 与安装 | 在本机 Warp 启动面板，核对版本、安装结果和停止行为。记录终端中可复现的问题。 |
| 首次权限 | 在测试用的浏览器配置打开 Record。操作人观察提示，测试拒绝，再恢复。记录恢复后能否正常录音。 |
| 真实录音 | 用默认麦克风先说正常音量，再在相同距离用希望日常使用的低声说话。每条各三次。 |
| 快捷键 | 前台 F8 启停及 Esc 丢弃；切到 Warp 后确认浏览器页不触发 F8。若系统占用功能键，记录实际按法。 |
| 会话续作 | 读出“继续第二个会话”，核对正在预览的索引与线程 ID，再确认。记录预期历史标记及原生完成事件。 |
| 中断 | 在可确定的活动测试任务里说“中断第二个会话”。核对同一 turn ID、最终 `interrupted` 和其他会话未改变。 |
| 真实任务 | 在隔离小项目中完成[下界修复或空行解析](../benchmark/development_tasks.json)。保留起止状态，Codex 独立复跑 unittest 并核对 diff。 |
| 体验 | 用户记录到首稿体感、转录正确性、需要手改或重录次数、误触和是否愿意日常使用。 |

低声样例至少包括“继续第二个会话”“只解释 Codex 的 HTTP 超时，不要改文件”
和一个用户自己的短开发指令。为每次记录原话、机器原稿、人工改订和操作结果。
设备类别、距离、安静或背景声也一并记录。声压级需要专用仪器才作定量声明，
本表的“低声”按用户实际使用方式定义。

真人记录可用以下字段，由 Codex 填客观证据，由用户确认手感：

~~~text
review_commit, macos, arch, warp_version, browser, mic_type
task, normal_or_soft, repetition, reference, transcript, manual_corrections
record_start_to_raw_ms, stop_to_raw_ms, confirm_to_event_ms
expected_thread, turn_outcome, fixture_verdict, user_verdict
~~~

正式演示使用技术审查通过后的真实片段。本机验收所需的私有录屏可用
Shift + Command + 5 录制测试窗口。现场权限与当前记录标准见
[Apple 权限设置](https://support.apple.com/guide/mac-help/change-privacy-security-settings-on-mac-mchl211c911f/mac) ·
[Apple 录屏说明](https://support.apple.com/en-ie/guide/mac-help/mh26782/27/mac/27)。

[技术档案](technical-dossier.md) · [Linux 证据及早期 Mac 依赖解析](product-acceptance.md)
