# Agent Walkie 使用说明

[English](setup-preview.md) · [简体中文](setup-preview.zh-CN.md) · [日本語](setup-preview.ja.md)

`0.4.0-preview.1` 是由你已有的 Coding Agent 执行的 macOS 安装套件。
录音、识别、模型管理、文本增强、快捷键和文字输入都由 Voxt 处理。
安装脚本只用 Python 3.10 及以上版本的标准库，日常使用不需要 Walkie 服务或独立 App。

## 把安装交给 Agent

复制 [首页安装 Prompt](../README.zh-CN.md)，交给自己的 Coding Agent。
它会检测环境，只询问尚未提供的偏好，展示具体改动后在授权范围内执行。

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

```bash
python3 -m unittest discover -s tests/setup -v
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip --verify-only
```

套件包含三语说明、原创 Logo、安装脚本、资源、测试、文件校验清单和 Apache-2.0 许可。
不包含私有配置、录音、模型、Voxt 安装包或旧版浏览器运行路径。
CI 检查临时目录中的配置逻辑；真实签名包安装另在 macOS 验证。
全新 Mac 安装与真人 Fn 语音验收尚未完成。
