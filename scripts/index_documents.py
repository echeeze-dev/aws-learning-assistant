import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.rag.documents import (
    load_documents,
    split_documents
)

from backend.rag.vector_store import (
    get_collection,
    index_documents
)


def main():
    documents_path = ROOT / "data" / "documents"
    database_path = ROOT / "data" / "chroma"

    documents = load_documents(documents_path)
    chunks = split_documents(documents)

    if not chunks:
        print("登録対象のMarkdownがありません。")
        return

    collection = get_collection(database_path)

    count = index_documents(collection, chunks)

    print(f"登録処理完了: {count}チャンク")
    print(f"DB内の件数: {collection.count()}")


if __name__ == "__main__":
    main()