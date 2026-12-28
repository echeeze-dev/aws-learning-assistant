# AWS Learning Assistant

AWS Certified AI Practitionerの学習を目的とした、
RAG（Retrieval-Augmented Generation）型AI学習アシスタントです。

## プロジェクトの目的

AWS公式ドキュメントを参考に整理した学習資料を活用しながら、
AWSのサービスや技術について質問できるAIアシスタントを開発します。

最初はローカル環境で無料のRAGシステムを構築し、
将来的にはAWS上への移行とAndroidアプリ化を目指します。

## 主な機能

### 実装済み

- Ollama + Qwen 2.5 3BによるローカルLLM実行
- PythonからのLLM呼び出しとストリーミング出力
- StreamlitによるチャットUIとセッション内の会話履歴表示
- Ollama接続エラー・モデル未導入などの基本的な例外処理
- AWS学習ドキュメントの階層的な整理（AWS概要、Bedrockなど）
- Markdownドキュメントの読み込み・見出し単位の分割
- EmbeddingGemmaによる文章のベクトル化
- ChromaDBへのベクトル登録と類似検索（Phase 6 動作確認済み）
- チャットの参照資料からベースMarkdownを別ページで表示

### 実装予定

- 検索した学習資料をQwenの回答に反映するRAG統合と参照元表示
- 会話履歴の永続保存
- 長期記憶
- Web検索・Tool Calling
- Amazon Bedrockへの対応
- Windows EXE化
- Androidアプリ化

> 現時点ではChromaDBによる関連文書の検索まで動作確認済みです。検索結果を使った回答生成は次のPhaseで実装します。

## 使用技術

| 分類 | 技術 |
|---|---|
| 開発言語 | Python |
| LLM実行環境 | Ollama |
| LLM | Qwen 2.5 3B |
| Embeddingモデル | EmbeddingGemma |
| Web UI | Streamlit |
| ベクトルDB | ChromaDB |
| AWS連携（将来利用予定） | boto3 |
| 開発環境 | Windows / VS Code |

## セットアップ

開発環境の構築手順は以下を参照してください。

[開発環境構築手順](docs/DEVELOPMENT.md)

### チャット画面の起動

Ollamaが起動している状態で、プロジェクトのルートから実行します。

```powershell
python -m streamlit run frontend/app.py
```

### ドキュメントの登録・検索

EmbeddingGemmaを準備します。

```powershell
ollama pull embeddinggemma
```

学習資料をChromaDBに登録し、検索を確認します。

```powershell
python scripts/index_documents.py
python scripts/search_documents.py
```

## 開発ロードマップ

- [x] Python開発環境構築
- [x] Ollama導入
- [x] PythonからQwenを呼び出す
- [x] 回答のストリーミング対応
- [x] Streamlitチャット画面
- [x] 基本的な例外処理
- [x] AWS学習ドキュメントの階層化
- [x] EmbeddingGemma + ChromaDBによる文書検索
- [x] 検索結果を使ったRAG回答・参照元表示
- [ ] 会話履歴の永続保存・長期記憶
- [ ] Web検索・Tool Calling
- [ ] AWS移行
- [ ] Windows EXE化
- [ ] Androidアプリ化

## ドキュメント管理

学習資料は`data/documents/`にMarkdown形式で保存します。
AWS全体 → カテゴリ → サービス → 機能の階層で整理し、公式資料への参照リンクを記録します。

ChromaDBの生成データ（`data/chroma/`）はGit管理から除外し、Markdownから再生成する方針です。

※ AIの回答や学習用要約には誤りが含まれる可能性があります。重要な情報はAWS公式ドキュメントで確認してください。
