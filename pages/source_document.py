import sys
from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from backend.rag.documents import (
    load_documents,
    parse_front_matter,
    DocumentMetadataError,
)
from backend.rag.markdown import sanitize_chat_markdown
from backend.rag.source_document import (
    resolve_source_document,
    resolve_uploaded_document,
    SourceDocumentError,
)


DOCUMENTS_DIRECTORY = PROJECT_ROOT / "data" / "documents"
UPLOADS_DIRECTORY = PROJECT_ROOT / "data" / "uploads"


def main():
    st.set_page_config(
        page_title="学習資料",
        page_icon="📄",
        layout="centered",
    )

    source = st.query_params.get("source", "")
    session_id = st.query_params.get("session_id", "")

    try:
        if session_id:
            source_path = resolve_uploaded_document(
                UPLOADS_DIRECTORY,
                session_id,
                source,
            )
        else:
            source_path = resolve_source_document(
                DOCUMENTS_DIRECTORY,
                source,
            )
    except SourceDocumentError as e:
        st.error(str(e))
        st.stop()

    try:
        text = source_path.read_text(encoding="utf-8")
        content, _ = parse_front_matter(text, source)
        documents = load_documents(DOCUMENTS_DIRECTORY)
    except (OSError, DocumentMetadataError) as e:
        st.error(f"学習資料を読み込めませんでした: {e}")
        st.stop()

    st.title("📄 学習資料")
    st.caption(source)
    st.markdown(
        sanitize_chat_markdown(content, documents)
    )


if __name__ == "__main__":
    main()
