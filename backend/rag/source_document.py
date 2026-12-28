from pathlib import Path


class SourceDocumentError(Exception):
    """学習資料の参照が不正な場合のエラー"""


def resolve_source_document(directory: Path, source: str) -> Path:
    """資料ディレクトリ内のMarkdownファイルを安全に解決する"""

    if not isinstance(source, str) or not source:
        raise SourceDocumentError("資料のパスが指定されていません。")

    root = directory.resolve()
    candidate = (root / source).resolve()

    try:
        candidate.relative_to(root)
    except ValueError as e:
        raise SourceDocumentError(
            "資料ディレクトリ外のファイルは表示できません。"
        ) from e

    if candidate.suffix.lower() != ".md":
        raise SourceDocumentError("Markdown資料のみ表示できます。")

    if not candidate.is_file():
        raise SourceDocumentError("指定された資料が見つかりません。")

    return candidate
