# AWS Learning Assistant

AWS Certified AI Practitionerの学習を目的とした、
RAG（Retrieval-Augmented Generation）型AI学習アシスタントです。

## プロジェクトの目的

AWS公式ドキュメントを参照しながら、
AWSのサービスや技術について質問できるAIアシスタントを開発します。

最初はローカル環境で無料のRAGシステムを構築し、
将来的にはAWS上への移行とAndroidアプリ化を目指します。

## 主な機能

### 実装済み
- Ollama + QwenによるローカルLLM実行
- PythonからのLLM呼び出し

### 実装予定
- StreamlitによるチャットUI
- AWS公式ドキュメントを使用したRAG
- 会話履歴の保存
- 長期記憶
- Web検索・Tool Calling
- Amazon Bedrockへの対応
- Androidアプリ化

## 使用技術

| 分類 | 技術 |
|---|---|
| 開発言語 | Python |
| LLM実行環境 | Ollama |
| LLM | Qwen 2.5 3B |
| Web UI | Streamlit |
| ベクトルDB | ChromaDB |
| AWS連携 | boto3 |
| 開発環境 | Windows / VS Code |

## セットアップ

開発環境の構築手順は以下を参照してください。

[開発環境構築手順](docs/DEVELOPMENT.md)

## 開発ロードマップ

- [x] Python開発環境構築
- [x] Ollama導入
- [x] PythonからQwenを呼び出す
- [x] Streamlitチャット画面
- [ ] AWS公式ドキュメントのRAG
- [ ] 会話履歴・長期記憶
- [ ] Web検索・Tool Calling
- [ ] AWS移行
- [ ] Androidアプリ化