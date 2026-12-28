# AWS学習ドキュメント

AWS全体からサービス、個別機能へとたどるための目次です。各ページは独自の学習用要約です。

## 学習マップ

- [AWS概要](aws/overview.md)
  - [AI・機械学習の位置づけ](aws/ai-ml/overview.md)
    - [Amazon Bedrock概要](aws/ai-ml/bedrock/overview.md)
      - [Bedrock主要機能](aws/ai-ml/bedrock/features.md)
    - [Amazon SageMaker AI概要](aws/ai-ml/sagemaker-ai/overview.md)
  - [セキュリティとIAM](aws/security/iam.md)

## 管理方針

- 1ファイル1テーマ。概要→詳細の順にリンクする。
- 事実・定義には公式URLを添える。更新時には公式情報を再確認する。
- 各MarkdownのFront Matterに`official_urls`と`last_verified`を記録する。
- RAG取り込み時は見出しと親カテゴリ、元URLをメタデータとして保持する。
- AWS公式文書の原文を大量に複製せず、独自の要約を記録する。

## Front Matterの例

```markdown
---
official_urls:
  - https://docs.aws.amazon.com/ja_jp/bedrock/
last_verified: "2026-12-28"
---

# Amazon Bedrock
```

`official_urls`は`https://docs.aws.amazon.com/`配下のURLのみ利用します。
