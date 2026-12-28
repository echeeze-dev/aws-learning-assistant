from pathlib import Path
import re


def load_documents(directory: Path):
    """Markdownファイルを再帰的に読み込む"""

    documents = []

    for path in sorted(directory.rglob("*.md")):
        text = path.read_text(encoding="utf-8")

        if not text.strip():
            continue

        documents.append({
            "source": path.relative_to(directory).as_posix(),
            "content": text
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
                "content": section
            })

    return chunks