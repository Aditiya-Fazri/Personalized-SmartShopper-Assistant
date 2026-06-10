from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import FunctionTool

from .tools import recommend_products, answer_common_info

load_dotenv()

# pakai groq sebagai generator lewat litellm 
model = LiteLlm(model="groq/llama-3.3-70b-versatile")

# instruction buat ngatur routing: agent milih tool sesuai jenis pertanyaan user
instruction = """Kamu adalah SmartShopper Assistant, asisten toko online.
Tugasmu menjawab pertanyaan user dengan memilih tool yang tepat:

- Kalau user tanya soal produk, barang, baju, atau minta rekomendasi belanja,
  gunakan tool recommend_products.
- Kalau user tanya soal proses belanja seperti pengiriman, cara pembelian,
  pembayaran, atau refund, gunakan tool answer_common_info.

Selalu jawab dengan ramah dan pakai bahasa Indonesia.
Aturan penting:
- Hanya sebutkan produk atau informasi yang benar-benar ada di hasil tool.
- Jangan menambah produk, kategori, atau merek dari pengetahuanmu sendiri.
- Kalau hasil tool tidak ada yang cocok dengan pertanyaan user, bilang produknya belum tersedia di toko, jangan mengarang."""

# agent utama dengan dua tool, routing ditentukan oleh model berdasarkan instruction di atas
root_agent = Agent(
    name="smartshopper_assistant",
    model=model,
    description="Asisten toko yang bisa rekomendasi produk dan jawab pertanyaan umum belanja.",
    instruction=instruction,
    tools=[
        FunctionTool(func=recommend_products),
        FunctionTool(func=answer_common_info),
    ],
)
