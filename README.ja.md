<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/wordmark-dark.svg">
    <img src="assets/brand/wordmark-light.svg" width="450" alt="Agent Walkie">
  </picture>
</p>
<h3 align="center">次の変更を、声で伝える。</h3>
<p align="center">いつもの Coding Agent と、音声で作業を続ける。</p>
<p align="center"><a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <b>日本語</b></p>
<p align="center"><a href="https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1">macOS プレビュー · v0.4.0-preview.1</a> · <a href="LICENSE">Apache-2.0</a></p>

[対応環境](docs/setup-preview.ja.md#対応環境とバージョン) · [基本・スマートの設定 Prompt](docs/setup-preview.ja.md#コピーして使うインストール-prompt)

**次の一文を Coding Agent に渡して、セットアップを始めます。**

> https://github.com/Gavin-Meng/agent-walkie のタグ `v0.4.0-preview.1` を新しいローカルディレクトリにクローンし、`.trae/skills/walkie-setup/SKILL.md` を読んで、既存の Agent に音声コーディングを設定してください。未指定の希望だけ確認し、変更内容を示して、私の許可の範囲内で適用してください。

**Fn を長押し → 要望を話す → 離す → 下書きを確認 → 自分で送信。**

[Walkie を使う理由](#walkie-を使う理由) · [話し方の例](#話し方の例) · [プロファイル](#プロファイル) · [対応ツール](#対応ツール) · [ドキュメント](#ドキュメント)

## Walkie を使う理由

エラーを説明し、変更を伝え、条件を明確にすることも開発の一部です。
Walkie は、その指示を普段使う開発ツールに音声で届けるためのセットです。

[Voxt](https://github.com/sgl-project/sglang-omni/tree/voxt-v2.1.4/Voxt) を基盤に、
言語プロファイル、慎重なコーディング用プロンプト、ネイティブ Skills、
対応するアプリ設定と復元を準備します。録音と文字起こしは Voxt、
タスクの実行は Coding Agent が担当します。

- **一文でセットアップを始める。** Agent が環境を確認し、計画を示して、必要な Skills だけ導入します。
- **話した意図を保つ。** 基本モードは忠実な文字起こし。スマートモードでは、Voxt で選んだモデルによる文章整理を追加できます。
- **いつもの作業を続ける。** 指示は編集できる下書きとして入力され、送信は自分で決めます。Agent のアカウントと権限はそのまま使います。
- **設定を戻せる。** バックアップと所有権の確認により、更新や復元が後からの個人設定を上書きしないようにします。

## 話し方の例

次の指示を話して、できあがった下書きを確認してみてください。

| 場面 | 指示の例 |
|---|---|
| コードを理解する | 「このエラーがどこから来るか説明して。ファイルは変更しないで。」 |
| 変更を絞る | 「このコンポーネントの空状態を直して。API は変更しないで。」 |
| 作業を続ける | 「前の変更を続けて。余白だけ調整して。」 |
| レビューする | 「この diff の正しさを確認して。変更は適用しないで。」 |

日本語と英語の技術用語を混ぜて話せます。送信前に識別子、パスと「変更しないで」などの条件を確認してください。

## プロファイル

セットアップ時に選びます。多言語の文字起こしに、言語ごとに別のモデルを用意する必要はありません。

| プロファイル | 向いている使い方 |
|---|---|
| Chinese Coding | 中国語の説明と英語の技術用語 |
| English Coding | 英語の指示と識別子 |
| Mixed Coding | 同じタスクで中国語と英語を切り替える |
| Japanese Coding | 日本語の説明と英語の技術用語 |
| Other Language | セットアップ時に指定する言語 |
| Lightweight | 小さなローカル音声認識モデルを優先して推薦 |
| Privacy First | ローカル音声認識と基本の文字起こし |

**基本モード**が既定です。**スマートモード**は任意で、文章整理モデルの選択が必要です。
Privacy First は音声処理の設定です。Coding Agent 自体はリモートモデルを使う場合があります。

## 対応ツール

完全なセットアップには **Apple シリコン Mac、macOS 15 以上、Voxt 2.1.4、Python 3.10 以上** が必要です。
インストーラーで公式 Voxt を準備できます。Windows 11 の手動入力は[対応環境](docs/setup-preview.ja.md#対応環境とバージョン)をご覧ください。

| 開発ツール | ネイティブ Skills | コーディング用アプリ場面の自動設定 |
|---|---|---|
| Codex | 対応 | 独立した Codex アプリのみ |
| Claude Code | 対応 | 未対応 |
| Kimi Code | 対応 | 未対応 |
| OpenCode | 対応 | 未対応 |
| Gemini CLI | 対応 | 未対応 |

他のクライアントは Voxt の通常の文字入力を使います。CLI セッションの自動識別は今後の対応項目です。
[クライアント設定](.trae/skills/walkie-setup/references/clients.md)に導入先と Skills のみの設定方法があります。

## プレビュー版の現状

公開版には公式 Voxt インストーラー、言語プロファイル、5 種類のネイティブ Skills、
Codex アプリ設定とバックアップ・更新・復元が含まれます。モデルは Voxt の公式画面で選択します。

**日常利用の前に、自分の Mac で Fn の押下・解放、マイク録音と下書きの入力を確認してください。**
実機での Fn 検証と新しい Mac での導入検証は継続中です。[公開版の検証結果](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1)

モデルの自動導入、録音ごとの辞書、ターミナルセッションの識別は今後の対応項目です。
[Voxt 連携の課題](docs/voxt-setup-gaps.md)をご覧ください。

## ドキュメント

| 入口 | 内容 |
|---|---|
| [設定ガイド](docs/setup-preview.ja.md) | 設定 Prompt、Windows での使い方、権限、モデル、復元 |
| [実機検証](.trae/skills/walkie-setup/references/acceptance.md) | Fn、入力先、キャンセル、手動送信の確認 |
| [対応クライアント](.trae/skills/walkie-setup/references/clients.md) | 5 種類の Skills とアプリ設定の範囲 |
| [機能の範囲](.trae/skills/walkie-setup/references/capabilities.md) | 公開版で設定できることと復元方法 |
| [変更履歴](CHANGELOG.md) | 公開したリリースの変更 |
| [貢献ガイド](CONTRIBUTING.md) | 小さな変更、再現できる検証と上流への協力 |

音声と入力の基盤を提供する Voxt に感謝します。
[Claude Scholar](https://github.com/Galaxy-Dawn/claude-scholar) の場面別紹介とドキュメント構成を参考にしました。
Walkie のブランドは独自の制作です。[ブランド説明](assets/brand/NOTICE.md)をご覧ください。
