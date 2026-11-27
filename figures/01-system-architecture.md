# 系统总体架构

原文先进入编辑框。局部建议由人选择，路由读取原稿或用户自己改过的稿件，执行须通过独立的确认。

来源是 [CLI](../walkie/__main__.py)、[浏览器](../walkie/static/app.js)、[HTTP](../walkie/web.py)、[Controller](../walkie/core.py) 和 [CodexBackend](../walkie/codex.py)。

[Mermaid 源码](01-system-architecture.mmd) · [PNG](01-system-architecture.png)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"DejaVu Sans, sans-serif","fontSize":"16px","primaryColor":"#fff2df","primaryTextColor":"#211811","primaryBorderColor":"#9a5328","secondaryColor":"#edf3f4","tertiaryColor":"#f8f5f1","lineColor":"#564435","clusterBkg":"#f8f5f1","clusterBorder":"#b6aaa0","edgeLabelBackground":"#fff","actorBkg":"#fff2df","actorBorder":"#9a5328","actorTextColor":"#211811","noteBkgColor":"#eef3f4","noteBorderColor":"#849398","noteTextColor":"#211811"},"fontFamily":"DejaVu Sans, sans-serif","flowchart":{"wrappingWidth":220,"rankSpacing":40,"nodeSpacing":46,"diagramPadding":16}}}%%
flowchart TB
    operator["User · index.html controls"]
    capture["Capture / Open WAV<br/>capture.js and app.js"]
    original["Editable transcript + original<br/>app.js"]
    audioService["Local ASR · voice.py<br/>POST /api/transcribe"]
    optimizer["Optimizer.run<br/>POST /api/optimize"]
    controller["Route and bind session<br/>Controller.preview"]
    workflow["Eligible scenario guidance<br/>scenarios.py and skills.py"]
    preview["Target and task preview<br/>app.js"]
    confirm["Controller.confirm<br/>POST /api/confirm"]
    codex["Native Codex App Server<br/>CodexBackend"]
    activity["app.js · poll<br/>GET /api/state"]

    operator -->|Record or import| capture
    operator -->|Type or edit| original
    capture -->|PCM WAV| audioService
    audioService -->|Transcript| original
    original -->|Original draft| optimizer
    optimizer -.->|Optional patch for user to apply| original
    original -->|Draft and optional patches| controller
    controller --> workflow
    workflow -->|Bound proposal| preview
    preview -->|User clicks Send| confirm
    confirm -->|Verified thread and task| codex
    codex -->|Native notifications| activity
```
