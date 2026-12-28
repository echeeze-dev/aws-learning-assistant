import logging
import sys
from hashlib import sha256
from pathlib import Path

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx


PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from backend.llm import (
    check_environment,
    stream_answer,
    get_llm_history_usage,
    LLMError,
)
from backend.conversations import ConversationStore

from backend.rag.rag import (
    build_contextual_query,
    get_rag_history_usage,
    retrieve_context,
    build_rag_prompt,
    RAGError,
)
from backend.rag.upload import (
    build_uploaded_chunks,
    extract_uploaded_document,
    UploadError,
)
from backend.rag.imports import (
    fetch_url_document,
    iter_folder_documents,
)
from backend.rag.vector_store import (
    delete_collection,
    delete_document_from_collection,
    delete_stale_document_chunks,
    get_collection,
    index_documents,
)
from backend.rag.documents import normalize_source_urls
from backend.rag.markdown import sanitize_chat_markdown


logger = logging.getLogger(__name__)

SOURCE_PAGE_PATH = "../pages/source_document.py"
CONVERSATIONS_DB_PATH = PROJECT_ROOT / "data" / "conversations.sqlite3"
CHROMA_DB_PATH = PROJECT_ROOT / "data" / "chroma"
UPLOADS_PATH = PROJECT_ROOT / "data" / "uploads"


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


def show_sources(sources, session_id=""):
    """回答に使用した検索資料を表示する"""

    if not sources:
        return

    with st.expander("📚 参照した学習資料"):
        for index, source in enumerate(sources, 1):
            source_urls = normalize_source_urls(
                source.get("source_urls", [])
            )

            source_page = create_source_page()
            source_type = source.get("source_type", "document")
            source_session_id = source.get(
                "session_id",
                session_id,
            )
            query_params = {"source": source["source"]}

            if source_type in ("uploaded", "url"):
                query_params["session_id"] = source_session_id

            source_path = source.get("source_path", "")
            source_url = source.get("source_url", "")

            if (
                source_type == "uploaded"
                and source_path
                and Path(source["source"]).suffix.lower() == ".pdf"
            ):
                file_path = PROJECT_ROOT / source_path

                if file_path.is_file():
                    st.download_button(
                        f"資料{index}: {source['source']}をダウンロード",
                        data=file_path.read_bytes(),
                        file_name=source["source"],
                        mime="application/pdf",
                    )
                else:
                    st.caption(
                        f"資料{index}: {source['source']} "
                        "(ファイルが見つかりません)"
                    )
            else:
                st.page_link(
                    source_page,
                    label=f"資料{index}: {source['source']}",
                    icon="📄",
                    query_params=query_params,
                )

            if source_url:
                st.markdown(f"[取得元URL]({source_url})")

            for url_index, url in enumerate(source_urls, 1):
                st.markdown(
                    f"[AWS公式資料{url_index}]({url})"
                )

            if not (
                source_type == "uploaded"
                and Path(source["source"]).suffix.lower() == ".pdf"
            ):
                st.page_link(
                    source_page,
                    label="学習資料を表示",
                    icon="📄",
                    query_params=query_params,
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


def initialize_conversation_state(store):
    """永続保存されたセッションを初期化する"""

    store.ensure_initial_session()

    if "current_session_id" not in st.session_state:
        sessions = store.list_sessions()
        st.session_state.current_session_id = sessions[0]["id"]

    current_session_id = st.session_state.current_session_id

    if store.get_session(current_session_id) is None:
        current_session_id = store.ensure_initial_session()
        st.session_state.current_session_id = current_session_id

    if "messages" not in st.session_state:
        st.session_state.messages = store.load_messages(
            current_session_id
        )

    return store.get_session(current_session_id)


def create_session_callback(store):
    """ボタンのコールバックで新しい会話を選択する"""

    session_id = store.create_session()
    st.session_state.current_session_id = session_id
    st.session_state.messages = []
    st.session_state.conversation_selector = session_id


def delete_session_callback(store):
    """ボタンのコールバックで会話を削除する"""

    session_id = st.session_state.current_session_id
    session = store.get_session(session_id)

    for document in store.list_documents(session_id):
        stored_path = Path(document["stored_path"])

        if (
            stored_path.is_file()
            and not stored_path.is_relative_to(
                PROJECT_ROOT / "data" / "documents"
            )
        ):
            stored_path.unlink()

    store.delete_session(session_id)

    if session["collection_name"] != "aws_documents":
        delete_collection(
            CHROMA_DB_PATH,
            session["collection_name"],
        )

    initial_session_id = store.ensure_initial_session()
    st.session_state.current_session_id = initial_session_id
    st.session_state.messages = store.load_messages(
        initial_session_id
    )
    st.session_state.conversation_selector = initial_session_id


def rename_session_callback(store, title_key):
    """ボタンのコールバックでセッション名を更新する"""

    title = st.session_state[title_key].strip()

    if not title:
        return

    store.update_title(
        st.session_state["current_session_id"],
        title,
    )


def show_session_sidebar(store):
    """会話一覧と新規作成・削除を表示する"""

    sessions = store.list_sessions()
    session_ids = [session["id"] for session in sessions]
    session_titles = {
        session["id"]: session["title"]
        for session in sessions
    }
    current_session_id = st.session_state.current_session_id

    selected_session_id = st.selectbox(
        "会話",
        session_ids,
        index=session_ids.index(current_session_id),
        format_func=lambda session_id: session_titles[session_id],
        key="conversation_selector",
    )

    if selected_session_id != current_session_id:
        st.session_state.current_session_id = selected_session_id
        st.session_state.messages = store.load_messages(
            selected_session_id
        )
        st.rerun()

    title_key = f"session_title_{current_session_id}"
    st.text_input(
        "セッション名",
        value=session_titles[current_session_id],
        key=title_key,
    )
    st.button(
        "名前を保存",
        on_click=rename_session_callback,
        args=(store, title_key),
    )

    st.button(
        "新しいチャット",
        on_click=create_session_callback,
        args=(store,),
    )

    st.button(
        "この会話を削除",
        on_click=delete_session_callback,
        args=(store,),
    )


def show_history_usage(messages):
    """LLMとRAGの記憶上限使用状況を表示する"""

    llm_usage = get_llm_history_usage(messages)
    rag_usage = get_rag_history_usage(messages)

    st.caption("会話記憶の使用状況")
    st.caption(
        "LLM: "
        f"{llm_usage['message_count']}/{llm_usage['max_messages']}メッセージ、"
        f"{llm_usage['character_count']}/"
        f"{llm_usage['max_characters']}文字"
    )
    st.progress(
        min(
            llm_usage["character_count"]
            / llm_usage["max_characters"],
            1.0,
        )
    )
    st.caption(
        "RAG: "
        f"{rag_usage['message_count']}/{rag_usage['max_messages']}メッセージ、"
        f"{rag_usage['character_count']}/"
        f"{rag_usage['max_characters']}文字"
    )
    st.progress(
        min(
            rag_usage["character_count"]
            / rag_usage["max_characters"],
            1.0,
        )
    )

def register_initial_documents(store, session_id):
    """既存のAWS資料を初期セッションへ登録する"""

    documents_path = PROJECT_ROOT / "data" / "documents"

    for path in sorted(documents_path.rglob("*.md")):
        source = path.relative_to(documents_path).as_posix()
        content_hash = sha256(path.read_bytes()).hexdigest()
        store.add_document(
            session_id,
            source,
            path,
            content_hash,
        )


def register_document(
    store,
    session,
    filename,
    data,
    source_type="uploaded",
    source_url="",
):
    """資料を保存し、セッション専用コレクションへ登録する"""

    session_id = session["id"]
    collection_name = session["collection_name"]
    text = extract_uploaded_document(filename, data)
    session_upload_path = UPLOADS_PATH / session_id
    stored_path = session_upload_path / filename
    stored_path.parent.mkdir(parents=True, exist_ok=True)
    stored_path.write_bytes(data)
    source_path = stored_path.relative_to(PROJECT_ROOT).as_posix()

    chunks = build_uploaded_chunks(
        filename,
        text,
        session_id=session_id,
        source_type=source_type,
        source_path=source_path,
        source_url=source_url,
    )
    collection = get_collection(
        CHROMA_DB_PATH,
        collection_name,
    )
    index_documents(collection, chunks)
    delete_stale_document_chunks(
        collection,
        filename,
        [chunk["id"] for chunk in chunks],
    )
    store.add_document(
        session_id,
        filename,
        stored_path,
        sha256(data).hexdigest(),
    )


def show_document_sidebar(store, session):
    """セッション資料のアップロード・一覧・削除を表示する"""

    session_id = session["id"]
    collection_name = session["collection_name"]
    st.subheader("資料")

    uploaded_files = st.file_uploader(
        "Markdown/PDFをアップロード",
        type=["md", "pdf"],
        accept_multiple_files=True,
    )

    processed_uploads = st.session_state.setdefault(
        "processed_uploads",
        set(),
    )

    for uploaded_file in uploaded_files or []:
        filename = Path(uploaded_file.name).name
        data = uploaded_file.getvalue()
        content_hash = sha256(data).hexdigest()
        upload_key = f"{session_id}:{filename}:{content_hash}"

        if upload_key in processed_uploads:
            continue

        try:
            register_document(
                store,
                session,
                filename,
                data,
            )
            processed_uploads.add(upload_key)
            st.success(f"{filename}を登録しました。")

        except (UploadError, RAGError) as e:
            st.error(str(e))
        except Exception as e:
            logger.exception(
                "Unexpected upload error: %s: %s",
                type(e).__name__,
                str(e),
            )
            st.error(
                "資料の登録中に予期しないエラーが発生しました。\n"
                f"原因: {type(e).__name__}: {e}"
            )

    url = st.text_input("インターネットURL")

    if st.button("URLから資料を取り込む") and url:
        try:
            filename, data, source_url = fetch_url_document(url)
            upload_key = (
                f"{session_id}:{filename}:{sha256(data).hexdigest()}"
            )

            if upload_key not in processed_uploads:
                register_document(
                    store,
                    session,
                    filename,
                    data,
                    source_type="url",
                    source_url=source_url,
                )
                processed_uploads.add(upload_key)
                st.success(f"{url}を登録しました。")

        except UploadError as e:
            st.error(str(e))

    folder = st.text_input("フォルダパス")

    if st.button("フォルダ配下を取り込む") and folder:
        try:
            count = 0

            for filename, data in iter_folder_documents(folder):
                upload_key = (
                    f"{session_id}:{filename}:{sha256(data).hexdigest()}"
                )

                if upload_key in processed_uploads:
                    continue

                register_document(
                    store,
                    session,
                    filename,
                    data,
                )
                processed_uploads.add(upload_key)
                count += 1

            st.success(f"{count}件の資料を登録しました。")

        except UploadError as e:
            st.error(str(e))

    for document in store.list_documents(session_id):
        st.caption(document["filename"])
        path = Path(document["stored_path"])

        if path.is_relative_to(
            PROJECT_ROOT / "data" / "documents"
        ):
            st.caption("初期資料")
            continue

        if st.button(
            "削除",
            key=f"delete-document-{document['id']}",
        ):
            stored_path = store.delete_document(document["id"])
            collection = get_collection(
                CHROMA_DB_PATH,
                collection_name,
            )
            delete_document_from_collection(
                collection,
                document["filename"],
            )

            path = Path(stored_path)
            if path.is_file() and not path.is_relative_to(
                PROJECT_ROOT / "data" / "documents"
            ):
                path.unlink()

            st.rerun()


def main():
    check_streamlit_runtime()

    st.set_page_config(
        page_title="AWS Learning Assistant",
        page_icon="🤖",
        layout="centered",
    )

    st.title("🤖 AWS Learning Assistant")
    st.caption("Ollama + Qwen + ChromaDB")

    conversation_store = ConversationStore(
        CONVERSATIONS_DB_PATH
    )
    current_session = initialize_conversation_state(
        conversation_store
    )
    current_session_id = st.session_state.current_session_id
    register_initial_documents(
        conversation_store,
        conversation_store.ensure_initial_session(),
    )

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

        show_session_sidebar(conversation_store)
        show_history_usage(st.session_state.messages)
        show_document_sidebar(
            conversation_store,
            current_session,
        )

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
                show_sources(
                    message.get("sources", []),
                    current_session_id,
                )

    question = st.chat_input(
        "AWSについて質問してください"
    )

    if not question:
        return

    current_session_id = st.session_state.current_session_id

    if not st.session_state.messages:
        title = question.strip().replace("\n", " ")[:30]
        conversation_store.update_title(
            current_session_id,
            title or "新しいチャット",
        )

    st.session_state.messages.append({
        "role": "user",
        "content": question,
    })
    conversation_store.add_message(
        current_session_id,
        "user",
        question,
    )

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        answer = ""
        sources = []
        placeholder = st.empty()

        try:
            prompt = question
            history = st.session_state.messages[:-1]

            if use_rag:
                with st.spinner("学習資料を検索しています..."):
                    rag_query = build_contextual_query(
                        question,
                        history,
                    )
                    sources = retrieve_context(
                        rag_query,
                        collection_name=current_session[
                            "collection_name"
                        ],
                    )

                prompt = build_rag_prompt(
                    question,
                     sources,
                )

            with st.spinner("回答を生成しています..."):
                for text in stream_answer(
                    prompt,
                    history=history,
                ):
                    answer += text
                    safe_answer = sanitize_chat_markdown(
                        answer,
                        sources,
                    )
                    placeholder.markdown(safe_answer + " ▌")

            answer = sanitize_chat_markdown(answer, sources)
            placeholder.markdown(answer)

            show_sources(sources, current_session_id)

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
            })
            conversation_store.add_message(
                current_session_id,
                "assistant",
                answer,
                sources,
            )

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