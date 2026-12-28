---
official_urls:
  - https://docs.aws.amazon.com/ja_jp/bedrock/
  - https://docs.aws.amazon.com/ja_jp/bedrock/latest/userguide/knowledge-base.html
last_verified: "2026-12-28"
---

# Amazon Bedrockの主要機能

**階層:** AWS > AI・機械学習 > Amazon Bedrock > 主要機能  
**親ページ:** [Bedrock概要](overview.md)

## モデル推論

モデルにプロンプトを渡して応答を得る中核機能。利用するモデル・エンドポイントに応じて対応APIを確認します。

## Knowledge Bases for Amazon Bedrock

独自資料から情報を検索し、生成AIの回答に活用するRAG構築を支援する機能です。RAGは「資料の準備 → 検索 → 回答生成」の流れで理解できます。

## Agents for Amazon Bedrock

モデルによる判断と設定されたアクションを組み合わせ、複数ステップのタスクを支援します。

## Guardrails for Amazon Bedrock

生成AIアプリケーションの用途に応じたコンテンツ制御など、安全対策を設定する機能です。

## モデルのカスタマイズ

対応モデルでは、用途に合わせてモデルを調整できます。モデルや方式によって利用条件が異なります。

## 機能間の位置づけ

- 推論: **回答を生成する**
- Knowledge Bases: **回答に使う情報を探す**
- Agents: **処理を組み立てて実行する**
- Guardrails: **入力・出力などに安全対策を適用する**

## このプロジェクトとの関係

現在のOllama + Qwen + ChromaDBによるローカルRAGは、Bedrock Knowledge Basesを直接使用するものではありません。検索と回答生成の基本的な考え方を学ぶための実装です。
