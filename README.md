# 🥗 Nutriscale SPPG — Landing Page & Asisten AI Gizi

[![Live Space](https://shields.io🤗%20Hugging%20Face-Live%20App-FFD21E?style=for-the-badge)](https://huggingface.co)
[![Streamlit App](https://shields.io)](https://streamlit.app)
[![Python](https://shields.io)](https://python.org)
[![FastAPI](https://shields.io)](https://tiangolo.com)

**Nutriscale SPPG** adalah platform landing page interaktif dan asisten AI berbasis *Retrieval-Augmented Generation* (RAG) untuk mendukung operasional **Satuan Pelayanan Pemenuhan Gizi (SPPG)**. Proyek ini menggabungkan antarmuka web modern dengan *backend* FastAPI untuk menjawab pertanyaan seputar kandungan gizi pangan Indonesia (TKPI) dan standar keamanan suhu makanan secara akurat.

---

## ✨ Fitur Utama

- **Landing Page Interaktif:** Menampilkan alur kerja validasi gizi, kapabilitas sistem, dan simulasi standar keamanan pangan SPPG dengan desain modern dan responsif.
- **Asisten AI Gizi (Hybrid RAG):** Menjawab pertanyaan konsultasi gizi dan pedoman keamanan suhu secara *real-time* berdasarkan **1.300+ data Tabel Komposisi Pangan Indonesia (TKPI)** (`data/nutrition.csv`).
- **Arsitektur Inference Multi-Tier:**
  1. **Local SLM:** Ollama (`nutriscale-3b` hasil *fine-tuning* QLoRA) untuk eksekusi lokal.
  2. **Cloud Inference:** Hugging Face Inference Providers (`Qwen/Qwen2.5-7B-Instruct`) untuk *deployment* publik.
  3. **Deterministic Fallback:** Pencarian langsung berbasis data lokal jika API sedang tidak tersedia.
- **Read-Only Guardrails:** Chatbot di landing page difokuskan untuk tanya-jawab edukasi dan validasi gizi, sementara pencatatan transaksi menu dan log suhu harian diarahkan langsung ke [Dashboard Streamlit Nutriscale](https://streamlit.app).

---

## 🏗️ Struktur Proyek

```text
nutriscale-landing/
├── backend/                  # Server FastAPI & logika Hybrid RAG (/api/chat)
├── frontend/                 # Halaman web statis (HTML, CSS, JS, dan aset visual)
├── data/
│   └── nutrition.csv         # Basis data 1.300+ bahan pangan TKPI
├── prepare_dataset.py        # Skrip pra-pemrosesan dataset pelatihan SLM
├── colab_retrain_nutriscale.ipynb  # Notebook fine-tuning QLoRA (Qwen2.5-3B)
├── nutriscale_train.jsonl    # Dataset format instruksi untuk fine-tuning
├── Dockerfile                # Konfigurasi container untuk Hugging Face Spaces
└── requirements.txt          # Daftar dependensi Python
```

---

## 🚀 Menjalankan Secara Lokal

1. **Clone repositori ini:**
   ```bash
   git clone https://github.com
   cd nutriscale-landing
   ```

2. **Instal dependensi Python:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Konfigurasi Environment Variable (Opsional untuk Cloud Inference):**
   Buat file `.env` atau atur variabel lingkungan:
   ```bash
   export HF_TOKEN="hf_token_anda_disini"
   ```

4. **Jalankan server FastAPI:**
   ```bash
   uvicorn backend.main:app --reload
   ```
   Buka browser dan akses **`http://127.0.0.1:8000`** (halaman *frontend* dan API berjalan pada satu *origin*).

---

## 🐳 Deployment (Hugging Face Spaces — Docker)

Proyek ini sudah dikonfigurasi untuk berjalan penuh (Frontend + Backend FastAPI) menggunakan **Docker SDK** di Hugging Face Spaces:

1. Buat Space baru di [Hugging Face Spaces](https://huggingface.co) dengan memilih **SDK: Docker**.
2. Hubungkan dan *push* repositori ini ke remote Space Anda.
3. Masuk ke menu **Settings → Variables and secrets**, lalu tambahkan *secret* baru bernama **`HF_TOKEN`** dengan izin *Inference Providers*.
4. Space akan otomatis membangun *image* dari `Dockerfile` dan menjalankan aplikasi pada port `7860`.

*(Alternatif: Dapat juga di-deploy di **Render** dengan perintah start `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`).*

---

## 👨‍💻 Pengembang

**Moch Rayhan Aulia Rachman**  
- **Live Demo (Space):** [huggingface.co/spaces/rayrachman/nutriscale-landing](https://huggingface.co)
- **Aplikasi Utama (Streamlit):** [nutriscale.streamlit.app](https://streamlit.app)
- **GitHub:** [@rayrachman](https://github.com)
