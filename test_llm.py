from backend.llm import (
    check_environment,
    stream_answer,
    LLMError
)


def main():

    try:
        check_environment()

        question = "AWSのIAMとは何ですか？"

        print("質問:", question)
        print("回答:", end="", flush=True)

        for text in stream_answer(question):
            print(text, end="", flush=True)

        print()

    except LLMError as e:
        print()
        print("エラー:", e)


if __name__ == "__main__":
    main()
