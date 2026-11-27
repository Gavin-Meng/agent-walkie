# Optimizer 决策流程

当前 Minimal 的候选只在句首，Structured 根据显式段落换行。历史可选模型代码仍保留，当前候选不会触发模型调用。

决策和跨度校验见 [optimizer.py](../walkie/optimizer.py)，建议采用和提交复验见 [app.js](../walkie/static/app.js) 与 [core.py](../walkie/core.py)。

[Mermaid 源码](03-optimizer-decisions.mmd) · [PNG](03-optimizer-decisions.png)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"DejaVu Sans, sans-serif","fontSize":"16px","primaryColor":"#fff2df","primaryTextColor":"#211811","primaryBorderColor":"#9a5328","secondaryColor":"#edf3f4","tertiaryColor":"#f8f5f1","lineColor":"#564435","clusterBkg":"#f8f5f1","clusterBorder":"#b6aaa0","edgeLabelBackground":"#fff","actorBkg":"#fff2df","actorBorder":"#9a5328","actorTextColor":"#211811","noteBkgColor":"#eef3f4","noteBorderColor":"#849398","noteTextColor":"#211811"},"fontFamily":"DejaVu Sans, sans-serif","flowchart":{"wrappingWidth":220,"rankSpacing":40,"nodeSpacing":46,"diagramPadding":16}}}%%
flowchart TB
    original["Revision.original<br/>immutable transcript"]
    risk{"clarification_reason<br/>Marker or ambiguous control?"}
    raw{"_allowed<br/>Raw or unpaired backtick?"}
    candidates["_allowed<br/>Opening filler or explicit layout"]
    verified{"_allowed<br/>Any safe candidate spans?"}
    suggestion["apply_patches · OPTIMIZE<br/>return original and patches"]
    passthrough["Revision · PASSTHROUGH"]
    clarify["Revision · CLARIFY<br/>keep original and ask for review"]
    userChoice{"app.js · apply-edit<br/>Current draft still matches?"}
    recheck["Controller.preview recomputes allowed<br/>patches and checks task boundaries"]
    current["app.js · keep latest draft"]

    original --> risk
    risk -->|Yes| clarify
    risk -->|No| raw
    raw -->|Yes| passthrough
    raw -->|No| candidates
    candidates --> verified
    verified -->|None| passthrough
    verified -->|Yes| suggestion
    suggestion --> userChoice
    userChoice -->|Yes| recheck
    userChoice -->|No or late result| current
```
