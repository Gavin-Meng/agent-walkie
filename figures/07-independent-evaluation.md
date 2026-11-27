# 独立评测流程

冻结文本参考后比较两版规则。历史 ASR 对照与四条件任务重放沿用原始记录，分别使用参考转录和独立代码验收。

调度与评分见 [optimizer_eval.py](../benchmark/optimizer_eval.py)、[asr_compare.py](../benchmark/asr_compare.py) 和 [live_product_compare.py](../tests/live_product_compare.py)。

[Mermaid 源码](07-independent-evaluation.mmd) · [PNG](07-independent-evaluation.png)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"DejaVu Sans, sans-serif","fontSize":"16px","primaryColor":"#fff2df","primaryTextColor":"#211811","primaryBorderColor":"#9a5328","secondaryColor":"#edf3f4","tertiaryColor":"#f8f5f1","lineColor":"#564435","clusterBkg":"#f8f5f1","clusterBorder":"#b6aaa0","edgeLabelBackground":"#fff","actorBkg":"#fff2df","actorBorder":"#9a5328","actorTextColor":"#211811","noteBkgColor":"#eef3f4","noteBorderColor":"#849398","noteTextColor":"#211811"},"fontFamily":"DejaVu Sans, sans-serif","flowchart":{"wrappingWidth":220,"rankSpacing":40,"nodeSpacing":46,"diagramPadding":16}}}%%
flowchart TB
    labels["optimizer_final_holdout.jsonl<br/>Freeze 60 test cases and SHA-256"]
    controls["Optimizer.run<br/>Previous and current rules"]
    textScore["optimizer_eval.scores<br/>Reference and protected spans"]
    textReport["optimizer-final-review.json<br/>Per-case text results"]
    audio["asr_compare.make_cases<br/>Paired audio and four conditions"]
    audioScore["asr_compare.run<br/>CER, WER and terms"]
    audioReport["experience-asr.json<br/>Timing, RSS and transcripts"]
    tasks["development_tasks.json<br/>Four tasks and four input treatments"]
    taskScore["live_product_compare.trial<br/>Native turn, unittest and file diff"]
    taskReport["experience-development.json<br/>Turn receipts and verdicts"]
    archive["docs/evidence and benchmark/README.md"]

    labels --> controls
    controls --> textScore --> textReport --> archive
    audio --> audioScore --> audioReport --> archive
    tasks --> taskScore --> taskReport --> archive
```
