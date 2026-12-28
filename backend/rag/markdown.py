import re
from urllib.parse import parse_qs, urlencode, urlsplit


MARKDOWN_LINK_PATTERN = re.compile(
    r"\[([^\]]+)\]\(([^)]+)\)"
)

SOURCE_DOCUMENT_PATH = "/source_document"


def build_source_document_url(source: str) -> str:
    """学習資料ページのURLを作成する"""

    query = urlencode({"source": source})

    return f"{SOURCE_DOCUMENT_PATH}?{query}"


def sanitize_chat_markdown(markdown: str, sources: list) -> str:
    """相対Markdownリンクを学習資料ページへ変換する"""

    source_paths = set()

    for source in sources:
        source_path = source.get("source", "")

        if source_path:
            source_paths.add(source_path)

    def find_source_path(target_path):
        target_path = target_path.replace("\\", "/")
        target_path = target_path.removeprefix("./")

        while target_path.startswith("../"):
            target_path = target_path[3:]

        candidates = [
            source_path
            for source_path in source_paths
            if (
                source_path == target_path
                or source_path.endswith(f"/{target_path}")
                or source_path.rsplit("/", 1)[-1] == target_path
            )
        ]

        if len(candidates) == 1:
            return candidates[0]

        return None

    def replace_link(match):
        label, target = match.groups()

        try:
            parsed = urlsplit(target)
        except ValueError:
            return label

        if target.startswith("#"):
            return match.group(0)

        if parsed.scheme or parsed.netloc:
            if (
                parsed.scheme in ("http", "https")
                and parsed.hostname
                and parsed.hostname not in (
                    "localhost",
                    "127.0.0.1",
                    "::1",
                )
            ):
                return match.group(0)

            if parsed.hostname not in (
                "localhost",
                "127.0.0.1",
                "::1",
            ):
                return label

        if parsed.path in (
            SOURCE_DOCUMENT_PATH,
            SOURCE_DOCUMENT_PATH.removeprefix("/"),
        ):
            query = parse_qs(parsed.query)
            source = query.get("source", [None])[0]

            if source in source_paths:
                return (
                    f"[{label}]"
                    f"({build_source_document_url(source)})"
                )

            return label

        target_path = parsed.path.removeprefix("/")
        source_path = find_source_path(target_path)

        if source_path:
            return (
                f"[{label}]"
                f"({build_source_document_url(source_path)})"
            )

        return label

    return MARKDOWN_LINK_PATTERN.sub(replace_link, markdown)
