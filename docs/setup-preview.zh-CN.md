# Agent Walkie 使用说明

[English](setup-preview.md) · [简体中文](setup-preview.zh-CN.md) · [日本語](setup-preview.ja.md)

[**Mac 安装**](#mac-安装) · [**Windows 11 语音输入**](#windows-11)

## Mac 安装

Apple 芯片 Mac · macOS 15+ · Python 3.10+ · Codex 桌面版

### 可复制的安装 Prompt

**首次试用选基础版。** 展开一条 Prompt，整段复制到 Codex 桌面版。两条都使用 `v0.4.0-preview.1`。

#### 基础版 · 本地语音识别

<details>
<summary>展开并复制基础版 Prompt</summary>

```text
请为我已有的 Codex 桌面版配置 Agent Walkie。
在新的本地目录克隆 https://github.com/Gavin-Meng/agent-walkie 的 v0.4.0-preview.1 标签，读取 .trae/skills/walkie-setup/SKILL.md。
先检查 Apple 芯片 Mac、macOS 15+、Python 3.10+ 和 Codex 桌面版。
先请我选择一个现有项目作为试用目录。
用 --skill-scope project --agent codex --language mixed --processing local --mode basic。
先展示安装、配置和回滚方案，每次应用前等我确认。
已有 Voxt 时先核对版本和兼容性。

请让我本人完成首次操作。
没有 Voxt 时，按 Skill 给我看官方 Voxt 2.1.4 的安装计划，获准后再安装。
请我打开 Voxt，在系统设置授予麦克风和辅助功能权限，并完成转录的初始设置。
请我在 Voxt 的语音识别模型页为「转录」选择受支持的本地模型，优先复用已安装的 Qwen3-ASR，需要时由我下载。
基础模式直接转录，沿用我已有的 Codex 账号和模型。

写入 Voxt 配置前，请我用菜单正常退出 Voxt，再生成新计划让我确认。
应用后请我重新打开 Voxt，运行 doctor 核对 Fn 长按、Codex 场景和空的 AutoKey。

请带我做真人验收。
在 Codex 空白输入框长按 Fn，看到录音开始后说 “Explain what an HTTP server does. Do not modify any file.” 松开后等草稿，先别按 Enter。
检查是否停录、文字是否进了当前输入框、Do not 是否保留、有没有自动发送。
再录一次，录音时按 Esc 后松开 Fn，检查有没有文字插入。
若松开后仍录音，请让我在 Voxt「设置 → 快捷键」临时关闭「按回车结束录音」再对照测试，结束后恢复原设置。
请逐项记下实际结果。
```

</details>

#### 智能版 · 本地语音识别 + LLM 文字整理

已有 Voxt 文字模型且希望整理口语时，选智能版。

<details>
<summary>展开并复制智能版 Prompt</summary>

```text
请为我已有的 Codex 桌面版配置 Agent Walkie。
在新的本地目录克隆 https://github.com/Gavin-Meng/agent-walkie 的 v0.4.0-preview.1 标签，读取 .trae/skills/walkie-setup/SKILL.md。
先检查 Apple 芯片 Mac、macOS 15+、Python 3.10+ 和 Codex 桌面版。
先请我选择一个现有项目作为试用目录。
用 --skill-scope project --agent codex --language mixed --processing local --mode smart。
先展示安装、配置和回滚方案，每次应用前等我确认。
已有 Voxt 时先核对版本和兼容性。

请让我本人完成首次操作。
没有 Voxt 时，按 Skill 给我看官方 Voxt 2.1.4 的安装计划，获准后再安装。
请我打开 Voxt，在系统设置授予麦克风和辅助功能权限，并完成转录的初始设置。
请我在 Voxt 的语音识别模型页为「转录」选择或下载受支持的本地 Qwen3-ASR。
再请我在 Voxt 的语言模型设置里配置或复用我选择的服务，并为「转录」明确选定文字整理模型。
已有本地 Ollama 或 LM Studio 服务时可以选本地模型。
选择远程服务时，先请我确认允许它处理转录文字。
凭据由我在 Voxt 界面填写。
文字模型未就绪时请暂停智能版配置。
使用套件内的 Coding Prompt，沿用我已有的 Codex 账号和模型。

写入 Voxt 配置前，请我用菜单正常退出 Voxt，再生成新计划让我确认。
应用后请我重新打开 Voxt，运行 doctor 核对 Fn 长按、Codex 场景和空的 AutoKey。

请带我做真人验收。
在 Codex 空白输入框长按 Fn，看到录音开始后说 “Explain what an HTTP server does. Do not modify any file.” 松开后等草稿，先别按 Enter。
检查是否停录、文字是否进了当前输入框、Do not 是否保留、整理后的文字有没有新增任务，以及有没有自动发送。
再录一次，录音时按 Esc 后松开 Fn，检查有没有文字插入。
若松开后仍录音，请让我在 Voxt「设置 → 快捷键」临时关闭「按回车结束录音」再对照测试，结束后恢复原设置。
请逐项记下实际结果。
```

</details>

## Windows 11

1. 把光标放进 Codex 或编辑器的输入框。
2. 按 <kbd>Win</kbd> + <kbd>H</kbd>，等面板显示正在聆听后说话。
3. 点击面板的麦克风停止听写，检查草稿后自己发送。

系统语音输入需要联网和麦克风权限。[微软语音输入说明](https://support.microsoft.com/zh-cn/accessibility/windows/use-voice-typing-to-talk-instead-of-type-on-your-pc)

想在本地识别，可以安装 Handy 的 Windows 版，在 Handy 里选好本地模型和转录快捷键，再到输入框试用。[Handy 官方项目](https://github.com/cjpais/Handy)

这两条路径都是手动听写。Walkie 的 Windows 安装和自动场景配置仍待开发和验收。

## 平台与版本

Mac 预览版使用 Voxt 2.1.4 处理录音、转录和输入。Codex 桌面版支持自动场景配置。
Mac 上的其他受支持客户端可安装原生 Skills，并使用 Voxt 的普通听写。[支持的客户端](../.trae/skills/walkie-setup/references/clients.md)

Apple 芯片 Mac 是自动安装的目标环境。Linux CI 检查安装脚本的配置和打包。

## 手动安装 Voxt

没有 Voxt 时，安装器会把官方 `2.1.4` 安装到 `~/Applications/Voxt.app`。
它校验安装包大小、SHA-256、应用身份和版本、开发者签名及 Gatekeeper。
首次启动保留 macOS 的正常安全检查，已有应用不会被覆盖。手动操作如下：

```bash
python3 .trae/skills/walkie-setup/scripts/voxt_install.py plan \
  --output /absolute/path/voxt-install-plan.json
python3 .trae/skills/walkie-setup/scripts/voxt_install.py apply \
  --plan /absolute/path/voxt-install-plan.json --approve REVIEWED_PLAN_ID
python3 .trae/skills/walkie-setup/scripts/voxt_install.py models
```

正常打开 Voxt，完成首次设置与权限授权，再通过官方 Models 页面选择或下载模型。
最后一条命令只请求打开页面，不能证明模型已下载或识别可用。
优先复用已有语音模型；语言预设主要影响推荐、词典和 Prompt。
智能模式可选，需要已选定的文本模型；Privacy First 需要已选定的本地语音模型。
Coding Agent 继续使用你自己的账号和模型入口。

## 配置、更新与回滚

```bash
python3 .trae/skills/walkie-setup/scripts/setup.py inspect
python3 .trae/skills/walkie-setup/scripts/setup.py plan \
  --project /absolute/project --language mixed --processing auto --mode basic \
  --agent codex --agent claude --agent kimi --agent opencode --agent gemini \
  --output /absolute/path/setup-plan.json
```

只选择你使用的客户端。五类原生 Skills 支持项目或用户作用域，共用目录只写一次。
没有独立 Codex 应用，或只需要 Skills 时，加 `--skills-only`。
此模式无需 Voxt，也不修改 Voxt 配置。目录与调用方式见 [客户端说明](../.trae/skills/walkie-setup/references/clients.md)。

检查计划中的阻塞和待办。写入 Voxt 配置前，正常退出 Voxt 并重新生成计划，
使用新的计划编号执行：

```bash
python3 .trae/skills/walkie-setup/scripts/setup.py apply \
  --plan /absolute/path/setup-plan.json --approve REVIEWED_PLAN_ID
python3 .trae/skills/walkie-setup/scripts/setup.py doctor --project /absolute/project
python3 .trae/skills/walkie-setup/scripts/setup.py rollback \
  --project /absolute/project --transaction TRANSACTION_ID
```

备份与部署记录保存在 `~/Library/Application Support/AgentWalkieSetup/`，
不会放进项目或分发包。更新时重新执行新版套件；已被用户修改的字段或 Skills 会阻止覆盖。
回滚保留无关设置，遇到本套件管理内容的后续修改时会拒绝覆盖。
执行期间先关闭这些 Skills 的编辑窗口。同一用户的多个项目共用 Voxt 部署记录，
先用最近一次事务记录的项目路径回滚，再处理更早事务。
`0.3.0-preview.1` 的旧记录需用原套件恢复后再升级。
回滚只恢复配置与 Skills，不卸载 Voxt 或模型。
旧套件如果把语音技能的 `SKILL.md` 装在 Setup 的素材目录中，先回滚该事务再升级。
新版使用 `assets/voice-task.md` 保存素材，避免被重复识别为技能；旧路径仍可按事务恢复。

## 已实现与待验证

| 范围 | 已实现 | 待验证或待上游支持 |
|---|---|---|
| 官方 Voxt 安装 | 固定版本校验、首次安装、已有应用复用 | 全新 Mac 首次启动、权限与真实语音 |
| 原生 Skills | Codex、Claude Code、Kimi Code、OpenCode、Gemini CLI | 各客户端实际发现 Skills |
| 编程场景 | 独立 Codex 应用、基础或智能 Prompt、不自动提交 | Fn 按住与松开、真实焦点、非编程场景 |
| 预设 | 中文、英文、混合、日文、其他语言，可组合轻量与隐私预设 | 用户真实语音的识别效果 |
| 模型 | 复用选择、硬件推荐、打开官方 Models 页面 | 完全自动部署接口与运行验收 |
| 词典 | 官方格式的编程词典 CSV | 按场景激活；暂不全局导入 |

配置适配固定为 Voxt `2.1.4`、settings `6`、app rules `1`。
自动语音场景仅绑定独立 Codex 应用。五类 Skills 适配不代表五类语音场景适配；
通用终端、Cursor、VS Code、Warp 和 DeepSeek 暂无自动编程场景绑定。
已有非编程规则、词典和账号配置保留原状。

按 [真人验收清单](../.trae/skills/walkie-setup/references/acceptance.md) 使用真实语音检查。
自动化测试不能代替真人验收。完整边界见 [能力说明](../.trae/skills/walkie-setup/references/capabilities.md)，
上游候选能力见 [缺口记录](voxt-setup-gaps.md)。

## 检查分发包

[手动下载 v0.4.0-preview.1 和校验文件](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1)

```bash
python3 -m unittest discover -s tests/setup -v
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip --verify-only
```

套件包含三语说明、原创 Logo、安装脚本、资源、测试、文件校验清单和 Apache-2.0 许可。
不包含私有配置、录音、模型、Voxt 安装包或旧版浏览器运行路径。
CI 检查临时目录中的配置逻辑；真实签名包安装另在 macOS 验证。
基础版在一台 Mac 上关闭 Voxt 的「按回车结束录音」后完成了 Fn、草稿和 Esc 的真人复测。
新 Mac 首装和智能版真人验收待完成。
