# Personalized SmartShopper Assistant

AI Agent toko online yang bisa:
1. **Rekomendasi produk** dari katalog (vector search ke MongoDB Atlas)
2. **Jawab pertanyaan umum** seputar belanja (pengiriman, pembelian, pembayaran, refund) pakai RAG

Agentnya otomatis memilih tool yang tepat (routing) sesuai jenis pertanyaan user.
Dibangun pakai **Google ADK** + **Groq** (lewat LiteLLM) + **MongoDB Atlas**.

## Yang Perlu Disiapin

1. **Python 3.12** (atau 3.10-3.12)
2. **Akun MongoDB Atlas**
3. **Groq API key**

## Cara Setup

### 1. Buat virtual environment + install

```powershell
python -m venv venv
venv\Scripts\Activate
pip install -r requirements.txt
```

### 2. Buat file `.env`

Masukan GROQ API key dan MONGO CONNECTION STRING di file `.env`.

```
GROQ_API_KEY=gsk_xxxxxxxxxxxx
MONGO_CONNECTION_STRING=mongodb+srv://user:password@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
```

### 3. Masukan data ke MongoDB Atlas

Semua data disimpan di database `depato_store`. Jalankan dua script ini:

```powershell
python store_products.py
python store_common_info.py
```

- `store_products.py` -> baca `data/datasets.pkl`, isi collection `products`.
- `store_common_info.py` -> baca `data/common_info.json`, isi collection `common_info`.

Dua-duanya menyimpan tiap dokumen dengan field `content`, `meta`, dan `embedding`.

### 4. Buat Index di Atlas

Buka MongoDB Atlas -> cluster -> Atlas Search -> Create Search Index -> JSON Editor, terus pakai definisi di bawah ini.

**`vector_index`** — digunakan untuk mencari produk (vector search), collection `products`:

```json
{
  "fields": [
    { "type": "vector", "path": "embedding", "numDimensions": 768, "similarity": "cosine" }
  ]
}
```

**`common_info_index`** — digunakan untuk mencari FAQ (vector search), collection `common_info`:

```json
{
  "fields": [
    { "type": "vector", "path": "embedding", "numDimensions": 768, "similarity": "cosine" }
  ]
}
```

**`search_index`** — index full-text (keyword) untuk produk, collection `products`:

```json
{
  "mappings": {
    "dynamic": true
  }
}
```

Tunggu sampai status tiap index menjadi **Active**.

### 5. Jalankan agent

```powershell
adk web
```

Buka link yang muncul di browser, pilih agent `smartshopper`, lalu coba chat atau tanyakan mengenai product atau pertanyaan seputar belanja.

## Analisis Kebutuhan

Awalnya agent ini hanya dapat merekomendasikan produk. Padahal user juga sering menanyakan hal lain di luar produk, seperti lama pengiriman, cara pembayaran, atau cara refund, dan itu tidak bisa dijawab dengan tool rekomendasi produk.

Dari situ, agentnya ditambahkan satu tool lagi untuk menjawab pertanyaan umum (common information), dan juga agar dapat memilih sendiri tool mana yang dipakai sesuai jenis pertanyaan.

Aturan memilih toolnya (routing):
- Pertanyaan soal barang atau produk diarahkan ke `recommend_products`. Contoh: "rekomendasiin tas kulit", "ada baju hawaii?".
- Pertanyaan soal proses atau aturan belanja diarahkan ke `answer_common_info`. Contoh: "berapa lama pengiriman?", "bagaimana cara refund?".

Aturan ini ditulis di deskripsi tiap tool dan di aturan utama agent, jadi modelnya yang memutuskan sendiri mau pakai tool yang mana berdasarkan jenis pertanyaan.

## Strategi Penyimpanan

Data common info disimpan ke MongoDB Atlas pakai script `store_common_info.py`. Disimpan di database `depato_store` (sama kayak produk) tapi di collection terpisah, `common_info`, biar tidak bercampur dengan data produk.

Tiap dokumen yang disimpan bentuknya:
- `content`: teks asli FAQnya.
- `meta`: kategori info (pengiriman, pembelian, pembayaran, atau refund).
- `embedding`: bentuk angka (vektor 768 dimensi) dari `content`.

Embeddingnya dibuat pakai model `all-mpnet-base-v2`.

Embedding disimpan bareng teksnya agar saat mencari tinggal membandingkan vektornya, tidak perlu dihitung ulang. Sebelum data dimasukan, collectionnya dikosongkan terlebih dahulu menggunakan `delete_many` agar datanya tidak ganda apabila scriptnya dijalankan lebih dari sekali.

Data produk disimpan dengan cara yang sama lewat `store_products.py`, bedanya datanya dibaca dari file `.pkl` dan masuk ke collection `products`.

## Strategi RAG

Tool `answer_common_info` pakai RAG (Retrieval Augmented Generation) buat jawab pertanyaan umum. Alurnya dua tahap:

1. Retrieval: pertanyaan user diubah jadi embedding, terus dicari (vector search) ke collection `common_info` buat ngambil 3 dokumen yang paling relevan. Hasilnya digabung jadi satu konteks.
2. Generation: konteks tadi dimasukin ke prompt, terus dikirim ke Groq (llama-3.3-70b) buat nyusun jawaban akhirnya.

Tujuannya biar jawaban agent ngambil dari data yang udah disimpan, bukan dari pengetahuan modelnya sendiri. Biar gak halusinasi, promptnya dikasih aturan buat bilang "informasi belum tersedia" kalau konteksnya emang gak ada jawabannya. Aturan yang sama juga ditambahin di instruction agent biar model gak nambah produk atau info di luar hasil tool.
