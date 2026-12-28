import json
from pathlib import Path

import chromadb
import ollama

from backend.rag.documents import normalize_source_urls


EMBEDDING_MODEL = "embeddinggemma"
COLLECTION_NAME = "aws_documents"


def get_collection(
    db_path: Path,
    collection_name=COLLECTION_NAME,
):
    """ChromaDBのコレクションを取得する"""

    client = chromadb.PersistentClient(
        path=str(db_path)
    )

    return client.get_or_create_collection(
        name=collection_name
    )


def delete_collection(
    db_path: Path,
    collection_name=COLLECTION_NAME,
):
    """ChromaDBのコレクションを削除する"""

    client = chromadb.PersistentClient(
        path=str(db_path)
    )

    try:
        client.delete_collection(name=collection_name)
    except ValueError:
        return


def delete_document_from_collection(collection, source):
    """資料名に一致するチャンクを削除する"""

    collection.delete(where={"source": source})


def delete_stale_document_chunks(
    collection,
    source,
    active_ids,
):
    """新しいチャンク以外の旧チャンクを削除する"""

    existing = collection.get(where={"source": source})
    stale_ids = [
        chunk_id
        for chunk_id in existing.get("ids", [])
        if chunk_id not in active_ids
    ]

    if stale_ids:
        collection.delete(ids=stale_ids)


def create_embeddings(texts):
    """Ollamaで文章をベクトル化する"""

    response = ollama.embed(
        model=EMBEDDING_MODEL,
        input=texts
    )

    return response["embeddings"]


def index_documents(collection, chunks):
    """文章とベクトルをChromaDBへ登録する"""

    if not chunks:
        return 0

    batch_size = 8

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]

        texts = [chunk["content"] for chunk in batch]
        embeddings = create_embeddings(texts)

        collection.upsert(
            ids=[chunk["id"] for chunk in batch],
            documents=texts,
            embeddings=embeddings,
            metadatas=[
                {
                    "source": chunk["source"],
                    "source_type": chunk.get(
                        "source_type",
                        "document",
                    ),
                    "source_path": chunk.get("source_path", ""),
                    "source_url": chunk.get("source_url", ""),
                    "session_id": chunk.get("session_id", ""),
                    "source_urls": json.dumps(
                        chunk.get("official_urls", []),
                        ensure_ascii=False,
                    ),
                    "source_last_verified": chunk.get(
                        "last_verified",
                        "",
                    ),
                }
                for chunk in batch
            ]
        )

    return len(chunks)


def search_documents(collection, question, n_results=3):
    """質問に関連する文章を検索する"""

    if collection.count() == 0:
        return []

    embedding = create_embeddings([question])[0]

    results = collection.query(
        query_embeddings=[embedding],
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    documents = []

    for content, metadata, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        metadata = metadata or {}
        last_verified = metadata.get("source_last_verified")
        documents.append({
            "content": content,
            "source": metadata.get("source", ""),
            "source_type": metadata.get("source_type", "document"),
            "source_path": metadata.get("source_path", ""),
            "source_url": metadata.get("source_url", ""),
            "session_id": metadata.get("session_id", ""),
            "source_urls": normalize_source_urls(
                metadata.get("source_urls", [])
            ),
            "source_last_verified": (
                str(last_verified) if last_verified is not None else ""
            ),
            "distance": distance,
        })

    return documents