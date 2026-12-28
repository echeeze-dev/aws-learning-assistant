from io import BytesIO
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
