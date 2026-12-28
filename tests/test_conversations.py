from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from backend.conversations import ConversationStore


class ConversationStoreTest(unittest.TestCase):
    def test_session_messages_sources_and_documents_persist(self):
        with TemporaryDirectory() as directory:
            db_path = Path(directory) / "conversations.sqlite3"
            store = ConversationStore(db_path)
            session_id = store.create_session("テスト")

            store.add_message(
                session_id,
                "user",
                "Bedrockとは？",
            )
            store.add_message(
                session_id,
                "assistant",
                "Bedrockは...",
                [{
                    "source": "bedrock.md",
                    "content": "本文",
                }],
            )
            store.add_document(
                session_id,
                "bedrock.md",
                Path(directory) / "bedrock.md",
                "hash",
            )

            reopened = ConversationStore(db_path)
            messages = reopened.load_messages(session_id)
            documents = reopened.list_documents(session_id)

        self.assertEqual(messages[0]["content"], "Bedrockとは？")
        self.assertEqual(messages[1]["sources"][0]["source"], "bedrock.md")
        self.assertEqual(documents[0]["filename"], "bedrock.md")

    def test_delete_session_cascades_messages_and_documents(self):
        with TemporaryDirectory() as directory:
            store = ConversationStore(
                Path(directory) / "conversations.sqlite3"
            )
            session_id = store.create_session()
            store.add_message(session_id, "user", "質問")
            store.add_document(
                session_id,
                "sample.md",
                Path(directory) / "sample.md",
                "hash",
            )

            store.delete_session(session_id)

            self.assertIsNone(store.get_session(session_id))
            self.assertEqual(store.load_messages(session_id), [])
            self.assertEqual(store.list_documents(session_id), [])

    def test_initial_session_uses_existing_collection(self):
        with TemporaryDirectory() as directory:
            store = ConversationStore(
                Path(directory) / "conversations.sqlite3"
            )

            session_id = store.ensure_initial_session()
            session = store.get_session(session_id)

        self.assertEqual(session_id, "aws-default")
        self.assertEqual(session["collection_name"], "aws_documents")


if __name__ == "__main__":
    unittest.main()
