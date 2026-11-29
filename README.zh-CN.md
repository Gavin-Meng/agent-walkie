<p align="center">
  <img src="assets/brand/icon.svg" width="88" height="88" alt="Agent Walkie 标志">
</p>
<h1 align="center">Agent Walkie</h1>
<p align="center"><strong>把下一步改动说出来。</strong></p>
<p align="center">在你已经使用的编程助手里，用语音写一份可编辑的任务草稿。</p>
<p align="center">
  <a href="docs/setup-preview.zh-CN.md#可复制的安装-prompt"><strong>在 Mac 上试用</strong></a> ·
  <a href="#从口述到草稿">看一个例子</a> ·
  <a href="https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1">下载 v0.4.0-preview.1</a>
</p>
<p align="center"><a href="README.md">English</a> · <b>简体中文</b> · <a href="README.ja.md">日本語</a></p>

## 从口述到草稿

> 帮我解释这个 HTTP 服务为什么启动失败。先不要修改任何文件。

在 Codex 的空白输入框长按 Fn 说完这句，松开后检查转录稿。如果「不要修改任何文件」完整保留，再编辑或发送。

**按住 Fn 说话 → Voxt 转录 → 检查 Codex 草稿 → 自己发送**

## Walkie 做了什么

Walkie 把一次安装、设置和回滚整理成现有编程助手可以执行的套件。日常录音和输入交给 Voxt。

| 谁负责 | 实际做什么 |
| --- | --- |
| **Agent Walkie** | 检查环境，校验并安装官方 Voxt，生成可审阅的配置计划。设置 Fn、Codex 专用听写、语言预设、编程提示词和原生 Skills，并保存备份用于回滚。 |
| [**Voxt**](https://github.com/sgl-project/sglang-omni/tree/voxt-v2.1.4/Voxt) | 录音、语音转文字、可选的文字整理，以及把文字放进当前输入框。 |
| **你的编程助手** | 收到你确认发送的指令后，用自己的账号、模型和权限处理任务。 |

Codex 场景的自动按键设置为空。草稿留在输入框，发送由用户决定。

## 开始试用

| 怎么试 | 什么时候选它 |
| --- | --- |
| [**基础版 · 本地听写**](docs/setup-preview.zh-CN.md#基础版--本地语音识别) | 第一次试用。用 Voxt 的本地语音识别直接写草稿。 |
| [**智能版 · 本地听写加文字整理**](docs/setup-preview.zh-CN.md#智能版--本地语音识别--llm-文字整理) | 已在 Voxt 选定文字模型。编程提示词要求整理时保留否定、路径、标识符和版本号。 |

完整安装面向 **Apple 芯片 Mac、macOS 15+、Voxt 2.1.4、Python 3.10+**。首次使用要在 Voxt 完成权限和模型选择。安装指南提供两条可直接复制到 Codex 的 Prompt 和验收步骤。[三语安装指南](docs/setup-preview.zh-CN.md)

<details>
<summary>复制通用安装 Prompt</summary>

```text
把 https://github.com/Gavin-Meng/agent-walkie 的 v0.4.0-preview.1 标签克隆到新目录。
读取 .trae/skills/walkie-setup/SKILL.md，为我已有的编程助手配置 Voxt 语音输入。
只询问未提供的偏好。先展示计划和回滚办法，获得我的确认后再应用。
```

</details>

## 平台与客户端

自动编程场景目前面向 **Codex 桌面版**。套件提供 Codex、Claude Code、Kimi Code、OpenCode 和 Gemini CLI 的原生 Skills 安装入口。其他客户端可使用 Voxt 的普通听写。Windows 11 用户可按指南使用 Win+H 或 Handy。Windows 版 Walkie 套件仍待开发。[客户端支持](.trae/skills/walkie-setup/references/clients.md) · [平台与版本](docs/setup-preview.zh-CN.md#平台与版本)

## 这版验到了哪一步

| 进度 | 已验证的范围 |
| --- | --- |
| **公开预览版** | GitHub 提供 `v0.4.0-preview.1` 安装包。签名应用的安装和复用已有 macOS 验证。公开安装包通过 72 项解包后回归。 |
| **真人基础试用** | 在一台 Mac 上关闭 Voxt 的「按回车结束录音」后，使用 Codex 完成 Fn 松开、草稿和取消的对照复测。 |
| **待验收或接入** | 朋友的首次安装、智能版真人验证、模型自动部署、按录音切换词典和终端会话识别仍在后续范围。 |

[公开版测试记录](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1) · [真人验收清单](.trae/skills/walkie-setup/references/acceptance.md) · [Voxt 接入进度](docs/voxt-setup-gaps.md)

## 文档与贡献

[安装和回滚](docs/setup-preview.zh-CN.md) · [能力说明](.trae/skills/walkie-setup/references/capabilities.md) · [更新记录](CHANGELOG.md) · [贡献指南](CONTRIBUTING.md) · [Apache-2.0](LICENSE)

品牌素材可用于介绍项目。[浅色字标](assets/brand/wordmark-light.svg) · [深色字标](assets/brand/wordmark-dark.svg) · [品牌说明](assets/brand/NOTICE.md)

感谢 Voxt 提供语音和输入能力。README 的内容组织参考了 [Claude Scholar](https://github.com/Galaxy-Dawn/claude-scholar)。
