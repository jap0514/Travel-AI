# -*- coding: utf-8 -*-
"""
导入广东景点chunks到Qdrant向量数据库
"""
import json
import os
import sys
from pathlib import Path

PYTHON_ROOT = Path(__file__).resolve().parents[1]
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct, SparseVector, SparseIndexParams, SparseVectorParams
from app.rag.sparse import build_document_sparse_vector

# ---------- 配置 ----------
QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
EMBEDDING_MODEL = os.getenv("RAG_EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
JSON_PATH = Path(__file__).resolve().parent / "data" / "attractions_chunks.json"
COLLECTION_NAME = "attractions"

# 初始化
print("加载Embedding模型...")
model = SentenceTransformer(EMBEDDING_MODEL)
print(f"模型: {EMBEDDING_MODEL}")

print("连接Qdrant...")
client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)


def build_sparse_vectors(items: list) -> dict:
    """为所有文档计算 BM25 sparse vectors"""
    corpus_texts = [
        item.get("embedding_text", "")
        for item in items
        if item.get("embedding_text")
    ]
    return {
        item["id"]: build_document_sparse_vector(
            item.get("embedding_text", ""),
            corpus_texts,
        )
        for item in items
    }


# ============================================================
# 读取并转换数据
# ============================================================

print(f"读取数据: {JSON_PATH}")
with open(JSON_PATH, "r", encoding="utf-8") as f:
    chunks = json.load(f)

print(f"共 {len(chunks)} 个chunks")

# 转换为Qdrant需要的格式
items = []
for i, chunk in enumerate(chunks):
    title = chunk.get("title", "")
    city = chunk.get("city", "")
    content = chunk.get("content", "")

    # 生成唯一ID
    item_id = f"{title}_{chunk.get('chunk_index', 0)}"

    # embedding_text 用于生成向量（加入城市和标题作为上下文）
    embedding_text = f"{city} {title} {content}"

    items.append({
        "id": item_id,
        "title": title,
        "city": city,
        "chunk_index": chunk.get("chunk_index", 0),
        "content": content,
        "embedding_text": embedding_text,
        "source_url": chunk.get("source_url", "")
    })

print(f"转换完成: {len(items)} 条")


# ============================================================
# 重建Collection
# ============================================================

print(f"\n重建 Collection: {COLLECTION_NAME}")
try:
    client.delete_collection(collection_name=COLLECTION_NAME)
    print(f"  [删除] {COLLECTION_NAME}")
except Exception:
    pass

vectors_config = VectorParams(size=384, distance=Distance.COSINE)
client.create_collection(
    collection_name=COLLECTION_NAME,
    vectors_config=vectors_config,
    sparse_vectors_config={
        "text": SparseVectorParams(index=SparseIndexParams(on_disk=False))
    }
)
print(f"  [创建] {COLLECTION_NAME} (dense + sparse)")


# ============================================================
# 导入数据
# ============================================================

print("\n计算 Sparse Vectors (BM25)...")
sparse_vectors = build_sparse_vectors(items)

print("生成 Dense Vectors 并导入...")
points = []
for item in items:
    text = item["embedding_text"]
    dense_vector = model.encode(text).tolist()
    sparse = sparse_vectors.get(item["id"])

    payload = {
        "title": item["title"],
        "city": item["city"],
        "chunk_index": item["chunk_index"],
        "content": item["content"],
        "source_url": item["source_url"]
    }

    vec = {"": dense_vector}
    if sparse and sparse.indices:
        vec["text"] = SparseVector(indices=sparse.indices, values=sparse.values)

    points.append(PointStruct(
        id=item["id"],
        vector=vec,
        payload=payload
    ))

client.upsert(collection_name=COLLECTION_NAME, points=points)
print(f"  [导入] {COLLECTION_NAME}: {len(points)} 条")

print("\n✅ 广东景点数据导入完成！")
