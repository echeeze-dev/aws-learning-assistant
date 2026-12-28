import logging
import sys
from pathlib import Path

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx


PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from backend.llm import (
    check_environment,
    stream_answer,
    LLMError,
)

from backend.rag.rag import (
    retrieve_context,
    build_rag_prompt,
    RAGError,
)
from backend.rag.documents import normalize_source_urls
from backend.rag.markdown import sanitize_chat_markdown


logger = logging.getLogger(__name__)

SOURCE_PAGE_PATH = "../pages/source_document.py"


def create_source_page():
    """資料ページを作成する"""

    return st.Page(
        SOURCE_PAGE_PATH,
        title="学習資料",
        icon="📄",
        url_path="source_document",
    )


def check_streamlit_runtime():
    ctx = get_script_run_ctx(suppress_warning=True)

    if ctx is None:
        print(
            "ERROR: Streamlitサーバー上で実行されていません。\n"
            "次のコマンドで起動してください。\n\n"
            "python -m streamlit run frontend/app.py"
        )
        sys.exit(1)


def show_sources(sources):
    """回答に使用した検索資料を表示する"""

    if not sources:
        return

    with st.expander("📚 参照した学習資料"):
        for index, source in enumerate(sources, 1):
            source_urls = normalize_source_urls(
                source.get("source_urls", [])
            )

            source_page = create_source_page()

            st.page_link(
                source_page,
                label=f"資料{index}: {source['source']}",
                icon="📄",
                query_params={"source": source["source"]},
            )

            for url_index, url in enumerate(source_urls, 1):
                st.markdown(
                    f"[AWS公式資料{url_index}]({url})"
                )

            st.page_link(
                source_page,
                label="学習資料を表示",
                icon="📄",
                query_params={"source": source["source"]},
            )

            last_verified = source.get(
                "source_last_verified",
                "",
            )

            if last_verified:
                st.caption(
                    f"最終確認日: {last_verified}"
                )

            st.caption(
                f"検索距離: {source['distance']:.4f}"
            )
            st.text(source["content"])


def main():
    check_streamlit_runtime()

    st.set_page_config(
        page_title="AWS Learning Assistant",
        page_icon="🤖",
        layout="centered",
    )

    st.title("🤖 AWS Learning Assistant")
    st.caption("Ollama + Qwen + ChromaDB")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    with st.sidebar:
        st.header("設定")

        use_rag = st.toggle(
            "RAG検索を使用する",
            value=True,
        )

        st.caption(
            "ON：学習資料を検索して回答\n"
            "OFF：通常のQwenチャット"
        )

        if st.button("新しいチャット"):
            st.session_state.messages = []
            st.rerun()

        if st.button("環境を再確認"):
            st.rerun()

    try:
        check_environment()

    except LLMError as e:
        st.error(str(e))
        st.stop()

    # 過去のメッセージ
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            content = message["content"]

            if message["role"] == "assistant":
                content = sanitize_chat_markdown(
                    content,
                    message.get("sources", []),
                )

            st.markdown(content)

            if message["role"] == "assistant":
                show_sources(message.get("sources", []))

    question = st.chat_input(
        "AWSについて質問してください"
    )

    if not question:
        return

    st.session_state.messages.append({
        "role": "user",
        "content": question,
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        answer = ""
        sources = []
        placeholder = st.empty()

        try:
            prompt = question

            if use_rag:
                with st.spinner("学習資料を検索しています..."):
                    sources = retrieve_context(question)

                prompt = build_rag_prompt(
                    question,
                     sources,
                )

            with st.spinner("回答を生成しています..."):
                for text in stream_answer(prompt):
                    answer += text
                    safe_answer = sanitize_chat_markdown(
                        answer,
                        sources,
                    )
                    placeholder.markdown(safe_answer + " ▌")

            answer = sanitize_chat_markdown(answer, sources)
            placeholder.markdown(answer)

            show_sources(sources)

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
            })

        except (LLMError, RAGError) as e:
            if answer:
                placeholder.markdown(answer)

            st.error(str(e))
            logger.warning(
                "Chat failed: %s",
                type(e).__name__,
            )

        except Exception as e:
            if answer:
                placeholder.markdown(answer)

            logger.exception(
                "Unexpected chat error: %s: %s",
                type(e).__name__,
                str(e),
            )

            st.error(
                "処理中に予期しないエラーが発生しました。\n"
                f"原因: {type(e).__name__}: {e}"
            )


def run_navigation():
    """チャットと資料ページをStreamlitナビゲーションへ登録する"""

    chat_page = st.Page(
        main,
        title="AWS Learning Assistant",
        icon="🤖",
        default=True,
    )
    source_page = create_source_page()

    navigation = st.navigation(
        [chat_page, source_page],
        position="hidden",
    )
    navigation.run()


if __name__ == "__main__":
    run_navigation()