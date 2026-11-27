# ASR 数据流

系统使用标准 PCM WAV 和固定的本机 Qwen3-ASR。界面取消会释放音频设备，并使迟到的结果失效。

输入实现见 [capture.js](../walkie/static/capture.js)、[worklet.js](../walkie/static/worklet.js)、[HTTP](../walkie/web.py) 和 [voice.py](../walkie/voice.py)。

[Mermaid 源码](02-asr-dataflow.mmd) · [PNG](02-asr-dataflow.png)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"DejaVu Sans, sans-serif","fontSize":"16px","primaryColor":"#fff2df","primaryTextColor":"#211811","primaryBorderColor":"#9a5328","secondaryColor":"#edf3f4","tertiaryColor":"#f8f5f1","lineColor":"#564435","clusterBkg":"#f8f5f1","clusterBorder":"#b6aaa0","edgeLabelBackground":"#fff","actorBkg":"#fff2df","actorBorder":"#9a5328","actorTextColor":"#211811","noteBkgColor":"#eef3f4","noteBorderColor":"#849398","noteTextColor":"#211811"},"fontFamily":"DejaVu Sans, sans-serif","flowchart":{"wrappingWidth":220,"rankSpacing":40,"nodeSpacing":46,"diagramPadding":16}}}%%
flowchart TB
    microphone["OS audio · getUserMedia"]
    worklet["worklet.js · mono samples<br/>AudioContext at 16 kHz"]
    encode["encodeWav · 16-bit PCM"]
    file["File picker · app.js"]
    request["web.py · POST /api/transcribe<br/>token and bounded body"]
    check{"read_wav<br/>Mono 16 kHz PCM<br/>0.25 to 30 seconds?"}
    decode["OfflineASR.transcribe<br/>float32 and peak check"]
    load["OfflineASR._load<br/>Qwen3-ASR · sherpa-onnx CPU"]
    recognize["create_stream and decode_stream<br/>one decode at a time"]
    publish["app.js · transcribe<br/>show original text first"]
    reject["web.py · Return UserError"]
    cancel["app.js · cancel / pagehide<br/>release input and discard stale output"]

    microphone --> worklet
    worklet --> encode
    encode --> request
    file --> request
    request --> check
    check -->|Yes| decode
    check -->|No| reject
    decode -->|Audible| load
    decode -->|Too quiet| reject
    load --> recognize
    recognize -->|Non-empty text| publish
    recognize -->|Empty text| reject
    worklet -.->|Capture canceled| cancel
```
