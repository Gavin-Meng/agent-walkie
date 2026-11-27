# 延迟关键路径

沿用 Linux 0.2.1 实测。重复分位数来自 Open WAV；F8 次数仅一条。当前规则的 60 条文本样本提供独立的 Optimizer 延迟，不与不同边界的时间相加。

重复分位数见 [浏览器数据](../docs/evidence/experience-browser-latency.json)，F8 和新规则分别见 [原生回执](../docs/evidence/experience-browser-f8.json) 与 [文本复测](../docs/evidence/optimizer-final-review.json)。

[Mermaid 源码](06-latency-critical-path.mmd) · [PNG](06-latency-critical-path.png)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"DejaVu Sans, sans-serif","fontSize":"16px","primaryColor":"#fff2df","primaryTextColor":"#211811","primaryBorderColor":"#9a5328","secondaryColor":"#edf3f4","tertiaryColor":"#f8f5f1","lineColor":"#564435","clusterBkg":"#f8f5f1","clusterBorder":"#b6aaa0","edgeLabelBackground":"#fff","actorBkg":"#fff2df","actorBorder":"#9a5328","actorTextColor":"#211811","noteBkgColor":"#eef3f4","noteBorderColor":"#849398","noteTextColor":"#211811"},"fontFamily":"DejaVu Sans, sans-serif","flowchart":{"wrappingWidth":220,"rankSpacing":40,"nodeSpacing":46,"diagramPadding":16}}}%%
flowchart TB
    boot["CLI main · Process start to listen<br/>cold P50 / P95: 0.99 / 1.13 s"]
    wave["app.js · Open WAV<br/>3 cold + 9 warm"]
    mic["Capture.start · Recording ready<br/>one synthetic microphone trial"]
    inference["web.py · ASR service P95<br/>11.86 s cold, 1.56 s warm<br/>measured on WAV input"]
    original["app.js · Original appears<br/>WAV P95: 11.91 s cold, 1.58 s warm"]
    opt["Optimizer.run · Parallel suggestion<br/>new 60-case local P95: 0.046 ms"]
    preview["Controller.preview<br/>F8 recording ready to preview: 15.73 s"]
    send["app.js · confirm<br/>review time unmeasured"]
    done["CodexBackend · native completion<br/>F8 confirmation to completion: 5.26 s"]

    boot -.->|Service ready| wave
    wave -->|Submit shared WAV| inference
    mic -->|Stop, then encode and upload| inference
    inference --> original
    original --> opt
    original --> preview
    preview --> send
    send --> done
```
