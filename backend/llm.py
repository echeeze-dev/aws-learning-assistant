import ollama


def stream_answer(prompt: str):
    """
    Qwenの回答をストリーミングで取得する
    """

    stream = ollama.chat(
        model="qwen2.5:3b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        stream=True
    )

    for chunk in stream:
        text = chunk["message"]["content"]

        if text:
            yield text


def generate_answer(prompt: str) -> str:
    """
    Qwenの回答をまとめて取得する
    """

    return "".join(stream_answer(prompt))