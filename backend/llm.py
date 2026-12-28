import logging
import shutil

import ollama
import httpx


logger = logging.getLogger(__name__)

MODEL_NAME = "qwen2.5:3b"
MAX_HISTORY_MESSAGES = 12
MAX_HISTORY_CHARACTERS = 8000


class LLMError(Exception):
    """LLM関連のエラー"""


class OllamaConnectionError(LLMError):
    """Ollamaへの接続エラー"""


class ModelNotFoundError(LLMError):
    """モデルが見つからないエラー"""


class LLMGenerationError(LLMError):
    """回答生成エラー"""


def check_environment():
    """
    Ollamaとモデルの利用可否を確認する。
    """

    # Ollamaのインストール確認
    if shutil.which("ollama") is None:
        raise OllamaConnectionError(
            "Ollamaが見つかりません。\n"
            "https://ollama.com/download から"
            "インストールしてください。"
        )

    try:
        models = ollama.list()

    except (ConnectionError, httpx.ConnectError) as e:
        raise OllamaConnectionError(
            "Ollamaに接続できません。\n"
            "Ollamaが起動しているか確認してください。"
        ) from e

    except Exception as e:
        logger.exception("Ollama environment check failed")

        raise LLMError(
            "Ollamaの状態を確認できませんでした。"
        ) from e

    # インストール済みモデルを取得
    installed_models = [
        model.model
        for model in models.models
    ]

    if MODEL_NAME not in installed_models:
        raise ModelNotFoundError(
            f"AIモデル {MODEL_NAME} がありません。\n"
            f"次のコマンドを実行してください。\n\n"
            f"ollama pull {MODEL_NAME}"
        )

    return True


def build_llm_messages(
    prompt: str,
    history=None,
    max_messages=MAX_HISTORY_MESSAGES,
    max_characters=MAX_HISTORY_CHARACTERS,
):
    """履歴上限を適用したOllama用メッセージを作成する"""

    messages = []
    used_characters = 0

    for message in reversed(history or []):
        role = message.get("role")
        content = message.get("content")

        if role not in ("user", "assistant") or not isinstance(content, str):
            continue

        if not content:
            continue

        if len(messages) >= max_messages:
            break

        if used_characters + len(content) > max_characters:
            remaining = max_characters - used_characters

            if remaining <= 0:
                break

            content = content[-remaining:]

        messages.append({
            "role": role,
            "content": content,
        })
        used_characters += len(content)

    messages.reverse()
    messages.append({
        "role": "user",
        "content": prompt,
    })

    return messages


def stream_answer(
    prompt: str,
    history=None,
    max_messages=MAX_HISTORY_MESSAGES,
    max_characters=MAX_HISTORY_CHARACTERS,
):
    """
    Qwenの回答をストリーミングで返す。
    """

    try:
        stream = ollama.chat(
            model=MODEL_NAME,
            messages=build_llm_messages(
                prompt,
                history,
                max_messages,
                max_characters,
            ),
            stream=True
        )

        for chunk in stream:
            text = chunk["message"]["content"]

            if text:
                yield text

    except (ConnectionError, httpx.ConnectError) as e:
        raise OllamaConnectionError(
            "Ollamaとの通信が切断されました。"
        ) from e

    except ollama.ResponseError as e:
        logger.exception("Ollama response error")

        if e.status_code == 404:
            raise ModelNotFoundError(
                f"モデル {MODEL_NAME} が見つかりません。"
            ) from e

        raise LLMGenerationError(
            "AIモデルの実行中にエラーが発生しました。"
        ) from e

    except Exception as e:
        logger.exception("Unexpected LLM error")

        raise LLMGenerationError(
            "回答生成中に予期しないエラーが発生しました。"
        ) from e


def generate_answer(prompt: str) -> str:
    """
    完成した回答を文字列として返す。
    """

    return "".join(stream_answer(prompt))
