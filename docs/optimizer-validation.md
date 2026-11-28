# Optimizer 和场景验收

2026-11-27，Linux x86_64。初查节点的 7 张 RTX 4090 均有显存占用，
收尾查询显示 0 MiB。本轮 ASR 和 llama.cpp 均用 CPU，各限制 4 线程。

## 30 条独立转录

| 方法 | 改对 / 接受修改 | 关键片段丢失 | 对照文本破坏 | P95 |
| --- | --- | --- | --- | --- |
| 原文 | — / 0 | 0/30 | 0/17 | 本地透传 |
| Voxt 默认原生清理组件 | 2/18 | 7/30 | 8/17 | 3469 ms |
| 普通 LLM 重写 | 0/28 | 17/30 | 15/17 | 2639 ms |
| Voxt 自定义保守 Prompt | 0/16 | 8/30 | 5/17 | 2740 ms |
| Walkie 确定性补丁 | 7/7 | 0/30 | 0/17 | 0.082 ms |
| Walkie 可选模型补丁 | 3/3 | 0/30 | 0/17 | 987 ms |

“改对”是与预先人工指定的最小编辑结果完全相同。按整条输出判分，
关键片段按原样匹配。样例中的标点变化也可能计入差异。
可核对的风险包括保守 Prompt 把 “Interrupt session 2, not session 1.”
改成 “Interrupt session 2.”。原生默认增强有一条删掉了自我修正前的数字。

- 默认路径覆盖 **7/30**，完成 **7/7** 可安全编辑项，建议澄清 **6/6**，
  错误澄清 **0/24**，30 条路由全部匹配这个集合的标签。
- 可选模型只触发 **4/30**，四次均超时后保留原文，另有三条由规则完成。
  默认超时请求预算为 1000 ms。为处理响应预留少量时间后，四次触发
  均在约 985–989 ms 回退。P95 800 ms 的选择性优化目标仍待达到。
- 默认路径调用额外模型 **0 次**。Voxt 原生清理、保守 Prompt、普通重写的
  本地模型报告分别共 27,007、21,175 和 1,920 tokens，均为 30 条样本的
  总量，来自服务端回报。四次超时请求的实际 tokens 未知。
- 42 条语料分为开发 6、校准 6、独立测试 30。当前未训练或拟合阈值。
  7/7 的 Wilson 95% 区间约为 64.6%–100%。99.5% 目标需要更多真实数据。
  冻结文件和配置见 [Benchmark](../benchmark/README.md#optimizer-study)。

[原文](evidence/optimizer-raw.json) ·
[Voxt 原生](evidence/optimizer-voxt-native.json) ·
[普通重写](evidence/optimizer-rewrite.json) ·
[Voxt 保守](evidence/optimizer-voxt-custom.json) ·
[确定性快路径](evidence/optimizer-fast.json) ·
[模型选择路径](evidence/optimizer-selective.json)

## 音频、异步和真实 Agent

- 暖机后 12 条合成 WAV 的 ASR P50/P95 为 **1074/1393 ms**。同一批
  ASR 输出加入确定性优化和路由后为 **1075/1394 ms**。P95 优化
  **0.416 ms**，路由 **0.330 ms**。这些是不含浏览器采集、排队和
  Agent 执行的阶段数据。单例浏览器停录至预览 **10.58 s**，包含 ASR
  冷启动。
- 另对两条例句加 8 dB 信噪比的白噪声。中文续作指令严重错录，
  因此没有可执行动作。英语否定指令保留原文，也没有可执行动作。
  这组结果用于定位失效案例，样本只有两条。
  [干净和加噪转录](evidence/optimizer-noise-probe.json)
- Chromium 用语音输入选择第二个已存在的 CLI 会话。选择与旧历史一致，
  真实 Codex 回复 ORBIT-431。声源为公开合成音频，原生执行未模拟。
  最终代码通过 F8 录音与 Esc 取消复测，停录至预览 **16.78 s**，
  确认至完成 **5.78 s**。浏览器回归也验证编辑或发送后丢弃迟到建议。
  [录屏](demo.mp4) · [录屏回执](evidence/browser-scenarios.json) ·
  [最终录音回归](evidence/browser-recording-regression.json)
- 以 **Open WAV** 导入完整 Ask 语音，实际 ASR 识别出保留文件的约束。
  已有 Codex 会话读取隔离项目并报告文件中特有的错误值，验收器核对文件未变。
  上传至原文 **14.58 s**，确认至完成 **21.58 s**，各是一条冷启动实测。
  Headless Chromium 模拟麦克风曾截短较长的 Ask 音频；这条验收使用完整文件。
  [Ask 音频](../benchmark/workflow_audio/voice-ask.wav) ·
  [Ask 原生回执](evidence/browser-voice-ask.json)
- 受控的 Ask、Iterate、Debug、Verify 测试，原始任务与 Walkie 两组各
  **4/4**。两边使用同一原生 harness，分别恢复独立 CLI 历史。
  独立验收检查了真实返回值、历史标记、命令 exit code 和文件完整性。
  原始组完成耗时分别为 12.83、2.85、5.83、5.09 秒，Walkie 组为
  10.37、3.10、10.56、8.31 秒。样本不足以比较开发耗时。
  [逐任务原生事件与结果](evidence/codex-workflows.json)
- 中断核对了同一个既有线程、同一个正在执行的 turn。确认至收到原生
  **interrupted** 事件为 **153 ms**。
  [中断回执](evidence/codex-interrupt.json)

实际执行测试需要 Codex 本地登录文件。脚本把文件临时链接到隔离的
Codex 配置目录，使用测试项目及只读策略。进度日志留在 `.local/scenarios/`。
本次单元测试通过 47/47。Chromium 迟到建议回归与独立 wheel 安装均通过。

~~~bash
python -m pip install -e '.[test]'
python -m playwright install chromium
python -m unittest discover -s tests -v
python tests/browser_optimizer.py
mkdir -p benchmark/results
PYTHONPATH=. python tests/live_browser.py --auth-file ~/.codex/auth.json \
  --model-dir ~/.cache/agent-walkie/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25 \
  --output benchmark/results/browser-recording
PYTHONPATH=. python tests/live_workflows.py --auth-file ~/.codex/auth.json \
  --output benchmark/results/codex-workflows.json
PYTHONPATH=. python tests/live_interrupt.py --auth-file ~/.codex/auth.json \
  --output benchmark/results/codex-interrupt.json
PYTHONPATH=. python tests/live_voice_ask.py --auth-file ~/.codex/auth.json \
  --model-dir ~/.cache/agent-walkie/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25 \
  --output benchmark/results/browser-voice-ask.json
~~~

## 下一阶段门槛

macOS 上使用真实麦克风，复测 Voxt 原生增强、个人词典、保守 Prompt 和
同一目标会话。源级 Voxt 基线使用 Linux CPU 模型，因此 Mac 产品级 Voxt +
Skills 对照待测。Claude Code 的真实续作探测返回登录错误。下一阶段在
有效登录与适用项目下确认 SDK 能力再推进客户端适配。

[复用决策](../REUSE.md) · [场景与原生权限](scenarios.md) · [早期 Linux 0.1 验收](validation.md)
