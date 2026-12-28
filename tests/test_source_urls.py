import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from backend.rag.documents import (
    load_documents,
    normalize_source_urls,
)
from backend.rag.rag import build_rag_prompt
from backend.rag.vector_store import (
    delete_stale_document_chunks,
    get_collection,
    index_documents,
    search_documents,
)
from backend.rag.markdown import (
    build_source_document_url,
    sanitize_chat_markdown,
)
from backend.rag.source_document import (
    resolve_source_document,
    resolve_uploaded_document,
    SourceDocumentError,
)
from frontend.app import (
    create_session_callback,
    rename_session_callback,
    run_navigation,
    show_document_sidebar,
    show_sources,
)


class FakeCollection:
    def __init__(self, query_result=None):
        self.query_result = query_result
        self.upsert_calls = []

    def count(self):
        return 1

    def upsert(self, **kwargs):
        self.upsert_calls.append(kwargs)

    def query(self, **kwargs):
        return self.query_result


class SourceUrlTest(unittest.TestCase):
    def test_rename_session_callback_updates_title(self):
        store = unittest.mock.Mock()
        state = {
            "current_session_id": "session-id",
            "session_title_session-id": " 変更後の名前  ",
        }

        with patch("frontend.app.st.session_state", state):
            rename_session_callback(
                store,
                "session_title_session-id",
            )

        store.update_title.assert_called_once_with(
            "session-id",
            "変更後の名前",
        )

    def test_rename_session_callback_rejects_empty_title(self):
        store = unittest.mock.Mock()
        state = {
            "current_session_id": "session-id",
            "session_title_session-id": "   ",
        }

        with patch("frontend.app.st.session_state", state):
            rename_session_callback(
                store,
                "session_title_session-id",
            )

        store.update_title.assert_not_called()

    def test_create_session_callback_updates_widget_before_instantiation(self):
        store = unittest.mock.Mock()
        store.create_session.return_value = "new-session"

        with patch(
            "frontend.app.st.session_state",
            SimpleNamespace(),
        ) as state:
            create_session_callback(store)

        self.assertEqual(
            state.current_session_id,
            "new-session",
        )
        self.assertEqual(state.messages, [])
        self.assertEqual(
            state.conversation_selector,
            "new-session",
        )

    @patch("frontend.app.st.file_uploader")
    @patch("frontend.app.st.subheader")
    def test_document_uploader_uses_streamlit_argument(
        self,
        subheader,
        file_uploader,
    ):
        file_uploader.return_value = None
        store = unittest.mock.Mock()
        store.list_documents.return_value = []

        show_document_sidebar(store, {
            "id": "session-id",
            "collection_name": "session_collection",
        })

        file_uploader.assert_called_once_with(
            "Markdown/PDFをアップロード",
            type=["md", "pdf"],
            accept_multiple_files=True,
        )

    @patch("backend.rag.vector_store.chromadb.PersistentClient")
    def test_get_collection_uses_session_collection_name(
        self,
        persistent_client,
    ):
        get_collection(
            Path("sample"),
            "session_123",
        )

        persistent_client.return_value.get_or_create_collection.assert_called_once_with(
            name="session_123",
        )

    def test_stale_document_chunks_are_removed(self):
        collection = unittest.mock.Mock()
        collection.get.return_value = {
            "ids": ["sample.md::0", "sample.md::1"],
        }

        delete_stale_document_chunks(
            collection,
            "sample.md",
            ["sample.md::0"],
        )

        collection.delete.assert_called_once_with(
            ids=["sample.md::1"],
        )

    @patch("frontend.app.st.page_link")
    @patch("frontend.app.st.Page")
    def test_show_sources_uses_entrypoint_relative_page_path(
        self,
        page,
        page_link,
    ):
        source_page = object()
        page.return_value = source_page

        show_sources([{
            "source": "aws/ai-ml/bedrock/features.md",
            "source_urls": [
                "https://docs.aws.amazon.com/ja_jp/bedrock/"
            ],
            "source_last_verified": "2026-12-28",
            "distance": 0.1,
            "content": "本文",
        }])

        page.assert_called_once_with(
            "../pages/source_document.py",
            title="学習資料",
            icon="📄",
            url_path="source_document",
        )
        self.assertEqual(page_link.call_count, 2)
        page_link.assert_has_calls([
            unittest.mock.call(
                source_page,
                label="資料1: aws/ai-ml/bedrock/features.md",
                icon="📄",
                query_params={
                    "source": "aws/ai-ml/bedrock/features.md"
                },
            ),
            unittest.mock.call(
                source_page,
                label="学習資料を表示",
                icon="📄",
                query_params={
                    "source": "aws/ai-ml/bedrock/features.md"
                },
            ),
        ])

    @patch("frontend.app.st.page_link")
    @patch("frontend.app.st.Page")
    def test_show_sources_adds_session_id_for_uploaded_document(
        self,
        page,
        page_link,
    ):
        source_page = object()
        page.return_value = source_page

        show_sources([{
            "source": "sample.md",
            "source_type": "uploaded",
            "session_id": "session-id",
            "source_path": "data/uploads/session-id/sample.md",
            "source_urls": [],
            "distance": 0.1,
            "content": "本文",
        }])

        page_link.assert_has_calls([
            unittest.mock.call(
                source_page,
                label="資料1: sample.md",
                icon="📄",
                query_params={
                    "source": "sample.md",
                    "session_id": "session-id",
                },
            ),
            unittest.mock.call(
                source_page,
                label="学習資料を表示",
                icon="📄",
                query_params={
                    "source": "sample.md",
                    "session_id": "session-id",
                },
            ),
        ])

    @patch("frontend.app.st.navigation")
    @patch("frontend.app.st.Page")
    def test_run_navigation_registers_source_page(
        self,
        page,
        navigation,
    ):
        chat_page = object()
        source_page = object()
        page.side_effect = [chat_page, source_page]
        navigation.return_value.run = unittest.mock.Mock()

        run_navigation()

        self.assertEqual(page.call_count, 2)
        navigation.assert_called_once_with(
            [chat_page, source_page],
            position="hidden",
        )
        navigation.return_value.run.assert_called_once_with()

    def test_resolve_source_document_accepts_markdown_inside_directory(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "aws" / "overview.md"
            path.parent.mkdir()
            path.write_text("# AWS概要", encoding="utf-8")

            resolved = resolve_source_document(
                Path(directory),
                "aws/overview.md",
            )

        self.assertEqual(resolved, path)

    def test_resolve_source_document_rejects_path_traversal(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(SourceDocumentError):
                resolve_source_document(
                    Path(directory),
                    "../outside.md",
                )

    def test_resolve_source_document_rejects_non_markdown(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sample.txt"
            path.write_text("text", encoding="utf-8")

            with self.assertRaises(SourceDocumentError):
                resolve_source_document(
                    Path(directory),
                    "sample.txt",
                )

    def test_resolve_uploaded_document_uses_session_directory(self):
        with TemporaryDirectory() as directory:
                upload_root = Path(directory)
                session_root = upload_root / "session-id"
                session_root.mkdir()
                path = session_root / "sample.md"
                path.write_text("# テスト", encoding="utf-8")

                resolved = resolve_uploaded_document(
                    upload_root,
                    "session-id",
                    "sample.md",
                )

        self.assertEqual(resolved, path)

    def test_resolve_uploaded_document_rejects_traversal(self):
        with TemporaryDirectory() as directory:
                upload_root = Path(directory)
                (upload_root / "session-id").mkdir()

                with self.assertRaises(SourceDocumentError):
                    resolve_uploaded_document(
                        upload_root,
                        "session-id",
                        "../outside.md",
                    )

    def test_load_documents_normalizes_front_matter_urls(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sample.md"
            path.write_text(
                """---
official_urls:
  - https://docs.aws.amazon.com/ja_jp/bedrock/
  - http://docs.aws.amazon.com/invalid.html
  - javascript:alert(1)
last_verified: "2026-12-28"
---

# テスト

本文
""",
                encoding="utf-8",
            )

            documents = load_documents(Path(directory))

        self.assertEqual(
            documents[0]["official_urls"],
            ["https://docs.aws.amazon.com/ja_jp/bedrock/"],
        )
        self.assertEqual(
            documents[0]["last_verified"],
            "2026-12-28",
        )
        self.assertTrue(
            documents[0]["content"].startswith("# テスト")
        )

    def test_index_documents_saves_url_metadata(self):
        collection = FakeCollection()
        chunk = {
            "id": "sample.md::0",
            "source": "sample.md",
            "content": "本文",
            "official_urls": [
                "https://docs.aws.amazon.com/ja_jp/bedrock/"
            ],
            "last_verified": "2026-12-28",
        }

        with patch(
            "backend.rag.vector_store.create_embeddings",
            return_value=[[0.1]],
        ):
            count = index_documents(collection, [chunk])

        metadata = collection.upsert_calls[0]["metadatas"][0]

        self.assertEqual(count, 1)
        self.assertEqual(
            json.loads(metadata["source_urls"]),
            chunk["official_urls"],
        )
        self.assertEqual(
            metadata["source_last_verified"],
            "2026-12-28",
        )

    def test_search_documents_normalizes_url_metadata(self):
        collection = FakeCollection({
            "documents": [["本文"]],
            "metadatas": [[{
                "source": "sample.md",
                "source_urls": json.dumps([
                    "https://docs.aws.amazon.com/ja_jp/bedrock/",
                    "https://example.com/not-aws.html",
                ]),
                "source_last_verified": "2026-12-28",
            }]],
            "distances": [[0.1]],
        })

        with patch(
            "backend.rag.vector_store.create_embeddings",
            return_value=[[0.1]],
        ):
            results = search_documents(collection, "質問")

        self.assertEqual(
            results[0]["source_urls"],
            ["https://docs.aws.amazon.com/ja_jp/bedrock/"],
        )
        self.assertEqual(
            results[0]["source_last_verified"],
            "2026-12-28",
        )

    def test_missing_or_invalid_url_metadata_is_safe(self):
        self.assertEqual(normalize_source_urls([]), [])
        self.assertEqual(normalize_source_urls("invalid json"), [])
        self.assertEqual(
            normalize_source_urls(
                "https://docs.aws.amazon.com/ja_jp/bedrock/"
            ),
            [],
        )
        self.assertEqual(
            normalize_source_urls([
                "https://[invalid"
            ]),
            [],
        )

    def test_prompt_contains_urls_and_source_number(self):
        prompt = build_rag_prompt(
            "Bedrockとは？",
            [{
                "source": "sample.md",
                "source_urls": [
                    "https://docs.aws.amazon.com/ja_jp/bedrock/"
                ],
                "source_last_verified": "2026-12-28",
                "content": "本文",
            }],
        )

        self.assertIn("[資料1]", prompt)
        self.assertIn("参照元: sample.md", prompt)
        self.assertIn(
            "公式URL: https://docs.aws.amazon.com/ja_jp/bedrock/",
            prompt,
        )
        self.assertIn("最終確認日: 2026-12-28", prompt)

    def test_relative_markdown_links_use_source_document_url(self):
        sources = [{
            "source": "aws/ai-ml/bedrock/features.md",
            "source_urls": [
                "https://docs.aws.amazon.com/ja_jp/bedrock/"
            ],
        }]

        markdown = (
            "詳細は[Bedrock主要機能](features.md)を参照してください。"
        )

        self.assertEqual(
            sanitize_chat_markdown(markdown, sources),
            (
                "詳細は"
                "[Bedrock主要機能]"
                "("
                f"{build_source_document_url(sources[0]['source'])}"
                ")"
                "を参照してください。"
            ),
        )

    def test_unmatched_relative_link_becomes_plain_text(self):
        markdown = "詳細は[内部資料](unknown.md)を参照してください。"

        self.assertEqual(
            sanitize_chat_markdown(markdown, []),
            "詳細は内部資料を参照してください。",
        )

    def test_parent_relative_link_uses_source_document_url(self):
        sources = [{
            "source": "aws/ai-ml/sagemaker-ai/overview.md",
            "source_urls": [
                "https://docs.aws.amazon.com/ja_jp/sagemaker/latest/dg/whatis.html"
            ],
        }]

        markdown = "[SageMaker AI](../sagemaker-ai/overview.md)"

        self.assertEqual(
            sanitize_chat_markdown(markdown, sources),
            (
                "[SageMaker AI]"
                "("
                f"{build_source_document_url(sources[0]['source'])}"
                ")"
            ),
        )

    def test_localhost_link_uses_source_document_url(self):
        markdown = "[内部資料](http://localhost:8501/features.md)"

        self.assertEqual(
            sanitize_chat_markdown(markdown, [{
                "source": "aws/ai-ml/bedrock/features.md",
            }]),
            (
                "[内部資料]"
                "("
                "/source_document?source="
                "aws%2Fai-ml%2Fbedrock%2Ffeatures.md"
                ")"
            ),
        )

    def test_source_document_link_is_preserved(self):
        source = "aws/ai-ml/bedrock/features.md"
        markdown = (
            "[内部資料]"
            f"({build_source_document_url(source)})"
        )

        self.assertEqual(
            sanitize_chat_markdown(markdown, [{"source": source}]),
            markdown,
        )

    def test_external_markdown_link_is_unchanged(self):
        markdown = (
            "[AWS公式資料]"
            "(https://docs.aws.amazon.com/ja_jp/bedrock/)"
        )

        self.assertEqual(
            sanitize_chat_markdown(markdown, []),
            markdown,
        )


if __name__ == "__main__":
    unittest.main()
