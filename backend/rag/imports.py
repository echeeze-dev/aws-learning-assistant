from html.parser import HTMLParser
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import requests

from backend.rag.upload import UploadError


MAX_DOWNLOAD_BYTES = 5 * 1024 * 1024


class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.ignored_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in ("script", "style"):
            self.ignored_depth += 1

    def handle_endtag(self, tag):
        if tag.lower() in ("script", "style") and self.ignored_depth:
            self.ignored_depth -= 1

    def handle_data(self, data):
        if not self.ignored_depth:
            self.parts.append(data)


def extract_html_text(data):
    """HTMLから本文テキストを抽出する"""

    parser = _HTMLTextExtractor()
    parser.feed(data.decode("utf-8", errors="replace"))

    text = "\n".join(
        part.strip()
        for part in parser.parts
        if part.strip()
    )

    if not text:
        raise UploadError(
            "URLのページからテキストを抽出できませんでした。"
        )

    return text


def fetch_url_document(url):
    """URLからMarkdown/PDF資料を取得する"""

    try:
        parsed = urlsplit(url)
    except ValueError as e:
        raise UploadError("URLが不正です。") from e

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise UploadError("httpまたはhttpsのURLを指定してください。")

    try:
        response = requests.get(
            url,
            timeout=10,
            stream=True,
        )
        response.raise_for_status()

        content = bytearray()

        for chunk in response.iter_content(chunk_size=65536):
            content.extend(chunk)

            if len(content) > MAX_DOWNLOAD_BYTES:
                raise UploadError(
                    "URLの取得上限は5MBです。"
                )

    except UploadError:
        raise
    except requests.RequestException as e:
        raise UploadError(
            "URLから資料を取得できませんでした。"
        ) from e

    content_type = response.headers.get(
        "Content-Type",
        "",
    ).lower()
    data = bytes(content)

    if "pdf" in content_type or parsed.path.lower().endswith(".pdf"):
        from backend.rag.upload import extract_uploaded_document

        text = extract_uploaded_document(
            "download.pdf",
            data,
        )
        filename = (
            f"url_{sha256(url.encode('utf-8')).hexdigest()[:12]}.md"
        )
        data = text.encode("utf-8")

    elif "html" in content_type:
        text = extract_html_text(data)
        filename = (
            f"url_{sha256(url.encode('utf-8')).hexdigest()[:12]}.md"
        )
        data = text.encode("utf-8")

    elif "text" in content_type:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as e:
            raise UploadError(
                "URLのテキストはUTF-8である必要があります。"
            ) from e

        filename = (
            f"url_{sha256(url.encode('utf-8')).hexdigest()[:12]}.md"
        )
        data = text.encode("utf-8")

    else:
        raise UploadError(
            "HTML、テキスト、PDFのみ取り込めます。"
        )

    return filename, data, url


def iter_folder_documents(folder):
    """フォルダ配下のMarkdown/PDFを再帰的に列挙する"""

    root = Path(folder).expanduser().resolve()

    if not root.is_dir():
        raise UploadError(
            "指定されたフォルダが見つかりません。"
        )

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue

        if path.suffix.lower() not in (".md", ".pdf"):
            continue

        if any(part.startswith(".") for part in path.relative_to(root).parts):
            continue

        yield (
            path.relative_to(root).as_posix(),
            path.read_bytes(),
        )
