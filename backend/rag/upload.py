from io import BytesIO
from pathlib import Path

from backend.rag.documents import split_documents


class UploadError(Exception):
    """アップロード資料の処理エラー"""


def extract_uploaded_document(filename, data):
    """Markdown/PDFをテキストへ変換する"""

    suffix = Path(filename).suffix.lower()

    if suffix == ".md":
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as e:
            raise UploadError(
                "MarkdownはUTF-8で保存してください。"
            ) from e

    elif suffix == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(data))
            pages = [
                page.extract_text() or ""
                for page in reader.pages
            ]
            text = "\n\n".join(pages)
        except ModuleNotFoundError as e:
            raise UploadError(
                "PDF処理に必要なpypdfがありません。\n"
                "python -m pip install -r requirements.txt "
                "を実行してください。"
            ) from e
        except Exception as e:
            raise UploadError(
                "PDFを読み取れませんでした。"
            ) from e

    else:
        raise UploadError(
            "MarkdownまたはPDFファイルをアップロードしてください。"
        )

    if not text.strip():
        raise UploadError(
            "アップロード資料からテキストを抽出できませんでした。"
        )

    return text


def build_uploaded_chunks(filename, text):
    """アップロード資料をRAGチャンクへ分割する"""

    safe_filename = Path(filename).name

    return split_documents([{
        "source": safe_filename,
        "content": text,
        "official_urls": [],
        "last_verified": "",
    }])
