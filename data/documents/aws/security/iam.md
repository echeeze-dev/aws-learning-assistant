---
official_urls:
  - https://docs.aws.amazon.com/ja_jp/IAM/latest/UserGuide/introduction.html
last_verified: "2026-12-28"
---

# AWS IAM概要

**階層:** AWS > セキュリティ > IAM  
**役割:** AWSリソースへの認証・認可とアクセス権限の管理

AWS Identity and Access Management（IAM）は、誰がどのAWSリソースに対して何をできるかを管理するサービスです。

## AIサービスとの関係

BedrockやSageMaker AIを使用する際も、必要な操作だけを許可する最小権限の考え方が重要です。IAMはBedrockの下位機能ではなく、複数サービスにまたがる共通のセキュリティ基盤です。

## 重要用語

- **認証**: 誰なのかを確認すること。
- **認可**: どの操作を許可するかを決めること。
- **IAMロール**: 一時的な認証情報による権限の委任などに使う仕組み。
