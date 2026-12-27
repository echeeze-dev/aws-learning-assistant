from backend.llm import stream_answer


def main():
    question = "AWSのIAMとは何ですか？"

    print("質問:", question)
    print("回答:", end="", flush=True)

    for text in stream_answer(question):
        print(text, end="", flush=True)

    print()


if __name__ == "__main__":
    main()
