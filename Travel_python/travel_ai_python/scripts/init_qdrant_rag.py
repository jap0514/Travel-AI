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
JSON_PATH = Path(__file__).resolve().parent / "data" / "travel_knowledge2.json"

# 初始化
model = SentenceTransformer(EMBEDDING_MODEL)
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
# Collection 重建（带 sparse_vectors 配置）
# ============================================================

def recreate_collection(name: str, vectors_config: VectorParams):
    """删除旧 collection 并重建，支持 sparse vectors"""
    try:
        client.delete_collection(collection_name=name)
        print(f"  [删除] {name}")
    except Exception:
        pass

    client.create_collection(
        collection_name=name,
        vectors_config=vectors_config,
        sparse_vectors_config={
            "text": SparseVectorParams(index=SparseIndexParams(on_disk=False))
        }
    )
    print(f"  [创建] {name} (dense + sparse)")


print("重建 Qdrant Collections（支持混合检索）...")
collections = {
    "classic_routes": VectorParams(size=384, distance=Distance.COSINE),
    "attractions": VectorParams(size=384, distance=Distance.COSINE),
    "user_plans": VectorParams(size=384, distance=Distance.COSINE),
}
for name, params in collections.items():
    recreate_collection(name, params)


# ============================================================
# 数据导入（dense + sparse vector）
# ============================================================

with open(JSON_PATH, "r", encoding="utf-8") as f:
    items = json.load(f)


def insert_items(collection_name: str, items_list: list):
    sparse_vectors = build_sparse_vectors(items_list)
    points = []
    for item in items_list:
        text = item["embedding_text"]
        dense_vector = model.encode(text).tolist()
        sparse = sparse_vectors.get(item["id"])

        payload = dict(item)
        payload["content"] = text

        # vector 传入 dict，同时包含 dense 和 sparse vectors
        vec = {"": dense_vector}
        if sparse and sparse.indices:
            vec["text"] = SparseVector(indices=sparse.indices, values=sparse.values)

        points.append(PointStruct(
            id=item["id"],
            vector=vec,
            payload=payload
        ))

    if points:
        client.upsert(collection_name=collection_name, points=points)
        print(f"  [导入] {collection_name}: {len(points)} 条")


classic = [i for i in items if i["type"] == "route"]
attractions = [i for i in items if i["type"] == "attraction"]
user_plans = [i for i in items if i["type"] == "user_plan"]

insert_items("classic_routes", classic)
insert_items("attractions", attractions)
insert_items("user_plans", user_plans)

print("\n✅ Qdrant RAG 知识库初始化完成（支持混合检索 BM25）")
