<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/wordmark-dark.svg">
    <img src="assets/brand/wordmark-light.svg" width="450" alt="Agent Walkie">
  </picture>
</p>
<h3 align="center">把下一步改动说出来。</h3>
<p align="center">用语音，继续和你已经在用的 Coding Agent 协作。</p>
<p align="center"><a href="README.md">English</a> · <b>简体中文</b> · <a href="README.ja.md">日本語</a></p>
<p align="center"><a href="https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1">macOS 预览版 · v0.4.0-preview.1</a> · <a href="LICENSE">Apache-2.0</a></p>

[平台与版本](docs/setup-preview.zh-CN.md#平台与版本) · [基础版和智能版安装 Prompt](docs/setup-preview.zh-CN.md#可复制的安装-prompt)

**把这句话交给你的 Coding Agent 开始安装。**

> 将 https://github.com/Gavin-Meng/agent-walkie 的 `v0.4.0-preview.1` 标签克隆到新的本地目录，读取 `.trae/skills/walkie-setup/SKILL.md`，为我已有的 Agent 配置语音编程。只询问尚未提供的偏好，展示变更后，在我的授权范围内执行。

**长按 Fn → 说出需求 → 松开 → 检查草稿 → 自己发送。**

[为什么用 Walkie](#为什么用-walkie) · [可以怎么说](#可以怎么说) · [场景预设](#场景预设) · [客户端支持](#客户端支持) · [文档入口](#文档入口)

## 为什么用 Walkie

写代码时，你也在解释报错、描述改动、补充约束。Walkie 帮你把这些话带到已经在用的开发工具里。

Walkie 基于 [Voxt](https://github.com/sgl-project/sglang-omni/tree/voxt-v2.1.4/Voxt)，
为编程准备语言预设、保守的编程提示词、原生 Skills 和应用规则，并提供配置恢复。
Voxt 负责录音和转录，Coding Agent 负责执行任务。

- **一句话开始安装。** Agent 检查环境、生成计划，只安装你需要的 Skills。
- **保留你要说的意思。** 基础模式默认忠实转录。智能模式可选，用你在 Voxt 中选择的模型整理文字。
- **接着原来的工作做。** 文字先进入可编辑草稿，由你决定发送。Agent 继续使用自己的账号和权限。
- **配置可以恢复。** 安装有备份，更新和回滚会检查归属，保护你后来做的个人修改。

## 可以怎么说

可以用下面几句指令试一轮，听写后先检查草稿。

| 场景 | 说法示例 |
|---|---|
| 理解代码 | “解释一下这个报错是从哪里来的，先不要修改任何文件。” |
| 修改功能 | “修一下这个组件的空状态，保持 API 不变。” |
| 继续迭代 | “接着刚才的修改，只调整一下间距。” |
| 审查改动 | “Review 一下这份 diff，指出正确性问题，先别改代码。” |

可以用中文、英语或中英混合描述任务。发送前检查技术词、路径，以及“不要”这类约束。

## 场景预设

安装时选择适合自己的预设。多语言识别不需要为每种语言分别部署一个模型。

| 预设 | 适合的说法 |
|---|---|
| Chinese Coding | 中文解释，夹杂英文技术词 |
| English Coding | 英文指令和标识符 |
| Mixed Coding | 同一段任务中切换中文和英语 |
| Japanese Coding | 日语解释，夹杂英文技术词 |
| Other Language | 安装时说明你使用的语言 |
| Lightweight | 优先推荐较小的本地语音识别模型 |
| Privacy First | 本地语音识别与基础转录 |

默认使用**基础模式**。**智能模式**可选，需要先选择文字整理模型。
Privacy First 使用本地语音识别和基础转录。Coding Agent 继续使用自己的模型配置。

## 客户端支持

完整安装需要 **Apple 芯片 Mac、macOS 15+、Voxt 2.1.4 和 Python 3.10+**，并复用已有的 Coding Agent。
安装器可以准备官方 Voxt。Windows 11 的手动听写方式见[平台说明](docs/setup-preview.zh-CN.md#平台与版本)。

| 开发工具 | 原生 Skills | 自动编程应用场景 |
|---|---|---|
| Codex | 已支持 | 仅独立 Codex 应用 |
| Claude Code | 已支持 | 尚未支持 |
| Kimi Code | 已支持 | 尚未支持 |
| OpenCode | 已支持 | 尚未支持 |
| Gemini CLI | 已支持 | 尚未支持 |

其他客户端沿用 Voxt 的普通听写方式。CLI 会话的自动识别仍待支持。
[客户端说明](.trae/skills/walkie-setup/references/clients.md)列出了安装位置和仅安装 Skills 的用法。

## 当前版本

公开版本已包含官方 Voxt 安装器、语言预设、五类原生 Skills 适配、Codex 应用配置，以及备份、更新和回滚。
模型通过 Voxt 官方界面选择。

**日常使用前，请在自己的 Mac 上验证 Fn 按住与松开、麦克风录音和草稿插入。**
真人 Fn 验收和全新 Mac 安装仍待完成。公开版已完成的检查见[发布记录](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1)。

自动部署模型、按录音切换词典和识别终端会话仍待支持。[Voxt 接入说明](docs/voxt-setup-gaps.md)

## 文档入口

| 从这里开始 | 可以找到什么 |
|---|---|
| [安装指南](docs/setup-preview.zh-CN.md) | 两条安装 Prompt、Windows 用法、权限、模型与恢复 |
| [真人验收](.trae/skills/walkie-setup/references/acceptance.md) | 检查 Fn、输入焦点、取消与手动发送 |
| [客户端支持](.trae/skills/walkie-setup/references/clients.md) | 五类原生 Skills 与应用场景的支持范围 |
| [功能说明](.trae/skills/walkie-setup/references/capabilities.md) | 公开版配置范围与恢复方式 |
| [更新记录](CHANGELOG.md) | 已发布版本的变更 |
| [参与贡献](CONTRIBUTING.md) | 小范围改动、可复现检查与上游协作 |

感谢 Voxt 提供语音与输入能力。[Claude Scholar](https://github.com/Galaxy-Dawn/claude-scholar)
为按场景介绍产品、组织文档入口提供了参考。Walkie 的品牌图形为原创，详见[品牌说明](assets/brand/NOTICE.md)。
