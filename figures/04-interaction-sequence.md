# 端到端交互时序

从语音进入编辑框，到用户确认后开启原生回合。查询、选择和澄清的预览可当场返回；图中完整执行分支代表发送或续作。

查看 [app.js](../walkie/static/app.js)、[HTTP handlers](../walkie/web.py)、[Controller](../walkie/core.py) 与 [CodexBackend](../walkie/codex.py)。

[Mermaid 源码](04-interaction-sequence.mmd) · [PNG](04-interaction-sequence.png)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"DejaVu Sans, sans-serif","fontSize":"16px","primaryColor":"#fff2df","primaryTextColor":"#211811","primaryBorderColor":"#9a5328","secondaryColor":"#edf3f4","tertiaryColor":"#f8f5f1","lineColor":"#564435","clusterBkg":"#f8f5f1","clusterBorder":"#b6aaa0","edgeLabelBackground":"#fff","actorBkg":"#fff2df","actorBorder":"#9a5328","actorTextColor":"#211811","noteBkgColor":"#eef3f4","noteBorderColor":"#849398","noteTextColor":"#211811"},"fontFamily":"DejaVu Sans, sans-serif","flowchart":{"wrappingWidth":220,"rankSpacing":40,"nodeSpacing":46,"diagramPadding":16}}}%%
sequenceDiagram
    actor User as User controls
    participant Browser as app.js / Capture
    participant Local as web.py / Controller
    participant Native as CodexBackend / App Server

    Browser->>Local: GET /api/sessions
    Local->>Native: thread/list
    Native-->>Local: project threads and statuses
    Local-->>Browser: session list and view token
    Note over Browser,Native: Polling runs independently. Events can precede acknowledgement.
    User->>Browser: F8 in tab or Open WAV
    Browser->>Local: POST /api/transcribe with PCM
    Local-->>Browser: Original text and ASR time
    Browser-->>User: Show editable original
    par Suggestion, unless Raw
        Browser->>Local: POST /api/optimize
        Local-->>Browser: Optional local edits
    and Original draft preview
        Browser->>Local: POST /api/preview
        Local-->>Browser: Preview or read-only result
    end
    opt User applies suggestion
        Browser->>Local: Preview again with original and patches
        Local-->>Browser: Revalidated proposal
    end
    opt User confirms a sendable proposal
        User->>Browser: Confirm target and task
        Browser->>Local: POST /api/confirm
        Local->>Native: thread/read then thread/resume
        Local->>Native: turn/start with confirmed text
        Native-->>Local: Turn ID and acknowledgement
        Local-->>Browser: Acknowledgement
        loop Asynchronous activity
            Native-->>Local: Native notifications as they occur
            Browser->>Local: GET /api/state after cursor
            Local-->>Browser: Retained events for visible threads
        end
    end
```
