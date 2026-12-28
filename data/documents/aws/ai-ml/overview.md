---
official_urls:
  - https://docs.aws.amazon.com/ja_jp/bedrock/latest/userguide/what-is-bedrock.html
  - https://docs.aws.amazon.com/ja_jp/sagemaker/latest/dg/whatis.html
last_verified: "2026-12-28"
---

# AWSのAI・機械学習

**階層:** AWS > AI・機械学習  
**役割:** AIサービスの選択と相互関係

## 全体像

AWSのAI・機械学習分野には、生成AIアプリケーションを構築するサービスと、モデルの開発・学習・デプロイを広く扱うサービスがあります。

| サービス | 主な位置づけ |
|---|---|
| Amazon Bedrock | 基盤モデルを利用した生成AIアプリケーション構築 |
| Amazon SageMaker AI | 機械学習モデルの構築・学習・デプロイ・運用 |

機能には重なりもあり、完全に排他的な分類ではありません。

## サービスをまたぐ仕組み

- **IAM**: AIサービスへのアクセス権限を制御する共通基盤。
- **S3**: データや資料を保存するために組み合わせられるストレージ。
- **RAG**: 外部情報を検索し、モデルの回答に利用する設計方式。AWS固有のサービス名ではありません。

## 次に読む

- [Amazon Bedrock概要](bedrock/overview.md)
- [Amazon SageMaker AI概要](sagemaker-ai/overview.md)
- [IAM](../security/iam.md)
