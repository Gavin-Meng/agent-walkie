# Agent Walkie 架构图

每张图附 Mermaid 源码、可预览的 Markdown、渲染图和具体代码位置。

1. [系统总体架构](01-system-architecture.md)
2. [ASR 数据流](02-asr-dataflow.md)
3. [Optimizer 决策流程](03-optimizer-decisions.md)
4. [端到端交互时序](04-interaction-sequence.md)
5. [Agent 会话状态机](05-agent-session-state.md)
6. [延迟关键路径](06-latency-critical-path.md)
7. [独立评测流程](07-independent-evaluation.md)
8. [Linux 与 Mac 部署运行架构](08-deployment.md)

PNG 使用 Mermaid CLI 12.2.0 和 Chromium 生成。已有兼容浏览器时可在原目录重绘。

~~~bash
mmdc -i figures/08-deployment.mmd -o figures/08-deployment.png --size 1550 -s 1.25
~~~

[技术档案](../docs/technical-dossier.md)
