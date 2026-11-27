# Agent 会话状态机

以 Walkie 的会话绑定和控制保护为主。Codex 原生状态保留在方框标注中；失联后的保护状态属于 Walkie，本身不改变 Codex 会话。

对应 [Controller](../walkie/core.py)、[CodexBackend](../walkie/codex.py) 和 [sessionState](../walkie/static/app.js)。

[Mermaid 源码](05-agent-session-state.mmd) · [PNG](05-agent-session-state.png)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"DejaVu Sans, sans-serif","fontSize":"16px","primaryColor":"#fff2df","primaryTextColor":"#211811","primaryBorderColor":"#9a5328","secondaryColor":"#edf3f4","tertiaryColor":"#f8f5f1","lineColor":"#564435","clusterBkg":"#f8f5f1","clusterBorder":"#b6aaa0","edgeLabelBackground":"#fff","actorBkg":"#fff2df","actorBorder":"#9a5328","actorTextColor":"#211811","noteBkgColor":"#eef3f4","noteBorderColor":"#849398","noteTextColor":"#211811"},"fontFamily":"DejaVu Sans, sans-serif","flowchart":{"wrappingWidth":220,"rankSpacing":40,"nodeSpacing":46,"diagramPadding":16}}}%%
stateDiagram-v2
    direction TB
    state "Controller.sessions" as Snapshot
    state "preview (send / resume)" as SendPreview
    state "preview (interrupt)" as StopPreview
    state "dispatch validates thread" as CheckThread
    state "active_turn recheck" as CheckTurn
    state "RPC turn/start" as Sent
    state "RPC turn/interrupt" as Interrupted
    state "Controller._uncertain" as Uncertain
    [*] --> Snapshot: thread/list
    Snapshot --> SendPreview: idle or notLoaded
    Snapshot --> StopPreview: active with known turn
    SendPreview --> Snapshot: expire, cancel or refresh
    StopPreview --> Snapshot: expire, cancel or refresh
    SendPreview --> CheckThread: user confirms
    StopPreview --> CheckTurn: user confirms
    CheckThread --> Sent: read and resume checks pass
    CheckTurn --> Interrupted: same turn remains active
    CheckThread --> Snapshot: stale or busy, reject
    CheckTurn --> Snapshot: turn changed, reject
    Sent --> Snapshot: next thread refresh
    Interrupted --> Snapshot: next thread refresh
    Sent --> Uncertain: turn/start acknowledgement lost
    Interrupted --> Uncertain: turn/interrupt acknowledgement lost
    Uncertain --> [*]: check Codex, then restart Walkie
    note right of Snapshot
        Thread status and flags come from Codex.
        Active can wait for approval or user input.
    end note
```
