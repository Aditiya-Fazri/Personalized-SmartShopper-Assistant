import os
import json
from dotenv import load_dotenv
from pymongo import MongoClient
from sentence_transformers import SentenceTransformer

load_dotenv()

# model embedding
model = SentenceTransformer("sentence-transformers/all-mpnet-base-v2")

# baca dataset common info dari file json
with open("data/common_info.json", encoding="utf-8") as f:
    common_info = json.load(f)

# konek ke mongodb atlas
client = MongoClient(os.environ["MONGO_CONNECTION_STRING"])
db = client["depato_store"]
collection = db["common_info"]

collection.delete_many({})

# buat dokumen + embedding-nya
documents = []
for item in common_info:
    embedding = model.encode(item["content"]).tolist()
    doc = {
        "content": item["content"],
        "meta": {"category": item["category"]},
        "embedding": embedding,
    }
    documents.append(doc)

# simpan semua dokumen ke collection common_info
collection.insert_many(documents)
print(f"{len(documents)} dokumen common info berhasil disimpan ke collection 'common_info'.")
