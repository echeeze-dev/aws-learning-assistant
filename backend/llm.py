import ollama


def generate_answer(prompt: str) -> str:
    """
    OllamaでQwenを呼び出して回答を生成する
    """

    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response["message"]["content"]

