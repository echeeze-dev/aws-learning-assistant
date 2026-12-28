---
official_urls:
  - https://docs.aws.amazon.com/ja_jp/whitepapers/latest/aws-overview/introduction.html
  - https://docs.aws.amazon.com/ja_jp/whitepapers/latest/aws-overview/amazon-web-services-cloud-platform.html
last_verified: "2026-12-28"
---

# AWS概要

**階層:** AWS > 概要  
**役割:** 全体像・サービス分類

## AWSとは

Amazon Web Services（AWS）は、コンピューティング、ストレージ、データベース、ネットワーク、AI・機械学習、セキュリティなどのクラウドサービスを提供するプラットフォームです。

## サービスの分類と関係

| 分類 | 主な役割 | 代表例 |
|---|---|---|
| コンピューティング | アプリや処理の実行 | EC2、Lambda |
| ストレージ | ファイル・オブジェクトの保存 | S3 |
| データベース | データの管理 | RDS、DynamoDB |
| AI・機械学習 | モデルの利用・開発 | Bedrock、SageMaker AI |
| セキュリティ | 認証・認可など | IAM |

これらは上下の親子関係ではなく、組み合わせて利用するサービス分野です。例えば、AIアプリはBedrockで推論し、S3に資料を置き、IAMでアクセスを制御できます。

## 次に読む

- [AI・機械学習の位置づけ](ai-ml/overview.md)
- [IAM](security/iam.md)
