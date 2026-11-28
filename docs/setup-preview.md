# Agent Walkie 公开预览版

这版把安装流程做成了用户现有 Coding Agent 能读取的 Setup Skill。
普通语音仍由 Voxt 处理，Walkie 不启动额外服务。

## 已有交付

- 安装 Prompt、Setup Skill，以及中文、英文、混合、日文、其他语言配置。
- Lightweight 与 Privacy First 组合预设；基础模式默认关闭编程场景的文本增强。
- 环境检测、实际配置预览、计划编号校验、重复安装、用户改动冲突检查。
- Voxt 配置事务、数据库及 WAL／SHM 私有备份、失败恢复和按事务回滚。
- Codex 应用场景规则，保留已有快捷键，不配置自动提交。
- Codex 原生 Setup 与语音任务 Skills，支持项目或用户作用域部署。
- 编程词典 CSV 和保守 Prompt；词典暂不全局导入。

## 本地使用

将套件解压后，把 [安装 Prompt](../INSTALL_PROMPT.txt) 交给自己的 Coding Agent。
Setup 直接使用 Python 3 标准库，不需要安装旧版录音项目的依赖。

```bash
python3 .trae/skills/walkie-setup/scripts/setup.py inspect
python3 .trae/skills/walkie-setup/scripts/setup.py plan \
  --project /absolute/path/to/project --language mixed \
  --processing auto --mode basic --output /absolute/path/to/plan.json
```

检查计划中的变更和待办。获准修改配置后，正常退出 Voxt，重新生成计划，
再将计划中的 `id` 用于执行。

```bash
python3 .trae/skills/walkie-setup/scripts/setup.py apply \
  --plan /absolute/path/to/plan.json --approve REVIEWED_PLAN_ID
python3 .trae/skills/walkie-setup/scripts/setup.py doctor \
  --project /absolute/path/to/project
python3 .trae/skills/walkie-setup/scripts/setup.py rollback \
  --project /absolute/path/to/project --transaction TRANSACTION_ID
```

脚本不会自动关闭 Voxt、授予麦克风权限或操作账号。备份保存在用户目录的
`Library/Application Support/AgentWalkieSetup`，不放入项目或分发包。
出现后续用户修改时，回滚会拒绝覆盖，保留变更供检查。

同一用户的所有项目共用 Voxt 场景、部署记录和操作锁。原生 Skills 仍按选择
安装到项目或用户目录。多个项目有连续部署时，先回滚最近一次事务，使用该事务
记录的项目路径，再回滚更早的事务。

本版为 `0.3.0-preview.2`。如果已经用 preview.1 写入过配置，先用原套件回滚
或恢复，再升级；新版本不自动迁移旧记录。恢复前会再次检查文件内容和文件身份，
仅恢复本事务写入过的文件。文件系统没有与其他编辑器共享的原子比较写入接口，
执行安装或回滚期间请先关闭这些 Skills 的编辑窗口。

## 当前边界

首版配置适配固定为 macOS、Voxt `2.1.4`、settings `6`、appctx rules `1`。
这说明字段和类型已核对，安装包的行为仍要真人检查。
当前配置脚本要求已有 Voxt 安装；全新 Mac 从零安装 Voxt 和模型的流程尚未验收。

Codex 使用真实 bundle ID `com.openai.codex`。有的安装包文件名和显示名仍是
ChatGPT，检测以 bundle ID 为准。匹配应用也不能证明具体控件正拥有输入焦点，
因此正确输入位置必须验收。通用终端、VS Code、Cursor 和其他 CLI 只检测，
暂不自动绑定。

模型分为语音识别、可选文本增强和 Coding Agent 三类。语音识别先复用已有选择，
否则按内存和偏好推荐 Voxt 目录中的多语言模型。模型下载、共享资源管理和
运行时校验仍由 Voxt 完成；本版没有经过验证的自动部署入口。Privacy First
要求先在 Voxt 中选定并验证本地语音模型；智能模式要求已有明确文本模型。
Coding Agent 继续使用用户自己的账号。

Voxt 当前活动词典是全局状态，尚未证明可以按编程录音隔离。因此本版交付词典
资源，暂不激活。普通场景的词典、Prompt 和模型配置保持原状。

## 后续验收

按 [真人验收清单](../.trae/skills/walkie-setup/references/acceptance.md) 检查 Fn、
首个音节、取消、输入位置、用户提交和非编程场景。自动化配置测试不能代替这些结果。
本版不承诺所有客户端已适配，也不把源码阈值当作实测延迟。

需要贡献给 Voxt 的候选能力记录在 [上游缺口](voxt-setup-gaps.md)。
先完成这个闭环，再决定是否扩大适配范围。

## 验证与分发

47 项临时用户目录回归覆盖配置保留、跨项目部署、路径别名、SQLite 只读连接、冲突拒绝、私有备份、
安装和回滚中断恢复，以及并发用户修改保护。测试不写真实 Voxt 配置。

```bash
python3 -m unittest discover -s tests/setup -v
python3 scripts/package_setup.py /absolute/path/to/Agent-Walkie-Setup.zip
python3 scripts/package_setup.py /absolute/path/to/Agent-Walkie-Setup.zip --verify-only
```

分发包只包含列明的 Setup、文档、资源、测试和 Apache-2.0 许可，并带文件校验清单。
仓库里的旧版录音和浏览器路径仅保留历史代码，未纳入套件，也不作为安装依赖。
CI 在 Linux 和 macOS 上检查临时目录配置逻辑；真人录音验收单独记录。

## 文本核对

保留用户确定的产品定位和交互边界。已实现、源码已核对、待真人验证分别说明；
模型 ID、命令、版本号和目录均来自代码或已核对资料。中文交付前执行扫描，
不把未实现的目标写成已有功能。
