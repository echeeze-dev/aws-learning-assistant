from io import BytesIO
from pathlib import Path
import unittest
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.generic import (
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

from backend.rag.upload import (
    build_uploaded_chunks,
    extract_uploaded_document,
    UploadError,
)
from backend.rag.imports import (
    extract_html_text,
    fetch_url_document,
    iter_folder_documents,
)


class UploadTest(unittest.TestCase):
    def test_markdown_is_extracted_and_split(self):
        text = extract_uploaded_document(
            "sample.md",
            "# 見出し\n本文".encode("utf-8"),
        )
        chunks = build_uploaded_chunks("sample.md", text)

        self.assertEqual(text, "# 見出し\n本文")
        self.assertEqual(chunks[0]["source"], "sample.md")
        self.assertIn("本文", chunks[0]["content"])

    def test_uploaded_chunks_keep_session_and_source_metadata(self):
        chunks = build_uploaded_chunks(
            "sample.md",
            "# 見出し\n本文",
            session_id="session-id",
            source_type="url",
            source_path="data/uploads/session-id/sample.md",
            source_url="https://example.com/page",
        )

        self.assertEqual(chunks[0]["session_id"], "session-id")
        self.assertEqual(chunks[0]["source_type"], "url")
        self.assertEqual(
            chunks[0]["source_path"],
            "data/uploads/session-id/sample.md",
        )
        self.assertEqual(
            chunks[0]["source_url"],
            "https://example.com/page",
        )

    def test_non_utf8_markdown_is_rejected(self):
        with self.assertRaises(UploadError):
            extract_uploaded_document(
                "sample.md",
                b"\xff",
            )

    def test_unsupported_file_is_rejected(self):
        with self.assertRaises(UploadError):
            extract_uploaded_document(
                "sample.txt",
                b"text",
            )

    def test_pdf_text_is_extracted(self):
        writer = PdfWriter()
        page = writer.add_blank_page(width=612, height=792)
        font = writer._add_object(
            DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            })
        )
        content = DecodedStreamObject()
        content.set_data(
            b"BT /F1 12 Tf 72 720 Td (PDF text) Tj ET"
        )
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({
                NameObject("/F1"): font,
            }),
        })
        page[NameObject("/Contents")] = writer._add_object(content)

        output = BytesIO()
        writer.write(output)

        text = extract_uploaded_document(
            "sample.pdf",
            output.getvalue(),
        )

        self.assertIn("PDF text", text)

    def test_html_text_is_extracted(self):
        text = extract_html_text(
            (
                "<html><body><h1>Title</h1><script>bad()</script>"
                "<p>本文</p></body></html>"
            ).encode("utf-8")
        )

        self.assertIn("Title", text)
        self.assertIn("本文", text)
        self.assertNotIn("bad()", text)

    def test_url_document_is_fetched_and_converted(self):
        response = unittest.mock.Mock()
        response.headers = {"Content-Type": "text/html"}
        response.iter_content.return_value = [
            (
                "<html><body><p>URL本文</p></body></html>"
            ).encode("utf-8")
        ]

        with unittest.mock.patch(
            "backend.rag.imports.requests.get",
            return_value=response,
        ):
            filename, data, source_url = fetch_url_document(
                "https://example.com/page"
            )

        self.assertTrue(filename.endswith(".md"))
        self.assertIn("URL本文", data.decode("utf-8"))
        self.assertEqual(
            source_url,
            "https://example.com/page",
        )

    def test_folder_documents_are_recursively_listed(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "nested").mkdir()
            (root / "sample.md").write_text(
                "# テスト",
                encoding="utf-8",
            )
            (root / "nested" / "sample.pdf").write_bytes(b"pdf")
            (root / "ignore.txt").write_text(
                "ignore",
                encoding="utf-8",
            )

            documents = list(iter_folder_documents(root))

        self.assertEqual(
            [filename for filename, _ in documents],
            ["nested/sample.pdf", "sample.md"],
        )

    def test_missing_pypdf_has_clear_error(self):
        with patch.dict("sys.modules", {"pypdf": None}):
            with self.assertRaisesRegex(
                UploadError,
                "python -m pip install",
            ):
                extract_uploaded_document(
                    "sample.pdf",
                    b"not a pdf",
                )


if __name__ == "__main__":
    unittest.main()
