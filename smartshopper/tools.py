import os
from dotenv import load_dotenv
from pymongo import MongoClient
from sentence_transformers import SentenceTransformer
from litellm import completion

load_dotenv()

# model embedding
embedding_model = SentenceTransformer("sentence-transformers/all-mpnet-base-v2")

# konek ke mongodb atlas
client = MongoClient(os.environ["MONGO_CONNECTION_STRING"])
db = client["depato_store"]
product_collection = db["products"]
common_info_collection = db["common_info"]


def recommend_products(query: str) -> str:
    """Cari dan rekomendasikan produk dari katalog toko berdasarkan kebutuhan user.
    Pakai tool ini kalau user nanya soal produk, barang, baju, atau minta rekomendasi belanja."""
    # ubah query user jadi embedding
    query_embedding = embedding_model.encode(query).tolist()

    # vector search ke collection products
    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": 100,
                "limit": 5,
            }
        },
        {
            "$project": {
                "_id": 0,
                "meta": 1,
            }
        },
    ]
    results = list(product_collection.aggregate(pipeline))

    if len(results) == 0:
        return "Tidak ada produk yang cocok ditemukan."

    # format hasilnya jadi teks 
    output = ""
    for r in results:
        meta = r["meta"]
        output += f"- {meta['title']} (kategori: {meta['category']}, harga: {meta['price']})\n"
    return output


def answer_common_info(query: str) -> str:
    """Jawab pertanyaan umum seputar toko seperti pengiriman, cara pembelian, pembayaran, dan refund.
    Pakai tool ini kalau user nanya soal proses belanja, bukan soal produk."""
    # ubah query user jadi embedding
    query_embedding = embedding_model.encode(query).tolist()

    # vector search ke collection common_info
    pipeline = [
        {
            "$vectorSearch": {
                "index": "common_info_index",
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": 50,
                "limit": 3,
            }
        },
        {
            "$project": {
                "_id": 0,
                "content": 1,
            }
        },
    ]
    results = list(common_info_collection.aggregate(pipeline))

    # gabungin dokumen hasil retrieve jadi satu konteks
    context = ""
    for r in results:
        context += r["content"] + "\n"

    # generation: kasih konteks ke groq 
    prompt = f"""Kamu asisten toko online. Jawab pertanyaan user berdasarkan informasi di bawah.
Kalau informasinya tidak ada, bilang infonya belum tersedia.

Informasi:
{context}

Pertanyaan: {query}
Jawaban:"""

    response = completion(
        model="groq/llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content
