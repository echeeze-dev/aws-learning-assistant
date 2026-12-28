import json
from pathlib import Path
import re
from urllib.parse import urlsplit

import yaml


class DocumentMetadataError(Exception):
    """資料のFront Matterが不正な場合のエラー"""


def is_valid_source_url(url):
    """AWS公式資料のHTTPS URLかを判定する"""

    if not isinstance(url, str):
        return False

    try:
        parsed = urlsplit(url)

        return (
            parsed.scheme == "https"
            and parsed.hostname == "docs.aws.amazon.com"
            and not parsed.username
            and not parsed.password
        )
    except ValueError:
        return False


def normalize_source_urls(value):
    """URL一覧またはChromaDBのJSON文字列を正規化する"""

    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return []

    if not isinstance(value, list):
        return []

    return [
        url
        for url in value
        if is_valid_source_url(url)
    ]


def parse_front_matter(text: str, source: str):
    """MarkdownのFront Matterと本文を分離する"""

    if not text.startswith("---\n"):
        return text, {}

    end_marker = text.find("\n---\n", 4)

    if end_marker == -1:
        raise DocumentMetadataError(
            f"{source}: Front Matterの終了記号が見つかりません。"
        )

    yaml_text = text[4:end_marker]
    body = text[end_marker + 5:].lstrip("\r\n")

    try:
        metadata = yaml.safe_load(yaml_text)
    except yaml.YAMLError as e:
        raise DocumentMetadataError(
            f"{source}: Front MatterのYAMLを解析できません。"
        ) from e

    if metadata is None:
        metadata = {}

    if not isinstance(metadata, dict):
        raise DocumentMetadataError(
            f"{source}: Front Matterはマッピングである必要があります。"
        )

    return body, metadata


def load_documents(directory: Path):
    """Markdownファイルを再帰的に読み込む"""

    documents = []

    for path in sorted(directory.rglob("*.md")):
        text = path.read_text(encoding="utf-8")

        if not text.strip():
            continue

        source = path.relative_to(directory).as_posix()
        content, metadata = parse_front_matter(text, source)

        if not content.strip():
            continue

        last_verified = metadata.get("last_verified")

        documents.append({
            "source": source,
            "content": content,
            "official_urls": normalize_source_urls(
                metadata.get("official_urls", [])
            ),
            "last_verified": (
                str(last_verified) if last_verified is not None else ""
            ),
        })

    return documents


def split_documents(documents):
    """見出しを基準に文章を分割する"""

    chunks = []

    for document in documents:
        sections = re.split(
            r"(?=^#{1,3} )",
            document["content"],
            flags=re.MULTILINE
        )

        for index, section in enumerate(sections):
            section = section.strip()

            if not section:
                continue

            chunks.append({
                "id": f'{document["source"]}::{index}',
                "source": document["source"],
                "content": section,
                "official_urls": document.get("official_urls", []),
                "last_verified": document.get("last_verified", ""),
                "source_type": document.get("source_type", "document"),
                "source_path": document.get("source_path", ""),
                "source_url": document.get("source_url", ""),
                "session_id": document.get("session_id", ""),
            })

    return chunks