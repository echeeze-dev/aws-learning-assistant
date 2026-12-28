import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.rag.vector_store import (
    get_collection,
    search_documents
)


def main():
    database_path = ROOT / "data" / "chroma"

    collection = get_collection(database_path)

    question = "Amazon BedrockのKnowledge Basesとは？"

    print("質問:", question)
    print()

    results = search_documents(
        collection,
        question,
        n_results=3
    )

    if not results:
        print("検索結果がありません。")
        return

    for index, result in enumerate(results, 1):
        print(f"--- 検索結果 {index} ---")
        print("参照元:", result["source"])
        for url in result["source_urls"]:
            print("公式URL:", url)
        print("距離:", result["distance"])
        print(result["content"])
        print()


if __name__ == "__main__":
    main()