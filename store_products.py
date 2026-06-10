import os
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient
from sentence_transformers import SentenceTransformer

load_dotenv()

# model embedding
model = SentenceTransformer("sentence-transformers/all-mpnet-base-v2")

# baca dataset produk dari file pkl
df = pd.read_pickle("data/datasets.pkl")

# konek ke mongodb atlas
client = MongoClient(os.environ["MONGO_CONNECTION_STRING"])
db = client["depato_store"]
collection = db["products"]

collection.delete_many({})

# buat dokumen + embedding
documents = []
for index, row in df.iterrows():
    # description bentuknya list yang distringify
    descriptions = row["description"].strip("[]").strip("''")
    content = f"{row['title']}\n {descriptions}"
    embedding = model.encode(content).tolist()
    doc = {
        "content": content,
        "meta": {
            "asin": row["asin"],
            "title": row["title"],
            "brand": row["brand"],
            "price": row["price"],
            "gender": row["gender"],
            "material": row["material"],
            "category": row["category"],
        },
        "embedding": embedding,
    }
    documents.append(doc)

# simpan semua dokumen ke collection products
collection.insert_many(documents)
print(f"{len(documents)} dokumen produk berhasil disimpan ke collection 'products'.")
