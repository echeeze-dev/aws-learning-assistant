# 開発環境構築手順

## 1. 開発環境

本プロジェクトの初期開発環境は以下のとおりです。

| 項目 | 内容 |
|---|---|
| OS | Windows（64bit） |
| CPU | Intel Core i5-1335U |
| RAM | 16GB |
| GPU | Intel Iris Xe Graphics |
| 開発エディター | Visual Studio Code |
| Python | 3.12系推奨 |
| Ollama | 0.40.26 |
| LLM | Qwen 2.5 3B |

※Pythonやライブラリの正確なバージョンは、
実際の環境に合わせて更新してください。

## 2. 必要なソフトウェア

以下をインストールします。

- Python
- Visual Studio Code
- Git
- Ollama

公式サイト：

- Python: https://www.python.org/
- VS Code: https://code.visualstudio.com/
- Git: https://git-scm.com/
- Ollama: https://ollama.com/

## 3. プロジェクトの取得

GitHubからリポジトリを取得します。

```powershell
git clone https://github.com/YOUR_USERNAME/aws-learning-assistant.git

cd aws-learning-assistant
```

## 4. Python仮想環境の作成

```powershell
python -m venv .venv
```

仮想環境を有効化します。

```powershell
.\.venv\Scripts\Activate.ps1
```

PowerShellの実行ポリシーでエラーになる場合は、
現在のPowerShellセッションに限定して設定します。

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

その後、再度仮想環境を有効化します。

```powershell
.\.venv\Scripts\Activate.ps1
```

## 5. Pythonライブラリのインストール

pipを更新します。

```powershell
python -m pip install --upgrade pip
```

必要なライブラリをインストールします。

```powershell
python -m pip install -r requirements.txt
```

正常にインストールされたか確認します。

```powershell
python -c "import streamlit, ollama, chromadb, boto3, pypdf; print('OK')"
```

`OK`と表示されれば成功です。

## 5.1 会話履歴と資料保存

アプリ起動時に `data/conversations.sqlite3` が作成され、
会話・メッセージ・参照元・セッション資料が保存されます。

サイドバーの「セッション名」へ名前を入力し、
「名前を保存」で変更できます。

会話記憶には次の上限があります。

- LLMへ渡す履歴: 最新12メッセージ、最大8000文字
- RAG検索へ渡す文脈: 最新4メッセージ、最大2000文字

サイドバーの「会話記憶の使用状況」に、
現在の履歴が上限に対して何メッセージ・何文字使用しているかを表示します。
上限を超える場合は新しい履歴を優先し、古い履歴から省略します。

新しいチャットごとにセッション専用のChromaDBコレクションが作成されます。
サイドバーからMarkdownまたはPDFをアップロードすると、
アップロード資料だけを検索対象としてRAG回答できます。

インターネットURLを指定すると、HTML・テキスト・PDFを取得して
Markdownへ変換後に登録します。ローカルフォルダパスを指定すると、
配下のMarkdown/PDFを再帰的に登録します。

URL取得は最大5MBまでです。ローカルフォルダの指定は、
Streamlitを起動したPCのファイルシステムを参照します。

アップロード資料は `data/uploads/<session_id>/` に保存されます。
保存データを削除する場合は、アプリを停止してから
`data/conversations.sqlite3`、`data/chroma/`、`data/uploads/` を
対象に確認してください。

## 6. Ollamaのインストール

Ollama公式サイトからWindows版をインストールします。

https://ollama.com/download

または、公式のPowerShellインストールスクリプトを利用します。

```powershell
irm https://ollama.com/install.ps1 | iex
```

※インストールスクリプトの内容と配布元を確認してから実行してください。

インストール後、バージョンを確認します。

```powershell
ollama --version
```

## 7. Qwenモデルの導入

```powershell
ollama pull qwen2.5:3b
```

モデル一覧を確認します。

```powershell
ollama list
```

対話モードで動作確認します。

```powershell
ollama run qwen2.5:3b
```

例：

```text
>>> AWSのIAMについて説明してください。
```

終了するには以下を入力します。

```text
/bye
```

## 8. Pythonからの動作確認

プロジェクトルートで以下を実行します。

```powershell
python test_llm.py
```

Qwenから回答が表示されれば成功です。

## 9. VS Codeの設定

1. VS Codeでプロジェクトフォルダーを開く
2. Python拡張機能（Microsoft）をインストール
3. Ctrl + Shift + Pを押す
4. `Python: Select Interpreter`を選択
5. `.venv/Scripts/python.exe`を選択

## 10. 補足

### 仮想環境について

`.venv`はGit管理対象外です。

別のPCでは、仮想環境を新しく作成し、
`requirements.txt`からライブラリを再インストールします。

### Ollamaについて

Ollama本体とQwenモデルは、
Pythonの仮想環境には含まれません。

別途インストールが必要です。