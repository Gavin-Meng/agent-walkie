# Linux 与 Mac 部署运行架构

终端启动 Python 进程，浏览器仅连接本机回环。实线标出 Linux 已验证的启动路径。
Mac 可按相同接口启动，Warp 本机安装和音频权限仍待实机验收。

见 [CLI](../walkie/__main__.py)、[HTTP bind](../walkie/web.py)、[UnixSocket / Stdio](../walkie/codex.py) 与 [模型下载器](../scripts/fetch_asr.py)。

[Mermaid 源码](08-deployment.mmd) · [PNG](08-deployment.png)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"DejaVu Sans, sans-serif","fontSize":"16px","primaryColor":"#fff2df","primaryTextColor":"#211811","primaryBorderColor":"#9a5328","secondaryColor":"#edf3f4","tertiaryColor":"#f8f5f1","lineColor":"#564435","clusterBkg":"#f8f5f1","clusterBorder":"#b6aaa0","edgeLabelBackground":"#fff","actorBkg":"#fff2df","actorBorder":"#9a5328","actorTextColor":"#211811","noteBkgColor":"#eef3f4","noteBorderColor":"#849398","noteTextColor":"#211811"},"fontFamily":"DejaVu Sans, sans-serif","flowchart":{"wrappingWidth":220,"rankSpacing":40,"nodeSpacing":46,"diagramPadding":16}}}%%
flowchart TB
    linux["Linux x86_64 · verified<br/>CLI main in local shell"]
    mac["macOS arm64 · awaiting device test<br/>CLI main in Warp"]
    fetch["fetch_asr.py<br/>verify archive SHA-256"]
    upstream["k2-fsa archive · fetch_asr.MODEL"]
    browser["Browser · app.js and Capture"]
    serve["Python venv · make_server"]
    cache["voice.DEFAULT_MODEL · local cache"]
    stdio["CodexBackend · Stdio"]
    unix["CodexBackend · UnixSocket"]
    history["Native sessions · thread/list"]
    provider["Codex native provider · turn/start"]

    upstream -->|HTTPS download| fetch
    fetch --> cache
    linux -->|Start process| serve
    mac -.->|Same local install path| serve
    browser <-->|HTTP on 127.0.0.1 + token| serve
    cache -->|Read weights on CPU| serve
    serve <-->|JSONL, stdio mode| stdio
    serve <-->|Unix WebSocket, socket mode| unix
    stdio --> history
    unix --> history
    stdio -->|Native agent requests| provider
    unix -->|Native agent requests| provider
```
