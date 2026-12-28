---
official_urls:
  - https://docs.aws.amazon.com/ja_jp/bedrock/latest/userguide/what-is-bedrock.html
  - https://docs.aws.amazon.com/ja_jp/bedrock/latest/userguide/key-definitions.html
last_verified: "2026-12-28"
---

# Amazon Bedrock概要

**階層:** AWS > AI・機械学習 > Amazon Bedrock  
**役割:** 基盤モデルを使う生成AIアプリケーションの構築

## 概要

Amazon Bedrockは、Amazonおよび外部プロバイダーの基盤モデル（Foundation Models）を利用できるフルマネージドサービスです。APIなどを通じて生成AI機能をアプリケーションに組み込めます。

## 全体の中での位置づけ

- **AWS全体**: AI・機械学習カテゴリのサービス。
- **AI・機械学習内**: 既存の基盤モデルを使った生成AIアプリケーション構築が中心。
- **Bedrock内部**: モデル推論を核に、Knowledge Bases、Agents、Guardrailsなどの機能を組み合わせる。

## 基本用語

- **基盤モデル（FM）**: 多様なタスクに応用できる事前学習済みAIモデル。
- **プロンプト**: モデルへの入力や指示。
- **推論**: モデルが入力から応答を生成する処理。
- **Embedding**: 情報を数値ベクトルで表現し、類似性の比較などに使う技術。

## 関連サービス

- [SageMaker AI](../sagemaker-ai/overview.md): モデルの開発・学習・デプロイを広く扱う。
- [IAM](../../security/iam.md): Bedrockの操作権限を管理する。

## 次に読む

- [Bedrockの主要機能](features.md)
