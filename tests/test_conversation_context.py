import unittest

from backend.llm import (
    build_llm_messages,
    get_llm_history_usage,
)
from backend.rag.rag import (
    build_contextual_query,
    get_rag_history_usage,
)


class ConversationContextTest(unittest.TestCase):
    def test_history_usage_reports_selected_messages_and_characters(self):
        history = [
            {"role": "user", "content": "古い"},
            {"role": "assistant", "content": "古い回答"},
            {"role": "user", "content": "新しい"},
        ]

        llm_usage = get_llm_history_usage(
            history,
            max_messages=2,
            max_characters=100,
        )
        rag_usage = get_rag_history_usage(
            history,
            max_messages=2,
            max_characters=100,
        )

        self.assertEqual(llm_usage["message_count"], 2)
        self.assertEqual(llm_usage["character_count"], 7)
        self.assertEqual(rag_usage["message_count"], 2)
        self.assertEqual(rag_usage["character_count"], 7)

    def test_history_usage_reports_character_truncation(self):
        usage = get_llm_history_usage(
            [
                {"role": "user", "content": "1234567890"},
                {"role": "assistant", "content": "abcdefghij"},
            ],
            max_messages=2,
            max_characters=12,
        )

        self.assertEqual(usage["message_count"], 2)
        self.assertEqual(usage["character_count"], 12)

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
