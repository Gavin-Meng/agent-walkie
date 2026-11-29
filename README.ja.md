<p align="center">
  <img src="assets/brand/icon.svg" width="88" height="88" alt="Agent Walkie のマーク">
</p>
<h1 align="center">Agent Walkie</h1>
<p align="center"><strong>次の変更を、声で伝える。</strong></p>
<p align="center">いつもの Coding Agent に、声で編集できる下書きを入力します。</p>
<p align="center">
  <a href="docs/setup-preview.ja.md#コピーして使うインストール-prompt"><strong>Mac で試す</strong></a> ·
  <a href="#音声から下書きへ">例を見る</a> ·
  <a href="https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1">v0.4.0-preview.1 を入手</a>
</p>
<p align="center"><a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <b>日本語</b></p>

## 音声から下書きへ

> この HTTP サーバーが起動しない理由を説明して。まだファイルは変更しないで。

Codex の空の入力欄で Fn を押しながら話し、離します。「まだファイルは変更しないで」が
下書きに入っていることを確認してから、編集や送信を行います。

**Fn を押しながら話す → Voxt が文字起こし → Codex の下書きを確認 → 自分で送信**

## Walkie がすること

Walkie は、既存の Coding Agent による設定と復元の手順をまとめたセットです。
普段の録音と入力は Voxt が担当します。

| コンポーネント | 担当 |
| --- | --- |
| **Agent Walkie** | 環境を確認し、公式 Voxt を検証して導入します。確認用の計画を出し、Fn、Codex 用の入力場面、言語プロファイル、開発用 Prompt、ネイティブ Skills を設定します。バックアップから設定を戻せます。 |
| [**Voxt**](https://github.com/sgl-project/sglang-omni/tree/voxt-v2.1.4/Voxt) | 録音、文字起こし、任意の文章整理を行い、入力欄に下書きを入れます。 |
| **既存の Coding Agent** | ユーザーが下書きを送信してから、既存のアカウント、モデル、権限でタスクを実行します。 |

Codex 用の場面では AutoKey は空です。下書きを送るタイミングは自分で決めます。

## 試してみる

| モード | 選び方 |
| --- | --- |
| [**基本 · ローカル音声認識**](docs/setup-preview.ja.md#基本モード--ローカル音声認識) | 初回の試用向け。Voxt がローカルで文字起こしし、編集できる下書きを入力します。 |
| [**スマート · ローカル音声認識と文章整理**](docs/setup-preview.ja.md#スマートモード--ローカル音声認識--llm-による文章整理) | Voxt で選択した文章モデルを利用します。Coding Prompt は否定、パス、識別子、バージョン番号を保つよう指示します。 |

完全なセットアップには **Apple シリコン Mac、macOS 15 以上、Voxt 2.1.4、Python 3.10 以上** が必要です。
初回は Voxt で権限とモデルを選びます。[設定ガイド](docs/setup-preview.ja.md)にコピー用 Prompt と実機検証の手順があります。

<details>
<summary>共通のインストール Prompt をコピーする</summary>

```text
https://github.com/Gavin-Meng/agent-walkie の v0.4.0-preview.1 タグを新しいディレクトリにクローンしてください。
.trae/skills/walkie-setup/SKILL.md を読み、既存の Coding Agent で Voxt の音声入力を使えるようにしてください。
未指定の希望だけ確認し、設定と復元の計画を提示してから、私の承認後に適用してください。
```

</details>

## 対応環境とクライアント

アプリ場面の自動設定は **Codex デスクトップ版**が対象です。Codex、Claude Code、Kimi Code、
OpenCode、Gemini CLI 用にネイティブ Skills の導入手順を用意しています。他のクライアントでは
Voxt の通常の音声入力を使えます。Windows 11 のガイドには Win+H と Handy の手動入力を記載しています。
Windows 用 Walkie の導入は今後の開発項目です。
[対応クライアント](.trae/skills/walkie-setup/references/clients.md) · [対応環境](docs/setup-preview.ja.md#対応環境とバージョン)

## プレビュー版の検証状況

| 状況 | 検証済みの範囲 |
| --- | --- |
| **公開プレビュー** | GitHub で `v0.4.0-preview.1` を配布しています。署名付きアプリの導入と再利用は macOS で確認しました。展開した公開キットで 72 件のテストが通過しました。 |
| **1 台の Mac での基本モード試用** | Voxt の “Return finishes a recording” をオフにした状態で、Codex の Fn 解放、下書き入力、キャンセルを再確認しました。 |
| **今後の確認** | 別の Mac での初回導入、スマートモードの実機試用、モデルの自動導入、録音ごとの辞書、ターミナルセッションの識別。 |

[公開版の検証結果](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1) · [実機検証手順](.trae/skills/walkie-setup/references/acceptance.md) · [Voxt 連携の課題](docs/voxt-setup-gaps.md)

## ドキュメントと貢献

[設定と復元](docs/setup-preview.ja.md) · [機能の範囲](.trae/skills/walkie-setup/references/capabilities.md) · [変更履歴](CHANGELOG.md) · [貢献ガイド](CONTRIBUTING.md) · [Apache-2.0](LICENSE)

紹介に使える素材。[ライト用字標](assets/brand/wordmark-light.svg) · [ダーク用字標](assets/brand/wordmark-dark.svg) · [ブランド説明](assets/brand/NOTICE.md)

音声と入力の基盤を提供する Voxt に感謝します。README の構成は [Claude Scholar](https://github.com/Galaxy-Dawn/claude-scholar) を参考にしました。
