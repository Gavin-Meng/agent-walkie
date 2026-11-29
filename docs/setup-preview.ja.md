# Agent Walkie の設定

[English](setup-preview.md) · [简体中文](setup-preview.zh-CN.md) · [日本語](setup-preview.ja.md)

`0.4.0-preview.1` は、既存の Coding Agent が実行する macOS 向けセットアップです。
録音、ASR、モデル管理、テキスト補正、キー操作と入力は Voxt が担当します。
Python 3.10 以上の標準ライブラリのみを使い、普段の入力に Walkie の常駐サービスや別のアプリは不要です。

## 対応環境とバージョン

以下の Prompt は公開版 [v0.4.0-preview.1](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1) を使います。

| 環境 | 現在の使い方 |
| --- | --- |
| Apple シリコン Mac、macOS 15 以上、Python 3.10 以上 | Voxt 2.1.4 と Codex デスクトップ版で基本モードまたはスマートモードを試せます。Codex デスクトップ版はコーディング場面の自動設定に対応します。 |
| Mac 上のその他の対応クライアント | クライアント用の Skills を導入し、Voxt の通常の音声入力を使います。 |
| Windows 11 | Windows の音声入力、または独立したローカル音声認識ツールを利用できます。Windows 用の Walkie インストーラー、ショートカット、場面設定は今後の開発・検証項目です。 |
| Intel Mac と Linux | このプレビューの Voxt インストールは Apple シリコン Mac が対象です。Linux CI は設定処理とパッケージ化を検証します。 |

Windows 11 では、Codex やエディターの空の入力欄にカーソルを置き、
Win+H を押します。聞き取りが始まったら話し、パネルのマイクをクリックして
終了します。下書きを確認してから自分で送信してください。
インターネット接続とマイクへのアクセスが必要です。
[Microsoft の音声入力ガイド](https://support.microsoft.com/ja-jp/accessibility/windows/use-voice-typing-to-talk-instead-of-type-on-your-pc)

Windows でローカル音声認識を使う場合は、[Handy の公式プロジェクト](https://github.com/cjpais/Handy)
から Windows 版を導入できます。Handy でモデルとショートカットを設定し、
入力欄を選んで試します。Handy を直接使う手順です。Windows での Walkie の統合と実機検証は保留中です。

## コピーして使うインストール Prompt

選んだブロックをそのまま **Codex デスクトップ版**に貼り付けてください。
初回は基本モードが適しています。スマートモードではローカル音声認識に加えて、
Voxt で選んだ文章整理モデルを使います。

### 基本モード · ローカル音声認識

```text
既存の Codex デスクトップ版に Agent Walkie を設定してください。
https://github.com/Gavin-Meng/agent-walkie の v0.4.0-preview.1 タグを新しいローカルディレクトリにクローンし、.trae/skills/walkie-setup/SKILL.md を読んでください。
Apple シリコン Mac、macOS 15 以上、Python 3.10 以上、Codex デスクトップ版を確認してください。
試用する既存のプロジェクトは私に選ばせてください。
--skill-scope project --agent codex --language mixed --processing local --mode basic を使ってください。
導入、設定、復元の内容を示し、適用のたびに私の承認を待ってください。
既存の Voxt があれば、まずバージョンと互換性を確認してください。

初回設定は私が行います。
Voxt がなければ Skill に沿って公式 Voxt 2.1.4 の導入計画を示し、承認後に導入してください。
私に Voxt を起動させ、システム設定でマイクとアクセシビリティを許可し、文字起こしの初期設定を完了させてください。
Voxt の音声認識モデル画面で、文字起こし用の対応ローカルモデルを選ぶよう案内してください。
適切な Qwen3-ASR があれば再利用し、必要なら私がダウンロードします。
基本モードは忠実な文字起こしを使い、Codex の既存アカウントとモデルを使い続けます。

Voxt の設定を書き込む前に、メニューから通常の手順で終了するよう案内し、新しい計画を示して承認を待ってください。
適用後に Voxt を開き直し、doctor で Fn 長押し、Codex の場面設定、空の AutoKey を確認してください。

Codex の空の入力欄で実機検証します。
Fn を長押しし、録音開始を確認して “Explain what an HTTP server does. Do not modify any file.” と話します。
Fn を離し、Enter を押さずに下書きを待ちます。
録音が止まること、現在の入力欄に入ること、Do not が残ること、自動送信されないことを確認します。
もう一度録音し、録音中に Esc を押してから Fn を離し、文字が挿入されないことを確認します。
Fn を離しても止まらない場合は、Voxt の「設定 → ショートカット」で “Return finishes a recording” を一時的にオフにして再試行し、比較後に元に戻します。
観察できた結果を項目ごとに記録してください。
```

### スマートモード · ローカル音声認識 + LLM による文章整理

```text
既存の Codex デスクトップ版に Agent Walkie を設定してください。
https://github.com/Gavin-Meng/agent-walkie の v0.4.0-preview.1 タグを新しいローカルディレクトリにクローンし、.trae/skills/walkie-setup/SKILL.md を読んでください。
Apple シリコン Mac、macOS 15 以上、Python 3.10 以上、Codex デスクトップ版を確認してください。
試用する既存のプロジェクトは私に選ばせてください。
--skill-scope project --agent codex --language mixed --processing local --mode smart を使ってください。
導入、設定、復元の内容を示し、適用のたびに私の承認を待ってください。
既存の Voxt があれば、まずバージョンと互換性を確認してください。

初回設定は私が行います。
Voxt がなければ Skill に沿って公式 Voxt 2.1.4 の導入計画を示し、承認後に導入してください。
私に Voxt を起動させ、システム設定でマイクとアクセシビリティを許可し、文字起こしの初期設定を完了させてください。
Voxt の音声認識モデル画面で、文字起こし用の対応ローカル Qwen3-ASR を選択またはダウンロードします。
次に Voxt の言語モデル設定で、私の選んだサービスを設定または再利用し、文字起こし用の文章整理モデルを明示的に選びます。
既存の Ollama や LM Studio のローカルサービスも使えます。
外部サービスを選ぶ場合は、文字起こしを渡すことを私に確認してください。
認証情報は Voxt の画面で私が入力します。
文章整理モデルが利用できるまでスマートモードの設定は一時停止してください。
同梱の Coding Prompt を使い、Codex の既存アカウントとモデルを使い続けます。

Voxt の設定を書き込む前に、メニューから通常の手順で終了するよう案内し、新しい計画を示して承認を待ってください。
適用後に Voxt を開き直し、doctor で Fn 長押し、Codex の場面設定、空の AutoKey を確認してください。

Codex の空の入力欄で実機検証します。
Fn を長押しし、録音開始を確認して “Explain what an HTTP server does. Do not modify any file.” と話します。
Fn を離し、Enter を押さずに下書きを待ちます。
録音が止まること、現在の入力欄に入ること、文章整理後も Do not が残り作業が追加されないこと、自動送信されないことを確認します。
もう一度録音し、録音中に Esc を押してから Fn を離し、文字が挿入されないことを確認します。
Fn を離しても止まらない場合は、Voxt の「設定 → ショートカット」で “Return finishes a recording” を一時的にオフにして再試行し、比較後に元に戻します。
観察できた結果を項目ごとに記録してください。
```

## Agent に設定を依頼する

[README のインストール文](../README.ja.md) を Coding Agent に渡してください。
環境を検出し、未指定の希望だけを確認し、具体的な変更を示してから許可の範囲内で適用します。

Voxt がない場合、公式 `2.1.4` を `~/Applications/Voxt.app` にインストールできます。
サイズ、SHA-256、アプリの ID とバージョン、開発者署名、Gatekeeper を検証します。
macOS の通常の初回起動チェックは維持し、既存のアプリは上書きしません。

```bash
python3 .trae/skills/walkie-setup/scripts/voxt_install.py plan \
  --output /absolute/path/voxt-install-plan.json
python3 .trae/skills/walkie-setup/scripts/voxt_install.py apply \
  --plan /absolute/path/voxt-install-plan.json --approve REVIEWED_PLAN_ID
python3 .trae/skills/walkie-setup/scripts/voxt_install.py models
```

Voxt を通常どおり起動し、権限と初期設定を完了してください。
モデルの選択とダウンロードには公式 Models 画面を使います。
最後のコマンドは画面を開く要求だけで、モデルの準備完了を検証するものではありません。
既存の ASR を優先します。言語設定は主に推奨、辞書と Prompt を調整します。
スマートモードには選択済みのテキストモデル、Privacy First にはローカル ASR が必要です。
Coding Agent のアカウントとモデル設定は変更しません。

## 設定と復元

```bash
python3 .trae/skills/walkie-setup/scripts/setup.py inspect
python3 .trae/skills/walkie-setup/scripts/setup.py plan \
  --project /absolute/project --language mixed --processing auto --mode basic \
  --agent codex --agent claude --agent kimi --agent opencode --agent gemini \
  --output /absolute/path/setup-plan.json
```

使うクライアントだけを選択します。5 種類の Skills はプロジェクト単位またはユーザー単位で導入でき、
共有ディレクトリへの重複書き込みを避けます。専用 Codex アプリがない場合、
または Skills だけ必要な場合は `--skills-only` を追加してください。
このモードは Voxt がなくても動き、Voxt の設定を書き換えません。
[クライアントの配置先と呼び出し方](../.trae/skills/walkie-setup/references/clients.md) を参照してください。

計画の阻害要因と未完了項目を確認します。Voxt の設定を書き込む前に通常の操作で終了し、
計画を作り直して新しい ID を適用します。

```bash
python3 .trae/skills/walkie-setup/scripts/setup.py apply \
  --plan /absolute/path/setup-plan.json --approve REVIEWED_PLAN_ID
python3 .trae/skills/walkie-setup/scripts/setup.py doctor --project /absolute/project
python3 .trae/skills/walkie-setup/scripts/setup.py rollback \
  --project /absolute/project --transaction TRANSACTION_ID
```

バックアップと記録は `~/Library/Application Support/AgentWalkieSetup/` に保存します。
更新時は新しいセットを実行します。ユーザーが変更した管理対象の内容は上書きしません。
復元は無関係な設定を維持し、後から編集された管理対象は拒否します。
書き込み中は対象 Skills を他のエディタで閉じてください。
同一ユーザーのプロジェクトは Voxt の管理記録を共有するため、最新のトランザクションから、
記録されたプロジェクトを指定して復元します。
`0.3.0-preview.1` の旧記録は元のセットで復元してから更新してください。
復元は設定と Skills が対象で、Voxt やモデルは削除しません。
旧セットが Setup の素材ディレクトリに音声技能の `SKILL.md` を置いた場合、
そのトランザクションを復元してから更新してください。
新セットは `assets/voice-task.md` を使い、重複検出を防ぎます。旧管理パスの復元も可能です。

## 実装と未完了項目

| 対象 | 実装済み | 検証または上流対応が必要 |
|---|---|---|
| 公式 Voxt 導入 | 固定リリースの検証、新規導入、既存アプリの再利用 | 新しい Mac の起動、権限、実際の音声 |
| Skills | Codex、Claude Code、Kimi Code、OpenCode、Gemini CLI | 各クライアントでの実際の検出 |
| 場面別設定 | 専用 Codex アプリ、基本・スマート Prompt、自動送信なし | Fn の押下と解放、入力先、通常アプリの動作 |
| プリセット | 中国語、英語、混在、日本語、その他、軽量・プライバシー優先 | 実際の認識品質 |
| モデル | 既存選択、環境に応じた推奨、公式 Models 画面 | 完全自動導入 API と動作確認 |
| 辞書 | 公式 CSV 形式の開発用語 | 場面別の有効化；全体には適用しない |

設定対象は Voxt `2.1.4`、settings `6`、app rules `1` です。
自動の音声場面設定は専用 Codex アプリだけに対応します。
5 種類の Skills 対応は、5 種類の音声場面対応を意味しません。
Cursor、VS Code、Warp、DeepSeek と一般のターミナルは自動場面設定の対象外です。

実際の音声で [検証手順](../.trae/skills/walkie-setup/references/acceptance.md) を実行してください。
自動テストは人による検証の代わりにはなりません。
[機能の範囲](../.trae/skills/walkie-setup/references/capabilities.md) と
[上流の不足機能](voxt-setup-gaps.md) も参照してください。

## 配布物を検証する

```bash
python3 -m unittest discover -s tests/setup -v
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip --verify-only
```

3 言語の文書、独自ロゴ、設定スクリプト、リソース、テスト、検証マニフェスト、
Apache-2.0 ライセンスを含みます。私的な設定、音声、モデル、Voxt のバイナリと
旧ブラウザ実装は含みません。CI は一時ディレクトリで設定処理を検証します。
署名済みアプリの実際の導入は macOS で別に確認し、新しい Mac と人による Fn 音声検証は未完了です。
