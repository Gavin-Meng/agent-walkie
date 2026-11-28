# Agent Walkie 进度

当前目标是验证轻量语音开发工作流，把任务交给正确的既有 Codex 会话，并显示真实结果。

MacBook Pro 是主要产品研发和验收环境。历史 Linux 结果继续作为基线。需用
Linux 算力时，通过 SSH 检出相同 SHA 并单独运行实验。
[Apple Silicon 部署与平台边界](macos-apple-silicon.md) · [远程计算](remote-experiments.md)

## 最终验收与本地技术审查

- [x] 复用 Linux 0.2.1 实测，锁定遗留的三个编辑问题与本轮独立试验输入。
- [x] 收紧编辑规则，复测已知问题及新样本。
- [x] 核对源码、技术限制、许可证与证据索引，生成八张图。
- [x] 在本地固定可审查的 Git 版本，交付技术档案与复跑说明。
- [ ] Mac 本机自动化与 Gavin 的低声语音、Warp 和开发体验验收。
- [ ] 技术审查通过后，完善包装并生成最终 Release Candidate。
- [ ] 在技术选型、实机验收和产品包装完成后，由用户批准正式 GitHub Release。

[技术档案](technical-dossier.md) · [八张图](../figures/README.md) ·
[Mac 本机验收单](mac-final-acceptance.md)

## 0.2 真实体验验收

- [x] 核对运行设备、Mac 接入与 Claude 实际登录。确认默认优化器与快捷键边界。
- [x] 冻结扩大后的独立优化器样本，并用现有默认路径评分。
- [x] 在固定音频上比较离线 ASR、低音量、背景噪声和现有 VAD / 降噪。
- [x] 测量进程冷启动、暖机阶段、浏览器输入至原文和原生执行时间。
- [x] 在隔离项目完成四种输入的 16 次原生重放，逐轮检查工作树与测试结果。
- [ ] 在可访问的 Mac 上验收麦克风、权限、快捷键、真实会话及录屏。
- [ ] 在有效 Claude Code 登录下验收原生续作。
- [x] 更新复跑文档、原始结果和 0.2.1 安装包。

首次扩测复现了连续口头填充词的补丁冲突。已用中英文回归复现并修复，
同一份 96 条参考样本保留原哈希。ASR 试跑后将 VAD 改为按上游窗口逐帧输入。
Chromium 重复模拟采集有空白，与 WAV 重复测时分开。当前接入为 Linux 服务器。
Claude Code CLI 的登录状态检查返回 true，原生请求仍返回 `Not logged in`。
真人操作数、纠正次数及完整任务耗时尚需 Mac 本机对照。
[产品验收与已核对证据](product-acceptance.md)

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
