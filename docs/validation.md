# Agent Walkie 0.1 Linux 验收记录

## Linux 实验记录

- 时间为 2026-11-27（Asia/Shanghai）。Linux 6.2 x86_64，
  Python 3.13.13、Chromium 159（Playwright 1.65.2）、
  Codex CLI 与托管 App Server 均为 0.172.0。
- 节点可见 7 张 RTX 4090，每张 24,564 MiB。采样时 0–3 四张存在计算进程，
  4–6 各占约 3 MiB。驱动 580.82.07，nvidia-smi 显示 CUDA 13.0。
  本次未发现本机 Slurm 命令或可以确认的分配记录。遵循共享节点约束，
  ASR、TTS、LLM 基线和测试均跑 CPU，推理线程数为 4，无训练作业。
- 服务器没有 ALSA 采集设备，PulseAudio 只有虚拟 monitor。浏览器的
  实验用公开合成音频走麦克风 API。另用上游自然粤语音频做真实 CPU ASR
  单样本烟测，输出 109 字符。100 次会话定位、提交及重复拦截的控制烟测通过。
  [模型和音频来源](https://k2-fsa.github.io/sherpa/onnx/qwen3-asr/pretrained.html)

## 原生 Codex 闭环

1. 独立的 Codex CLI 在临时项目创建并完成两个真实线程。第一轮留下
   测试词 ORBIT-431。启动 Walkie 后通过 Unix App Server 查询这两条已有会话。
2. Chromium 在按 F8 后打开输入。按 Esc 后丢弃录音，未发出转录请求。
   再按 F8 开始与停止录音，ASR 输出 “Continue the second session.”。
3. 界面显示第二条会话的真实 ID 和续作任务。确认前没有提交请求。
   一次点击收到真实 turn ID 和 started/completed 事件。
4. 历史显示同一个线程新增一轮，模型回复 ORBIT-431。另一条线程仍只有原来的
   一轮。该样本确认至响应 1.431 秒，确认至完成 5.447 秒。首条停录至预览
   12.608 秒，包含模型冷启动。
5. 独立 stdio 验收在探索时建立的已有线程提交显式文本任务。原生执行成功，
   返回指定测试词 BLUE-442，耗时 4.869 秒。

[浏览器原生 trace](evidence/browser-native.json) ·
[stdio 原生 trace](evidence/stdio-native.json) ·
[当前版本 Demo](demo.mp4)

## 复跑方法

~~~bash
python -m pip install -e '.[test]'
python -m unittest discover -s tests -v
python -m playwright install chromium
PYTHONPATH=. python tests/live_browser.py \
  --auth-file ~/.codex/auth.json \
  --model-dir ~/.cache/agent-walkie/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25 \
  --output benchmark/results/live
~~~

本次 26 项本地测试通过。原生验收脚本用已经登录的 Codex，创建临时私有目录，
临时链接现有登录文件并使用只读沙箱。请使用可执行真实测试回合的账户。
本地单元及故障注入套件不使用模型服务。

故障注入覆盖退出后重连、重复终结事件、提交响应丢失时的未知状态、旧序号和
重复确认，另测同名会话与跨 Origin 请求。原生脚本测真实 RPC、只读测试任务、
浏览器音频代码、音频取消及 UI 回执。完整配套评测见 [Benchmark](../benchmark/README.md)。

## 发布检查

- 本地工程使用 Apache-2.0，合成音频与文本使用 CC0 1.0。
  上游自然音频、模型权重、认证文件和临时日志均保留在仓库之外。
  [第三方说明](../THIRD_PARTY_NOTICES.md)
- 正式仓库名称候选为 Agent Walkie / agent-walkie。2026-11-27 对指定
  GitHub 路径和同名 PyPI/npm 条目发出的公开查询均返回 404。
  商标与各市场的正式名称检索仍待选定发布地区后完成。
- 准备了双语 README、源码矩阵、贡献说明、录制脚本和借测材料。
  Demo 复用了实际浏览器录屏，配上同一公开合成输入。
  [合作材料](hardware-partnership.md) · [路线图](roadmap.md)
- 在干净虚拟环境中用 wheel 安装后，已验证 CLI 入口、公开命令音频转录、
  浏览器静态文件和真实 Codex 会话查询。55 个发布候选文件经过空白字符、
  本地文档链接和常见凭据格式检查。
- 设备麦克风、macOS 权限、商业硬件按键和多后端并行仍待验证。
  当前 App Server 的并发提交语义和进程可见范围见 [架构](architecture.md)。

当前版本的优化器、场景和中断使用独立的[验收记录](optimizer-validation.md)。
