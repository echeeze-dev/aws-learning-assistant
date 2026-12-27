from backend.llm import generate_answer


def main():
    question = "AWSのIAMとは何ですか？"

    print("質問:", question)

    answer = generate_answer(question)

    print("回答:", answer)


if __name__ == "__main__":
    main()

