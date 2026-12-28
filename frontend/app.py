import logging
import sys
from pathlib import Path

import streamlit as st

from streamlit.runtime.scriptrunner import get_script_run_ctx


# プロジェクトルートをPythonの検索パスに追加
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from backend.llm import (
    check_environment,
    stream_answer,
    LLMError
)


logger = logging.getLogger(__name__)


def check_streamlit_runtime():
    """
    Streamlitの実行コンテキストを確認する。
    """

    ctx = get_script_run_ctx(suppress_warning=True)

    if ctx is None:
        print(
            "\nERROR: Streamlitサーバー上で実行されていません。\n"
            "次のコマンドで起動してください。\n\n"
            "python -m streamlit run frontend/app.py\n"
        )

        sys.exit(1)


def main():

    # Streamlit実行環境の確認
    check_streamlit_runtime()

    st.set_page_config(
        page_title="AWS Learning Assistant",
        page_icon="🤖",
        layout="centered"
    )

    st.title("🤖 AWS Learning Assistant")

    st.caption("Ollama + Qwen ローカルAI")

    # 会話履歴
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # サイドバー
    with st.sidebar:

        st.header("設定")

        if st.button("新しいチャット"):
            st.session_state.messages = []
            st.rerun()

        recheck_requested = st.button("環境を再確認")

    # Ollama環境確認
    try:
        check_environment()

    except LLMError as e:
        st.error(str(e))
        st.stop()

    if recheck_requested:
        st.success("環境 OK（Ollama・AIモデル利用可能）")

    # 会話履歴表示
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # 質問入力
    question = st.chat_input(
        "AWSについて質問してください"
    )

    if not question:
        return

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    # AI回答
    with st.chat_message("assistant"):

        placeholder = st.empty()

        answer = ""

        try:
            with st.spinner("回答を生成しています..."):

                for text in stream_answer(question):
                    answer += text

                    placeholder.markdown(
                        answer + " ▌"
                    )

            placeholder.markdown(answer)

        except LLMError as e:

            # 途中まで生成した回答を残す
            if answer:
                placeholder.markdown(answer)

            st.error(str(e))

            logger.warning(
                "LLM generation failed: %s",
                type(e).__name__
            )

            return

    # 正常終了した回答のみ履歴に保存
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })


if __name__ == "__main__":
    main()
