# Agent Walkie 进度

当前目标是验证轻量语音开发工作流，把任务交给正确的既有 Codex 会话，并显示真实结果。

## 0.2 Linux 开发阶段

- [x] 核对 Agent Skills、上游工作流和 Codex / Claude / Kimi / OpenCode 的接口。
- [x] 实现 Raw、Minimal、显式 Structured、确定性补丁和选择性优化的超时回退。
- [x] 冻结开发、校准与独立集合，对比 Voxt 原生与自定义增强及通用重写。
- [x] 交付 Ask、Iterate、Debug、Verify 的可移植 Skills 与原生 Control。
- [x] 在已存在的 Codex 会话上实测语音 Ask、F8 / Esc 续作、状态反馈与中断。
- [x] 验证浏览器迟到建议回归、单元测试和独立 wheel 安装。
- [ ] 在 MacBook 上复测物理麦克风、Voxt App 和同任务的 Voxt + Skills 基线。
- [ ] 在有效登录下验收 Claude Code 的原生 SDK 续作，再推进第二个适配器。

[复用证据](../REUSE.md) · [逐样本数据与测试命令](optimizer-validation.md) ·
[客户端边界](scenarios.md)

Linux 节点初查七张 GPU 均有显存占用。ASR 和模型基线各用四个 CPU 线程。
选择性模型四次超时，默认保持确定性路径。Claude Code 查询登录态后，真实执行
仍返回登录错误。当前阶段的运行记录与原始进程日志位于 `.local/scenarios/`。

## 0.1 Linux 控制阶段

- [x] 检查本机、音频、GPU 可见性及可查到的算力约束
- [x] 核查八个候选仓库、版本、许可、问题和原生协议
- [x] 运行关键上游实现，确认已有会话的续作语义
- [x] 实现本地语音、会话和确认闭环
- [x] 运行真实协议、12 条公开合成音频与离线 Benchmark
- [x] 完成打包和开源材料验收

已验证的实现：浏览器录音输入，CPU 转录，指定目录的真实会话，
确认后精确续作，原生事件可视化。

实施中处理的兼容性问题：

- 原生线程发现需包含 Codex 的 vscode 来源，才能找回探索用 App Server 会话。
- Unix socket 走 WebSocket HTTP Upgrade。stdio 的 JSONL 只用于自己的服务进程。
- 浏览器 localhost 页面仅承载界面，访问凭据通过启动地址交给当前标签页。
- T3 CLI 0.1.13 的一个帮助标志实际被拒绝，省去该标志后试跑成功。
- 0.5B LLM 基线频繁归入列表意图。保留初次结果，并用 1.5B 做相同配置的复测。
- 初次 Kokoro 生成时部分技术词不在词表。添加读音后重录固定评测样例。

[当时的验收记录](validation.md)
