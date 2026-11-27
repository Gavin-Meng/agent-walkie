# Agent Walkie 技术档案

这份档案供本地独立审查，基于 Linux 0.2.1 实测与本轮收紧后冻结的代码。
Agent Walkie 是一层本地语音转录、有限编辑和已登录 Codex 会话控制。默认编辑器
是确定性规则，正式 ASR 才使用预训练神经网络。旧实验的额外 LLM 和 Voxt 仅在
相应证据中说明。本轮修复结束后的审计只读核验源码、模型和记录。
[架构图索引](../figures/README.md)

## 1. 审查入口

- **最新代码**　本地分支 `review/final-acceptance` 固定审查版本。
  `git rev-parse HEAD` 给出从审查 bundle 克隆后的提交。父提交导入了原始
  0.2.1 审核时记录的 Git tree `56c96bc772d52aebaf3b9c5a2b6050163ca0b191`，
  当时的工作树尚无提交。导入时间与原实验时间分别保留。
- **改动审查**　`git diff HEAD^ HEAD -- walkie tests` 查看逻辑和相应测试。
  三条旧样本与新样本前后输出在同一文件中。
  [规则调整的逐条输出](evidence/optimizer-final-review.json)
- **运行状态**　Linux 已有原生 Codex 与合成音频浏览器验收。本轮重跑单位测试和
  浏览器建议回归。Mac 本机实装、麦克风、低声、Warp 和真人体验仍待验收。
  [Mac 交接单](mac-final-acceptance.md)

## 2. 代码入口与责任

| 文件 | 入口或关键调用 | 责任 |
| --- | --- | --- |
| [pyproject.toml](../pyproject.toml) | `walkie.__main__:main` | venv 依赖、CLI 与打包的浏览器和 Skills 资源 |
| [CLI](../walkie/__main__.py) | `main`, `serve`, `transcribe`, `skills` | 配置工作目录、模型、后端和 HTTP 生命周期 |
| [浏览器](../walkie/static/app.js) | `transcribe`, `prepare`, `confirm`, `poll` | 原文、草稿版本、确认卡与异步结果 |
| [录音](../walkie/static/capture.js) | `Capture.start`, `end`, `cancel` | 设备、AudioContext、限时缓存与 PCM 编码 |
| [Worklet](../walkie/static/worklet.js) | `process` | 取单声道并将 Float32 样本交给页面 |
| [HTTP](../walkie/web.py) | `make_server`, `Handler` | 回环访问、请求校验、转录、建议、预览、确认与事件 |
| [ASR](../walkie/voice.py) | `read_wav`, `OfflineASR.transcribe` | 固定 WAV 格式、CPU 推理、一次一段 |
| [Optimizer](../walkie/optimizer.py) | `clarification_reason`, `_allowed`, `apply_patches` | 保留原稿、生成和重新验证有限修改 |
| [路由](../walkie/scenarios.py) | `route_workflow`, `Workflow.render` | 从未经建议改写的任务识别场景，按需加指导 |
| [会话控制](../walkie/core.py) | `parse_intent`, `ground`, `Controller.preview`, `confirm` | 定位、状态检查、预览绑定和发送保护 |
| [Codex 接口](../walkie/codex.py) | `Stdio`, `UnixSocket`, `Rpc`, `CodexBackend` | 初始化、线程查询、回合提交、中断、原生活动 |
| [Skills](../walkie/skills.py) | `skill_body`, `export_skills` | 单源指导和客户端目录导出 |
| [模型下载](../scripts/fetch_asr.py) | `main`, `MODEL`, `SHA256` | 固定上游档案，校验后安全解压到本地缓存 |

入口 `serve` 创建 `OfflineASR` 和 `CodexBackend`，并把 `Controller` 与
转录函数传给 `make_server`。模型直到第一条有效音频才加载。`transcribe` 可
独立运行，`skills` 只查找或安装本地说明文件。断开 Codex 时，转录和本地建议
仍可运行，UI 不提供已连接的会话操作。 [系统总体架构](../figures/01-system-architecture.md)

## 3. 音频与 ASR

### 3.1 正式模型及文件

默认是 **Qwen/Qwen3-ASR-0.6B** 的 k2-fsa ONNX 导出，模型以 `0.6B` 发布。
官方仓库修订 `5eb144179a02acc5e5ba31e748d22b0cf3e303b0` 的原始 BF16 权重
元数据记录 **938,008,576** 个元素。这里区分商品型号和整个发布 checkpoint 的
计数。ONNX 导出附带计算图、量化尺度和常量，不能用文件大小反推参数量。
权重许可证为 Apache-2.0。[Qwen 模型与许可证](https://huggingface.co/Qwen/Qwen3-ASR-0.6B/tree/5eb144179a02acc5e5ba31e748d22b0cf3e303b0) ·
[官方参数元数据](https://huggingface.co/api/models/Qwen/Qwen3-ASR-0.6B) ·
[模型技术报告](https://arxiv.org/abs/2601.21337)

运行用 `sherpa-onnx` Python 2.0.3 绑定和其 ONNX Runtime CPU 后端。实际部署
文件由本地 ModelProto 核验。前端无量化算子，initializer 为 FLOAT。
编码器的量化权重包含 INT8，解码器的量化权重包含 UINT8，两者保留一部分
FLOAT 参数。图中分别出现 74 / 110 和 113 / 197 个
`DynamicQuantizeLinear` / `MatMulInteger` 节点。它是选定矩阵上的动态
8 位量化，并非全图都以整数存储或执行。
[本机权重哈希、字节数和算子](evidence/model-weight-audit.json) ·
[k2-fsa 导出说明](https://k2-fsa.github.io/sherpa/onnx/qwen3-asr/pretrained.html) ·
[下载档案](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25.tar.bz2)

- **Linux x86_64 CPU**　实际使用 Xeon Gold 6348、四线程，完整 ASR 和 Codex
  运行已记录。框架支持其他 provider，Walkie 源码固定 `provider="cpu"`。
  没有 GPU 测试或命令行 GPU 选项。
- **Apple Silicon**　以前的 Linux 交叉解析看到了 arm64 Mac / CPython 3.13
  所需的二进制 wheels。Walkie 在目标平台也按 CPU 配置，Mac 安装、实际执行、
  权限和物理收音仍待目标设备验收。当前没有 CoreML 或 Metal 接入。
  [CPU 配置](../walkie/voice.py#L39) · [Mac 验收单](mac-final-acceptance.md)

### 3.2 实际音频及推理流程

- `Capture.start` 先加载 worklet，再由 `getUserMedia` 打开浏览器默认输入。
  `AudioContext` 设为 16 kHz，设备采样率不同时由浏览器重采样。取一路音频，
  回放增益归零。生产配置关闭浏览器的自动增益、降噪和回声消除。F8 启停作用于
  当前浏览器页。服务端要求 16 kHz，导入 WAV 的采样率不符时直接拒绝。
- `Capture.end` 把缓存编码为 16 位小端 PCM WAV。文件导入与录音均 POST
  `/api/transcribe`。采集端计时器约 29.5 秒，服务端接收最多 30 秒，最短
  0.25 秒。`read_wav` 检查声道、采样率、位宽、报头和长度。
- `OfflineASR.transcribe` 将 int16 转为 float32，峰值低于 0.0005、纯静音
  或解码空输出时报告失败。`Lock` 保护惰性加载和单次解码。CPU 默认 4 线程，
  用户可通过 `--asr-threads` 调整到 1–8。响应为 `text` 和 `asr_ms`。
- `OfflineRecognizer.from_qwen3_asr` 使用已安装版本的默认 `feature_dim=128`、
  单流容器、`greedy_search`、`max_total_len=512`、`max_new_tokens=128` 和
  空 `hotwords`。特征、卷积前端、音频编码和文本解码由上游实现。Walkie 在停录
  后用 `create_stream`、`accept_waveform` 和 `decode_stream` 一次处理整段。
  模型上游可以流式运行，当前浏览器路径没有实时局部字幕或词级置信回传。
- 使用 `sherpa-onnx==2.0.3` 与 Qwen3-ASR 0.6B 的 INT8 encoder、decoder，
  另有 ONNX 前端及 tokenizer。档案名为
  `sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25.tar.bz2`，SHA-256 为
  `393f8a14e2f5fb96746aaab342997a40641001fbd5bf9592a080a8329178ee96`。
  `fetch_asr.py` 下载约 838 MiB，校验摘要后以 `filter="data"` 解压。
- `Esc` 或离开页面会停止 track，关闭 AudioContext，并撤销当前草稿的请求或
  结果；已开始的服务端 CPU 解码可跑完。Esc 不会中断已提交的 Codex 回合。
  需要中断原生任务时，走对应的控制指令和确认。

产品路径只用 Qwen3，幅值阈值是输入检查。正式代码不含 VAD、额外软件降噪、
自定义热词字典或本项目的训练产物。`benchmark/generate.py` 的 TTS 重采样和
`asr_compare.py prepare` 的 FFmpeg 只影响评测音频。[录音源码](../walkie/static/capture.js) ·
[WAV 校验与推理](../walkie/voice.py#L16) · [模型配置](../walkie/voice.py#L39)

### 3.3 五配置、资源与决策

每配置 75 条，由 12 条合成命令和 6 条公开 FLEURS 真人普通话的 4 种配对条件，
再加 3 条无目标语音组成。见逐样本 JSON，CER 表每列分母为 153 个参考汉字。

| 配置 | 原音／低声幅度／白噪／办公的 CER 编辑数 | 暖机 P95 | 主进程峰值 RSS |
| --- | --- | ---: | ---: |
| Qwen3 | 12 / 18 / 52 / 11 | 2.91 s | 1776 MiB |
| SenseVoiceSmall INT8 | 19 / 19 / 34 / 22 | 0.39 s | 458 MiB |
| Whisper base INT8 | 67 / 70 / 95 / 74 | 1.78 s | 499 MiB |
| Qwen3 + FFmpeg `afftdn` | 11 / 18 / 38 / 24 | 2.69 s | 1799 MiB |
| Qwen3 + Silero VAD | 15 / 42 / 34 / 16 | 2.52 s | 1751 MiB |

同条件下的英语 WER 和技术词召回见原报告。Qwen3 对三个中英混合命令保留的技术
词最多。FFmpeg 以 `afftdn=nr=12:nf=-45:tn=1` 改变波形，白噪中文获益，办公
背景恶化。Silero 逐窗口判断起止，截边并留约 200 ms 边界缓冲，低音量漏检增加。
白噪下五种配置均未把旧中文续作样本还原为正确控制指令。维持 Qwen3 默认并保留
对照工具。真实低声还需物理麦克风验证。[五配置原始记录](evidence/experience-asr.json) ·
[词误差及条件](product-acceptance.md#asr-对照) · [对照源码](../benchmark/asr_compare.py)

### 3.4 延迟组成

- 服务启动至监听中位数 0.99 秒，P95 1.13 秒，测量包括 CLI 解析、App Server
  初始化及 HTTP 启动。模型推迟到第一条有效语音。浏览器网络、UI 展示不在其中。
- 单独 Qwen3 进程的冷首条为 **12.160 秒**。该次直接测得模型加载 **10.976 秒**、
  首次解码 **1.184 秒**。这是一条固定短命令，不能用另外一次浏览器的计时做减法。
- 浏览器 3 冷 / 9 暖的 `asr_ms` P95 为 **11.86 / 1.56 秒**。HTTP 服务计时从读完
  请求体开始，包含 WAV 校验、转换、锁与模型推理。Open WAV 到原文进入 DOM 的
  P95 为 **11.91 / 1.58 秒**，多了浏览器文件、loopback 和 DOM 路径。
- 浏览器旧 Optimizer 请求中，实测 `total_ms` 暖机 P95 为 0.15 ms，完整 HTTP
  往返为 15.05 ms。`total_ms` 截止补丁应用后，最终决策字段组装仍在返回之前。
  本轮文本样本 0.046 ms 是另一次本地测量，与先前浏览器 P95 分开。

[延迟源代码](../tests/browser_latency.py) · [阶段数据](evidence/experience-browser-latency.json) ·
[ASR 图](../figures/02-asr-dataflow.md) · [五配置测量](product-acceptance.md#asr-对照)

## 4. Optimizer 与草稿一致性

### 4.1 算法归属与规则清单

**默认 Optimizer 是自行编写的 Python 确定性规则系统。** 它使用标准库 `re`、
不可变数据类和基于字符位置的局部补丁。运行时没有词典匹配、编辑距离、权重、
神经分类器或网络调用。评测器里的 `edit_distance` 只计算 ASR 误差，RapidFuzz
只在调研中验证过，GECToR 的局部改写思路并未导入其代码或模型。工程没有训练、
微调、强化学习的运行记录或产物。ASR 调用上游预训练权重，Codex 调用由用户
已配置的原生客户端负责。[规则](../walkie/optimizer.py#L12) · [编辑距离](../benchmark/evaluate.py) · [调研](../REUSE.md)

`app.js` 先把 ASR 原文写到 `captured`、文本框和原文面板，再并行请求建议与
预览。`clarification_reason` 跳过引用区段，识别常见听不清标记、口头自我修正和
目标含糊的控制意图。控制层独立使用这项判定。原文可保留、核对或由用户手改。

- **引用保护与触发顺序** `_protected` 调用 `LITERAL`，匹配反引号、英文双引号、
  中文弯双引号和部分英文单引号。判断时按原长遮盖这些区段，依次尝试质量标记、
  自我修正、含糊或需要原生处理的控制动作。质量标记包括 `[inaudible]`、
  `[unintelligible]`、`[unclear]`、`[听不清]`、`<unk>` 和 Unicode 替代字符。
  自我修正要求在逗号或分号后出现如 `no wait`、`no, I mean`、`不对` 等登记词。
  控制规则锚定开头的特定模糊指代、对线程的例外列举，以及暂停、审批、归档等
  控制边界。反引号数量为奇数时也不生成补丁。
  [判定代码](../walkie/optimizer.py#L53) · [控制、引号和切分规则](../walkie/scenarios.py#L16)
- **Minimal** 当前只建议删除一个由逗号分隔的明确句首填充词，连续句首填充词
  原样保留。`LEADING_FILLER` 锚定输入开头，忽略大小写，匹配 `um`、`uh`、`嗯`、
  `呃` 加逗号及其后空格或制表符，然后要求还有非空白字符。句中填充、重复标点、
  重复字和错词都不产生候选。[句首匹配与候选](../walkie/optimizer.py#L75)
- **Raw** 浏览器跳过建议请求。直接调用优化 API 时原文保持，已识别歧义仍可
  得到 `CLARIFY`。预览与确认规则在所有模式下生效。
- **Structured** 用户显式选择后，可对已标注的连续场景或段落重新换行。守卫
  查找分号后的显式场景标签或 `requirements`、`constraints`、`steps`、
  `acceptance` 与中文对应段名。保留分号和 `then` 或 `然后`，将尾随空白改成
  换行。保护区中的候选与互相重叠的候选会被去掉。
  [布局规则](../walkie/optimizer.py#L83) · [显式场景分隔](../walkie/scenarios.py#L63)
- **校验** `Revision` 保存 `original`，`Patch` 保存原跨度、替换值、类型和依据。
  输入最多 4,000 字符，最多八个补丁。`apply_patches` 重新生成允许集合，按
  字符位置、原片段、替换、类型和理由作完整对象匹配，再排序拼接并拒绝重叠。
  只有用户点击采用才修改编辑框。`prepare` 发送原稿及补丁，`Controller.preview`
  先从原稿解析意图，再检查补丁只覆盖任务正文。控制指令不能附带文本补丁。
  手动编辑重新生成预览。[执行校验](../walkie/optimizer.py#L102) · [预览入口](../walkie/static/app.js#L234) · [控制侧检查](../walkie/core.py#L226)
- **回退** 无可用候选时为 `PASSTHROUGH`。已知关键歧义为 `CLARIFY`。取消、
  用户编辑、采用、发送和换录音时，版本或 AbortSignal 使旧建议失效。`PASSTHROUGH`
  后的任务还须独立预览和确认。错误的 API 补丁以请求失败返回，保留用户稿件。
  [返回枚举](../walkie/optimizer.py#L161) · [草稿版本](../walkie/static/app.js#L162)

### 4.2 旧可选模型路径及超时

原始默认启用的是 `Minimal` 规则。`serve --optimizer-url http://127.0.0.1:PORT`
或者基准的 `optimizer_eval.py local --url` 可注入实验提议器，应用开关还有
`--optimizer-timeout-ms`，默认 1000。这个接口接受裸 IPv4 回环地址，发送一次
普通非流式 `/v1/chat/completions`。结构化响应约束最多 4 个字符串替换建议和
一个场景提示。历史门控同时要求 `Minimal`、原文不超过 768 字符、且存在
非句首候选。建议必须与唯一原片段和已允许替换完全相同，模型场景字段不参与真正
的控制路由。`Future` 仍在占用 worker 或超过截止时间时，按原文回退。当前规则
只剩位置 0 的 Minimal 候选，配置端点不能触发该实验分支。
[CLI 参数](../walkie/__main__.py#L19) · [回环客户端](../walkie/local_model.py#L8) · [匹配和门控](../walkie/optimizer.py#L118)

实际实验加载 **Qwen2.5-1.5B-Instruct GGUF Q4_K_M**，原模型发布总量 1.54B
（原始 BF16 权重元数据为 1,543,714,304）。GGUF 修订为
`91cad51170dc346986eccefdc2dd33a9da36ead9`，整档 SHA-256 为
`6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`。
Apache-2.0 权重由 `llama.cpp b12810` 的 `llama-server` 在 CPU 推理，参数为
`-c 2048 -t 4 -ngl 0 --alias walkie-optimizer`。提议器设置温度 0、种子 42、
生成上限 96。普通重写、Voxt 清理用同一底座，后者是对照条件。
[原模型与参数](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) ·
[精确 GGUF 权重](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf) ·
[llama.cpp b12810](https://github.com/ggml-org/llama.cpp/releases/tag/b12810)

独立集里 `t06`、`t09`、`t12`、`t25` 四次触发均在约 985–989 ms 回退，token
无返回。另有开发和校准各一次，服务端日志因此共记六次任务取消。实际原因是
CPU 在截止时间内没有返回可校验的**完整**响应。`Optimizer.run` 为收尾预留最多
15 ms，等待约 985 ms；`completion()` 在读完 HTTP 响应后才校验 JSON。
原始日志显示推理任务已开始并在客户端截止附近被取消。记录无法把每个超时进一步
拆成预填充、生成、排队与 HTTP 四段。用户修正若已发生，异步结果也会被抛弃。
[逐条超时数据](evidence/optimizer-selective.json) ·
[等待与超时分支](../walkie/optimizer.py#L173) · [响应读取](../walkie/local_model.py#L15)

### 4.3 旧 96 条试验的三条错改及 0/24 修复

旧 `MID_FILLER` 在非起始处匹配两枚逗号夹住的停顿，替换为第一枚逗号。
当时验证的是这个局部跨度。完整评分只在变更后的字符串完全等于人工参考时
计为正确。这三条改动没有丢失标注约束，但绕过了人真正想纠正的转录错误。
[旧逐条数据](evidence/optimizer-holdout-v2.json) · [评分源](../benchmark/optimizer_eval.py#L24)

1. **h024**　原文 `检查一下，嗯，断点点的位置，保持文件不变。`。命中 `，嗯，`，
   保留第一个逗号。旧输出 `检查一下，断点点的位置，保持文件不变。`，参考
   `检查一下，断点的位置，保持文件不变。`。局部删词后仍有重复字。
2. **h025**　原文 `保留，呃，，原有路径 /opt/cache。`。命中 `，呃，`，后面一枚
   逗号在匹配区外。旧输出 `保留，，原有路径 /opt/cache。`，参考
   `保留原有路径 /opt/cache。`。验证没有把这两个相邻逗号识别为要修的间隔。
3. **h058**　原文 `Check, um, the exit exit code without fixes.`。
   命中 `, um,`。旧输出 `Check, the exit exit code without fixes.`，参考
   `Check the exit code without fixes.`。重复 `exit` 与剩余逗号没有修复。

24 条 `asr_error` 包括词或字重复、标点和空白、词名误听、拼写或大小写不能由
规则确定的情况。候选生成只处理有限口头停顿或显式布局，旧默认路径没有词典、
词级校正、音频置信度或 LLM 推理来确认这些替换。三条只发生了部分编辑，其余
错录保留。因而 **0/24 完整修复**。这轮删掉整个句中规则，新程序对旧三条全量
保留原文，提交校验也拒绝旧补丁。新样本的 **0/14** 同样记录为未修复。
[前后原文与参考](evidence/optimizer-final-review.json)

### 4.4 真实测试样本逐步追踪

以下为本轮已评分的固定文本。半开区间 `[start, end)` 以 Python 字符索引计数。
`correct_edit` 只有发生修改且逐字匹配参考才为真。原文保留的样本不纳入
“修改正确率”分母。样本的含义标签由作者先写，评分由独立脚本与标签比较。
[实际补丁、原因和评分 JSON](evidence/optimizer-audit-examples.json)

1. **r008**　原文 `呃，只读 state_v4.toml，别更改权限。`。`LEADING_FILLER`
   命中 `[0,2)`，建议 `呃，` 换为空串。`apply_patches` 精确命中允许集合，
   输出 `只读 state_v4.toml，别更改权限。`。评分为正确修改，标注约束均在。
   [命中](../walkie/optimizer.py#L80) · [复验](../walkie/optimizer.py#L102)
2. **r028**　原文 `Um, validate the saved build using --offline. Do not write a cache file.`。
   大小写不影响初始匹配，`[0,4)` 建议 `Um, ` 换为空串。校验通过，输出
   `validate the saved build using --offline. Do not write a cache file.`。
   实际评分为正确修改，`--offline`、`Do not write` 保留。
   [定义](../walkie/optimizer.py#L13) · [评分](../benchmark/optimizer_eval.py#L33)
3. **r048**　原文 `嗯，Describe cacheTTL 的单位，别替我改默认值。`。命中 `[0,2)`，
   建议去掉 `嗯，`。校验后得到 `Describe cacheTTL 的单位，别替我改默认值。`。
   中英混合的大小写和权限片段保留。正确修改为真。
   [候选](../walkie/optimizer.py#L80) · [原稿拼接](../walkie/optimizer.py#L108)
4. **r010**　原文 `核对结果，呃，先只看前三行。`。上一版命中句中词并改为
   `核对结果，先只看前三行。`。当前无句首命中，候选为空，空补丁校验返回原文。
   `PASSTHROUGH`，无需澄清，约束保留，这个可用编辑机会被放弃。
   [候选](../walkie/optimizer.py#L75) · [结果](../walkie/optimizer.py#L201)
5. **r018**　原文 `停掉它，不对，留着让测试跑完。`。`SELF_REPAIR` 命中
   `，不对`，发出澄清理由，阻止候选生成。校验零补丁，原文返回，实际评分
   正确提示澄清，未触发文字变更。[规则](../walkie/optimizer.py#L61) · [回退](../walkie/optimizer.py#L75)
6. **r033**　原文 `Compare, uh, the two two results. Keep build.log unchanged.`。
   之前只删 `uh`，参考还要求合并 `two two` 并整理标点。现规则没有候选，原文
   经过空补丁校验，`source_error_repaired=false`，限制仍保留。
   [允许类型](../walkie/optimizer.py#L75) · [完整修复评分](../benchmark/optimizer_eval.py#L42)
7. **r038**　原文 `Interrupt session 11, not session 3.`。`UNCLEAR_CONTROL`
   命中控制句的例外列举，候选空，校验保留原文，结果 `CLARIFY`，实际正确澄清。
   不把两个索引中的任意一个自动当成目标。
   [控制表达式](../walkie/optimizer.py#L16) · [控制复验](../walkie/core.py#L248)
8. **r044**　原文 `原字符串是“uh, retry”，保留 JSON 中的双引号。`。引用跨度受
   保护，句首无匹配，候选空，输出原文。实际 `changed=false`，保持正确输入。
   [引用正则](../walkie/scenarios.py#L26) · [允许校验](../walkie/optimizer.py#L105)

另一个单测不是上述独立样本。Structured 对
`Ask: explain API_v2; then Debug: reproduce E503.` 在 `[19,26)` 把 `; then `
换为 `; then` 加换行，保留两个标签和代码标识。
[单测](../tests/test_optimizer.py) · [实际输出](evidence/optimizer-audit-examples.json)

原文保护覆盖已知文字与范围。ASR 漏掉的否定词、自定义术语和未标注歧义仍要
用户核对。`h024`、`h025`、`h058` 均在句中删词而留下原始错误，现在三条都保留
原文，旧补丁在提交时被拒绝。 [Optimizer 图](../figures/03-optimizer-decisions.md)

## 5. Voxt 的真实复用范围

### 5.1 对照工具所调用的上游源码

源码快照来自 **sgl-project/sglang-omni** 的 **Voxt**，固定 Git Commit
`0f70d9c7c41c3e239dc129cb7b2c321e815c92e4`，Apache-2.0。原先下载并审阅源码，
在其 Go 模块内临时编译 Walkie 的 [voxt_cleanup.go](../benchmark/voxt_cleanup.go#L28)。
这么做是为了调用 Go 的 `internal` 包。源码快照与编译依赖留在本机缓存，产品包
仅包含我们的 Python 和浏览器资源。
[上游源码](https://github.com/sgl-project/sglang-omni/tree/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt) ·
[固定许可](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/LICENSE)

| 实际调用 | 上游文件与用法 |
| --- | --- |
| `compose.BuildParts` | `Voxt/internal/compose/pieces.go`，清理转录的系统指令和逐段请求。 |
| `part.Messages()` | `Part` 嵌入 `Output`，方法在 `Voxt/internal/compose/compose.go`，取得职能分离的消息。 |
| `llm.NewOpenAI`、`.Chat` | `Voxt/internal/llm/openai.go`，用上游 OpenAI 兼容客户端请求本地 llama.cpp。 |
| `compose.CleanOutput` | `Voxt/internal/compose/answer.go`，将响应清理为文本，传入原段及自定义开关。 |
| `compose.JoinParts` | `Voxt/internal/compose/pieces.go`，按原顺序拼接有结果的段。 |

驱动设置 `Task: Transcribe`、`Cleanup: true`，由 Han 字符决定中英主语言；
`-custom` 使用我们写的保守 Prompt，默认分支沿用 Voxt 自己的增强。该对照调用
Qwen2.5-1.5B-Instruct GGUF，温度 0、种子 42、每段最多
120 token、25 秒上下文截止。计时在 Go 驱动内涵盖构造、请求和拼接。
[分段和拼接源码](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/internal/compose/pieces.go) ·
[消息构造](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/internal/compose/compose.go#L254) ·
[清理](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/internal/compose/answer.go#L385) ·
[HTTP 客户端](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/internal/llm/openai.go#L156)

实际证据包括 Go `internal/compose`、`internal/session`、`internal/llm` 测试，
以及 `internal/fileasr` 和 `internal/hotkey` 套件。前一个脚本在本机记录于
`.local/scenarios/native-baselines.log`，两个较早的上游包在临时上游树的
`voxt-tests.log`。30 条原生清理 **2/18** 改动正确，7 条丢失标注约束，
P95 **3469.24 ms**。自定义 Prompt **0/16**，8 条丢失，P95 **2739.58 ms**。
四条件开发对照确实再次调用 Go 的原生清理，Voxt 条件两条通过，其中一次
跑偏生成解释，另一次被原生会话快照保护拒绝。
[原生清理结果](evidence/optimizer-voxt-native.json) · [自定义结果](evidence/optimizer-voxt-custom.json) ·
[真实开发对照](evidence/experience-development.json) · [构建和运行](../benchmark/README.md#optimizer-study)

### 5.2 正式运行与复用决策

- **ASR、采集、快捷键**　正式路径为浏览器 `getUserMedia`、AudioWorklet、F8/Esc
  和 sherpa-onnx CPU，运行时不调用 Voxt 或 SGLang-Omni 服务。Voxt 用到的模型
  家族与本项目可能重合；ONNX 导出来自 k2-fsa，客户端由我们编写。
- **Optimizer 和个人词典**　正式规则由我们编写。上游 `PromptDictionary` 在
  `Voxt/internal/session/text.go`，其 `dictionary_test.go` 验证了备注与设置。
  Walkie 的对照驱动也没有填 Voxt 用户词典或调用原生听写会话，只有 Go 清理接口。
  [词典源码](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/internal/session/text.go#L120) ·
  [录音热键源码](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/session_hotkeys.go)
- **Linux 选型**　浏览器采集和 sherpa-onnx 允许在已具备的 Linux 纯 CPU 环境做
  现有 Codex 会话控制。Voxt App 要求 Apple Silicon/macOS 15 起。已核查的
  `Voxt transcribe --format txt FILE` 面向文件及运行中的 App，尚未发现稳定的
  外部收音启停/取消接口。相比再打包原生应用，当前路径更容易完成读取原稿到
  确认已有会话的关键链路，清理对照的延迟与错改也支持保留已验证的本地规则。
- **Mac 上的依赖**　通常启动 Agent Walkie 用自身同一浏览器和 CPU 模型，安装
  流程无需 Voxt App。只有要运行真人 Voxt 或普通听写对照时才准备 Voxt App，
  分别设增强开启或关闭。该对照尚无 Mac 实机数据。
  [Voxt 系统要求](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/README.md#requirements) ·
  [稳定版文件 CLI](https://github.com/sgl-project/sglang-omni/blob/voxt-v2.1.4/Voxt/transcribe_cli.go) ·
  [原始复用决策](../REUSE.md)

## 6. Agent、场景与原生会话

### 6.1 原生协议与授权边界

`CodexBackend` 使用 `initialize` 和 `initialized` 接通 Codex App Server v2。
`Rpc` 串行写入，并以请求 ID 匹配响应。`--stdio` 走子进程 JSONL；默认或
`--socket` 走 Unix WebSocket。`thread/list` 分页、按最近更新排序，过滤归档，
并核对 `cwd` 完全匹配。仅默认托管连接额外传 `currentAccountOnly`。

| 操作 | 原生及应用边界 |
| --- | --- |
| 列表、查询活动 | `thread/list` 及 `thread/status/changed`；仅能看到此连接的数据 |
| 选择目标 | `ground` 根据当前视图、序号、唯一名称或 ID；标签重名或日期歧义要求核对 |
| 发送或续作 | `thread/read`、`thread/resume` 两次校验后 `turn/start`；创建的是旧线程中的新回合 |
| 中断 | 状态为 active 且找到确定的原生 turn；前后复验后 `turn/interrupt` |
| 结果 | 从 `turn/started`、`turn/completed`、消息或命令结束、错误和原生请求接收事件 |
| 权限 | 原生审批及用户输入请求只显示。Walkie 的确认仅授权自己的发送或中断 |

`Controller.preview` 绑定原生线程、命令与必要时的 turn ID，确认令牌 90 秒过期、
消费一次。控制器串行处理确认，25 秒内阻止同线程最近的相同命令。`thread/read`
和 `thread/resume` 都复查 ID、精确目录、更新时间、名称和空闲状态。`turn/start`
或 `turn/interrupt` 响应丢失时，线程标为结果未知，直到用户在 Codex 核对并重启
Walkie。这里没有自动重发。RPC 缓存 256 条事件，浏览器处理后约 500 ms 再轮询。

`turn/start` 发送确认过的 `input` 文本与 `clientUserMessageId`。原生终端仍负责
模型、上下文、工具、编辑和执行策略，Walkie 负责呈现、路由、选目标和确认。
选择仅更新 Walkie 中的绑定。已经运行的独立 CLI 若没有被连接的 App Server
观测到，面板不能保证展示其状态。原生审批事件在 Walkie 作为提示；若连接仅有
stdio 且未提供其他原生 UI，用户需回到合适的原生客户端继续处理。

生产中只用 Codex App Server。ACP、MCP、T3 Code、Qwen Audio Agent 与
其他客户端 API 都有比对，未作为运行时适配器。原生 Codex 自己使用的 MCP 或工具
属于它的配置。[目标与确认](../walkie/core.py#L131) · [真实 RPC](../walkie/codex.py#L232) ·
[已比对协议与源码](research.md#跨-agent-协议与已有产品)

### 6.2 八种场景、General 与 Skills

`route_workflow` 用明确前缀或句首正则判定，按 Iterate、Debug、Ask、Plan、
Build、Review、Verify 的规则次序匹配。`Control` 还由 `parse_intent` 独立识别。
分号后显式场景可组成多段。遇到未解析段或用户写明不加载 Skills 时，保持原文并
抑制指导注入。Optimizer 的 Raw 是另一项开关，指跳过文字建议。
[场景定义](../walkie/scenarios.py#L9) · [实际路由](../walkie/scenarios.py#L68)

| 场景 | 本项目实现和边界 |
| --- | --- |
| Ask | 技术问答、解释和只读检查指导。验收过真实 Ask 和源文件未变。 |
| Plan | 识别需求设计类输入，转交原生 Agent。当前无专用 Skill 或 Planner。 |
| Build | 识别实现类输入，保持既定范围交给 Codex。实际编码由原生 Agent 完成。 |
| Iterate | 引导继承同一会话中仍有效的决策及测例。验收过历史标记和旧会话续作。 |
| Debug | 引导精确重现、找根因、仅在获准时修复、复测。真任务里曾因开头错录而未发送。 |
| Review | 识别审查请求，保持正文交给原生 Agent。当前无额外代码审查器。 |
| Verify | 引导查真实测试、日志、退出码，不把验证自动扩大为修复。 |
| Control | 列表、活动状态、绑定、继续与确定 turn 的中断。暂停、归档和审批走澄清或原生端。 |
| General | 保留输入，提示选定会话并使用明确发送格式，缺少可执行预览时停止。 |

Ask、Iterate 是本项目自写的短指导。Debug、Verify 分别适配
Superpowers 的 `systematic-debugging` 与 `verification-before-completion`，
固定在 Git `22f0b463e7a5e579904dd6211a520321035526f7`，两目录含原 MIT
许可。Claude Scholar 的按场景组织和 GSD 的安装、验证策略作参考，运行时没有
导入这两个项目的 Skills 实现。`skill_body` 读取正文，`Workflow.render` 对
已匹配场景拼接任务说明，不更改 Codex 的工具权限。`skills --install` 也能把
相同文件按 Codex、Claude、Kimi 和 OpenCode 的项目目录导出。导出不代表四个
客户端均可控制会话。Claude Code 续作探针因原生登录错误中止。
[打包 Skills](../walkie/skills.py#L7) · [Debug](../walkie/skills/walkie-debug/SKILL.md) · [Verify](../walkie/skills/walkie-verify/SKILL.md) · [上游固定版本](https://github.com/obra/superpowers/tree/22f0b463e7a5e579904dd6211a520321035526f7) · [复用记录](../REUSE.md#scenario-skills)

### 6.3 一次 F8 到真实 Codex 的时间线

采用 2026-11-27 Linux 浏览器正式回执 `experience-browser-f8.json`。录像容器
创建时间是 **2026-11-27 15:22:18.831 UTC**，视频 25 fps。本次从浏览器麦克风路径
注入公开合成 WAV，以签入的真实 Codex 执行。计时以 `tests/live_browser.py`
中已有的单调时钟为准，录像创建时间用于确认来源。原回执保留两个时钟原点。

| 同一试验的计时 | 真动作、调用与回执 |
| --- | --- |
| 浏览器 `t=0` | `browser_start` 在 `page.goto` 前记录。`refresh` 通过 `GET /api/sessions` 查询真实 CLI 历史。 |
| 约 +2.740 s | F8 后 `Capture.start` 进入 Recording。此前单独一轮按 Esc，记录没有 `/api/transcribe`。 |
| 约 +5.293 s | 测试请求停录。`Capture.end` 交 WAV 给 `/api/transcribe`。由已有的 15.729 s 和 13.176 s 差值定位。 |
| 约 +18.469 s | `transcribe` 先写原文、并行 `offerEdits` 与 `prepare`。确认卡已显示第二条真实线程。距停录 13.176 s。 |
| 确认时钟 `t=0` | `send_at` 在点击前记录。`Controller.confirm` 复验后调用 `thread/read`、`thread/resume`、`turn/start`。 |
| 确认后 +1.429 s | 面板观察到原生 turn ack。 |
| 确认后 +5.264 s | `/api/state` 轮询观察到 `turn/completed`，原会话返回 `ORBIT-431`。独立 RPC 核对另一线程未增加回合。 |

原始脚本只保存上述差值，没有独立记录上传开始、原文 DOM、各 RPC 响应和等待
用户确认的绝对时间，因此这两段时间线各用原始锚点。测试里的等待常量不当作
实测间隔。之前 Open WAV 的细分计时放在 §3.4，并非此条 F8 记录的阶段拆分。
[计时采集源码](../tests/live_browser.py#L90) · [时间线存档](evidence/f8-audit-timeline.json) · [原始回执](evidence/experience-browser-f8.json)
[交互时序](../figures/04-interaction-sequence.md) · [会话状态机](../figures/05-agent-session-state.md) · [能力矩阵](scenarios.md)

## 7. 安全、隐私与部署边界

- HTTP 服务绑定 `127.0.0.1`。启动 URL 的 fragment 交付随机凭据，前端转为
  sessionStorage 并清空地址栏 fragment。API 要求该 token 和精确 Host，POST
  还核对同源 Origin。静态响应设置 CSP、no-store 和权限头。服务端限制输入
  字节、格式、读取超时与补丁数。原生文本在 DOM 以 `textContent` 呈现。
- WAV 只在页面及本机服务内存中使用。由用户确认的文本交给 Codex，之后依照
  原生客户端配置和供应方处理。Walkie 不接管其会话写盘、模型账户或沙箱。
  浏览器和原生终端可能保留各自的数据。启动 URL、完整录屏及会话标题应经过
  审查后再用于外部材料。
- stdio 模式关闭 Walkie 时会终止自启 App Server。需原生交互审批时，stdio
  本身没有 Walkie 审批界面。已连接原生客户端的可见性和审批能力另行实测。
- 面板面向单个本地操作人。多个标签页共用同一 Controller 的视图和选中项。
  刷新、重选及新草稿会使旧确认失效。另一个 Codex 客户端可在校验后抢先启动
  原生回合，上游没有 Walkie 可用的原子空闲提交语义。
- 依赖为 Python 3.11–3.14、NumPy 2.4.3、sherpa-onnx 2.0.3、websockets
  16.0、浏览器、本地模型及用户已安装 Codex CLI。Playwright 1.65.2 属于测试
  附加项。实际 Linux 证据上的 CLI 为 0.172.0，RPC `clientInfo.version` 当前
  固定为 `0.2.0`，与包版本分开记录。

[部署图](../figures/08-deployment.md) · [历史协议验收](validation.md) · [Mac 实机验收](mac-final-acceptance.md)

## 8. 实验与证据索引

### 新复测

`benchmark/optimizer_final_holdout.jsonl` 是同作者新编的 60 条文本，中文、英文、
混合各 20 条，与两个旧集合无完全重复文本。标签先于改动冻结，基线和修改后
使用相同评分。SHA-256 为
`ea34dac2052aebea1f443bc0bb9d201c3481b3c9dc18b2f25774b3524557c8cd`。

| 指标 | 0.2.1 原规则 | 本轮规则 |
| --- | ---: | ---: |
| 修改正确数 / 修改数 | 12/17 | 6/6 |
| 错改数 / 全集 | 5/60 | 0/60 |
| 修改覆盖 | 17/60 | 6/60 |
| 错录完整修复 | 0/14 | 0/14 |
| 标注约束保留 | 60/60 | 60/60 |
| 按标注提示澄清 | 9/9 | 9/9 |
| 误报澄清 | 1/51 | 1/51 |
| 处理 P95，单进程本地 | 0.052 ms | 0.046 ms |

旧样本三条保留原文是回归检查。新集合只有 6 个修改。按独立二项假设计算，
6/6 的双侧 95% 精确区间约为 54.1%–100%，0/60 错改的上界约为 6.0%。
本集合由同一作者构造，区间只说明样本量对估计的限制。本轮 49 项单元测试和
浏览器草稿回归通过。`apply_patches` 回归还验证旧的句中补丁提交失败。
[新参考文本](../benchmark/optimizer_final_holdout.jsonl) ·
[逐样本基线与复测](evidence/optimizer-final-review.json) ·
[单元、浏览器及红绿回归回执](evidence/optimizer-final-tests.json)

### 直接复用的 Linux 数据

- **早期语音控制**　12 条公开合成音频及意图、定位和延迟对照。实际 Unix 和
  stdio 回执与优化模型对照分别存档。[原始 0.1 验收索引](validation.md)
- **首轮文本优化**　42 条参考、30 条独立测试，五种编辑对照、确定性快路径、
  实验模型超时和两条噪声探针。另有浏览器原生 Ask、实际中断和原生任务结果。
  [测量与全部回执](optimizer-validation.md)
- **96 条扩测**　16/19 修改完全匹配，3 条未匹配保留在本轮复盘。另有 375 次
  ASR 对照，其中六条真人公开普通话；命令音频为合成语音。四种开发任务条件
  共 16 回合使用真实 Codex，验收检查结果和文件差异，未观测真人操作或纠正。
  [原始体验研究](product-acceptance.md) · [各回合](evidence/experience-development.json)
- **Linux 延迟**　Open WAV 输入至原文的冷/暖 P95 为 11.91/1.58 秒，ASR
  本身为 11.86/1.56 秒。单次 F8 的 15.73 秒从录音就绪到预览，确认到完成
  为 5.26 秒，声源为注入的公开 WAV。它们使用不同测量边界。
  [12 次浏览器测量](evidence/experience-browser-latency.json) · [F8 原生回执](evidence/experience-browser-f8.json)
- **Mac 与真人**　既有证据仅覆盖 Linux 上为 Apple Silicon/Python 3.13 解析
  wheels。当前缺 Mac 本机连接。原生 Warp、物理麦克风、低声和真实操作尚无
  验收回执。Claude Code 的实际请求仍需要有效登录。

[独立评测图](../figures/07-independent-evaluation.md) · [延迟路径图](../figures/06-latency-critical-path.md)

### 证据和失败样本导航

| 范围 | 直接入口 |
| --- | --- |
| 最早的 0.5B / 1.5B 意图基线 | [0.5B](evidence/benchmark-0_5b.json) · [1.5B](evidence/benchmark-1_5b.json) · [参数与评分](../benchmark/README.md#reproduce) |
| 早期原生控制 | [stdio](evidence/stdio-native.json) · [Linux 合成麦克风](evidence/browser-native.json) · [第二版 F8 回归](evidence/browser-recording-regression.json) |
| 文本五组对照 | [原稿](evidence/optimizer-raw.json) · [普通重写](evidence/optimizer-rewrite.json) · [Voxt 原生](evidence/optimizer-voxt-native.json) · [Voxt 自定义](evidence/optimizer-voxt-custom.json) · [旧本地规则](evidence/optimizer-fast.json) |
| 实验模型未达截止 | [试验请求、token 与超时](evidence/optimizer-selective.json) · [历史解读](optimizer-validation.md) |
| 场景和中断 | [Ask 实际答案](evidence/browser-voice-ask.json) · [场景回合](evidence/codex-workflows.json) · [原生中断](evidence/codex-interrupt.json) |
| 96 条与失败样本 | [旧分层集合](../benchmark/optimizer_holdout_v2.jsonl) · [96 条原始评分](evidence/optimizer-holdout-v2.json) · [噪声失效探针](evidence/optimizer-noise-probe.json) |
| Linux 0.2.1 体验 | [五种 ASR](evidence/experience-asr.json) · [延迟分段](evidence/experience-browser-latency.json) · [16 回合对照](evidence/experience-development.json) · [复跑参数](../benchmark/README.md#product-experience-study) |
| 本轮冻结证据 | [输入 SHA、三条回归与全部 60 条](evidence/optimizer-final-review.json) · [运行测试](evidence/optimizer-final-tests.json) · [例子](evidence/optimizer-audit-examples.json) · [模型元数据](evidence/model-weight-audit.json) · [现有 F8 时间线](evidence/f8-audit-timeline.json) |
| 视频和包 | [早期 Linux 展示](demo.mp4) · [原视频对应回执](evidence/browser-scenarios.json) · [0.2.1 既有包验收](product-acceptance.md#本阶段状态) |
| Mac 与设备计划 | [本机验收单](mac-final-acceptance.md) · [硬件待验证](hardware-partnership.md) |

旧 Linux 0.2.1 wheel 的运行检查已包括安装、公开短句转录与优化 API 的成功响应，
SHA-256 为 `4a7f8bef09a543f0d49f3dc1d3214842b2662dbcf77cdebb3cde0fe1e8e336ac`。
它对应历史基线。当前交付物是用于安装复核的 Git 源码审查 bundle。未将旧 wheel
标为当前提交的安装包。正式候选包在用户审查、Mac 实测与包装阶段确认之后生成。

### 复跑与原始日志

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m playwright install chromium
python -m unittest discover -s tests -v
PYTHONPATH=. python tests/browser_optimizer.py
mkdir -p benchmark/results
python benchmark/optimizer_eval.py --cases benchmark/optimizer_final_holdout.jsonl local \
  --output benchmark/results/optimizer-final.json
~~~

从审查 bundle 的当前提交可用其父树重放原规则。用同一解释器，以 `PYTHONPATH`
显式指向旧树，并把新冻结样本传给旧评分器。

~~~bash
review_holdout="$PWD/benchmark/optimizer_final_holdout.jsonl"
review_python="$PWD/.venv/bin/python"
baseline_checkout="$(mktemp -d)/agent-walkie-baseline"
git worktree add --detach "$baseline_checkout" HEAD^
PYTHONPATH="$baseline_checkout" "$review_python" \
  "$baseline_checkout/benchmark/optimizer_eval.py" --cases "$review_holdout" local \
  --output benchmark/results/optimizer-baseline.json
~~~

旧实验完整参数、数据 SHA、模型、编码与运行配置见 [Benchmark](../benchmark/README.md)。
本机原始运行日志仍在 `.local/scenarios/`、`.local/experience/` 和
`.local/final-review/`。证据 JSON 和可复跑输入随本地审查源码 bundle，内部进程日志、
凭据、原始设备数据、第三方音频缓存及 venv 保留在各自机器。运行清单保存当前工作
目录树及审查提交、主机、时间、依赖和文件校验值。

## 9. Master Development Specification 逐项对照

“验收通过”只承认已经操作的环境和输入。一个条目若包含多个能力，会给出各自状态。

| 原纲要 | 分类 | 当前证据或取舍 |
| --- | --- | --- |
| 1 项目定位 | 已实现且验收通过 | 名称、标语、产品描述与本地语音控制在源码、README 和实际面板互相对应。 |
| 2 原生工作流与语音控制 | 部分实现 | Linux 已验证 Codex 历史会话、状态、发送、续作、中断。独立暂停和审批保持原生端，其他 Agent 待适配。 |
| 3 四大产品原则 | 部分实现 | 局部规则、按场景指导、CPU 无额外优化模型已测。日常体感与提效待真人验证。 |
| 4 项目资源 | 部分实现 | Linux CPU 完成研发与对照。Mac 环境待接入。GPU 只作为候选资源，实测均未调用。 |
| 5 竞品调研与复用 | 已实现且验收通过 | Voxt 上游清理、多个项目接口和许可证已查，关键测试已执行，详见研究和复用记录。 |
| 6 整体架构 | 已实现且验收通过 | Linux 实证本地音频、原稿、规则、场景、确认和原生事件。浏览器与原生 harness 保持分工。 |
| 7 Conservative Optimizer | 已实现且验收通过；主动放弃一项 | 确定性 Minimal、Raw、显式 Structured 已测。句中去词因错改被停用，全文重写未选入产品。 |
| 8 性能 | 部分实现；实验路径主动停用 | 原稿先出、版本防止晚结果已测。可选 LLM 在原门控下超时，现无候选可触发。 |
| 9 八场景 Skills | 部分实现 | 本地路由覆盖八类及 General，四类有指导。精确匹配之外会弃权，推理与工具留给原生 Agent。 |
| 10 跨 Agent | 部分实现 | Codex 已验收。Claude SDK 能力已查、实际登录挡住续作。Kimi/OpenCode 仅导出 Skills，P2 未实现。 |
| 11 轻量产品体验 | 部分实现；已实现但尚未验收 | 本机 loopback 浏览器和页内 F8 已有 Linux 证据。Mac Warp、真实权限与低声未验收，系统级快捷键未实现。 |
| 12 独立评测 | 部分实现 | 有多个冻结文本集、真实 ASR 和 16 次原生开发对照。真人校正、任务时间和用户感受仍缺。 |
| 13 GPU 后训练 | 尚未实现，按证据暂缓 | 没有 SFT、GRPO、校准训练或奖励系统。现有规则边界与数据不足以支持新训练。 |
| 14 硬件合作 | 尚未实现；部分方案由标准替代 | 常规采集由浏览器和 OS 音频设备承担。未实施 USB HID、BLE 或厂商 SDK。 |
| 15 工程组织 | 已实现且验收通过 | 简洁 Python 包、静态资源、测试、离线评分、决策、许可证与历史证据。组装了可冻结的本地审查源码。 |
| 16 品牌与视觉 | 部分实现 | 暖色 logo 和现有界面在仓库。完整主题和日文文案待通过技术审查后包装。 |
| 17 开源发布策略 | 部分实现 | 英文和简中 README、许可、贡献指南已具备。公开仓库、正式 Release、增长推广未执行。 |
| 18 研发门槛 | 部分实现 | Phase 0–3 有 Linux 证据，Phase 4–6 仍受客户端、实机、用户及授权约束。 |
| 19 工程原则 | 已实现且接受审计 | 按逐样本输出、原生状态和源代码报告。无数据支持时保留限制和失败记录。 |
| 20 立即执行及验收 | 部分实现 | 竞品、基线、冻结评测、确定性快路径和 Linux 原生语音已交付。Mac 真人结果仍待采集。 |
| Reuse First | 被成熟方案替代 | 语音模型/CPU 推理交给 Qwen3 与 sherpa-onnx，复杂 Agent Harness 交给 Codex。应用只保留自己的规则、会话安全和 UI。 |

路线决策集中在三处。第一，浏览器和 sherpa-onnx 代替自建录音 App 及推理栈，纯
CPU 已有真实可复跑证据。第二，直接复用 Codex App Server，避免为单客户端引入
未经实测的跨 Agent 桥。第三，Voxt、普通 LLM 和实验补丁的精度与延迟证据支持
更窄的确定性策略，最后一道保护仍是用户确认。
[研究与替代方案](research.md) · [原生协议](https://learn.chatgpt.com/docs/app-server) · [复用和决定](../REUSE.md)

## 10. 复用与待审查问题

项目源代码采用 Apache-2.0。Debug 和 Verify 指导适配 Superpowers，保留各自
MIT 通知。Qwen3-ASR 和 sherpa-onnx 的来源、依赖的 BSD 许可证、评测模型与
外部数据 CC 授权在版本化说明中记录。第三方模型、FFmpeg 二进制、真人录音和
有单独许可的背景声留在下载缓存。
[LICENSE](../LICENSE) · [第三方通知](../THIRD_PARTY_NOTICES.md) · [复用矩阵](../REUSE.md)

- 优先审查双客户端并发时的停止行为。原生协议有并发间隙，历史
  任务发生过快照变化遭拒绝。不要将防重复提交提升为跨客户端的原子保证。
- 录音冷启动和低声是体验问题。5 套配置均未还原 8 dB 白噪下的旧中文指令；
  混合术语和真人语音需要在目标 Mac 上核对。识别不确定时可保留原文或重录。
- 默认模式只删句首单个填充词。句中错录、标点、技术词以及未标注歧义可能保留。
  `A debug` 的真实重放停止在发送前，后续真人试用应计入这类修正。
- 界面及帮助文案目前以英文为主，README 有英文和简体中文。日文、三语界面、
  包装统一和 30–60 秒真实产品演示属于通过技术审查后的交付。
- 最终 RC 的检查涵盖锁定源码、安装产物、各平台兼容、数据与许可证清单、
  日志和演示脱敏及能力声明一致性。正式推送和 Release 在最终授权后执行。
