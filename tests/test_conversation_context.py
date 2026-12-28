import unittest

from backend.llm import build_llm_messages
from backend.rag.rag import build_contextual_query


class ConversationContextTest(unittest.TestCase):
    def test_llm_messages_include_bounded_history_and_current_question(self):
        messages = build_llm_messages(
            "それとSageMaker AIの違いは？",
            [
                {"role": "user", "content": "Bedrockとは？"},
                {"role": "assistant", "content": "Bedrockは..."},
            ],
            max_messages=2,
            max_characters=100,
        )

        self.assertEqual(
            messages,
            [
                {"role": "user", "content": "Bedrockとは？"},
                {"role": "assistant", "content": "Bedrockは..."},
                {
                    "role": "user",
                    "content": "それとSageMaker AIの違いは？",
                },
            ],
        )

    def test_llm_history_limit_keeps_newest_messages(self):
        messages = build_llm_messages(
            "現在",
            [
                {"role": "user", "content": "古い"},
                {"role": "assistant", "content": "古い回答"},
                {"role": "user", "content": "新しい"},
            ],
            max_messages=2,
            max_characters=100,
        )

        self.assertEqual(
            messages,
            [
                {"role": "assistant", "content": "古い回答"},
                {"role": "user", "content": "新しい"},
                {"role": "user", "content": "現在"},
            ],
        )

    def test_contextual_rag_query_includes_recent_history(self):
        query = build_contextual_query(
            "それとSageMaker AIの違いは？",
            [
                {"role": "user", "content": "Bedrockとは？"},
                {"role": "assistant", "content": "Bedrockは..."},
            ],
        )

        self.assertIn("user: Bedrockとは？", query)
        self.assertIn("assistant: Bedrockは...", query)
        self.assertIn(
            "現在の質問:\nそれとSageMaker AIの違いは？",
            query,
        )


if __name__ == "__main__":
    unittest.main()
