# Nutriscale SPPG — Landing Page & Asisten AI Gizi

[Live Space](https://huggingface.co/spaces/rayrachman/nutriscale-landing) · [Streamlit App](https://nutriscale.streamlit.app) · [Model GGUF](https://huggingface.co/rayrachman/nutriscale-sppg-3b-gguf)

**Nutriscale SPPG** adalah landing page interaktif dan asisten AI berbasis *Retrieval-Augmented Generation* (RAG) untuk mendukung operasional **Satuan Pelayanan Pemenuhan Gizi (SPPG)**. Landing page berjalan statis, sementara chatbot AI berbasis FastAPI (opsional) menjawab pertanyaan kandungan gizi pangan Indonesia (TKPI) dan standar keamanan suhu makanan secara akurat.

---

## Fitur Utama

- **Landing Page Interaktif (statis):** Menampilkan alur kerja validasi gizi, kapabilitas sistem, dan simulasi standar keamanan pangan SPPG dengan desain modern dan responsif.
- **Asisten AI Gizi (Hybrid RAG):**
  - Menjawab pertanyaan gizi dan pedoman keamanan suhu berdasarkan **1.166 bahan pangan TKPI** (`data/nutrition.csv`) + pedoman suhu/AKG SPPG.
  - Arsitektur inference multi-tier:
    1. **Local SLM:** Ollama `nutriscale-3b` (hasil *fine-tuning* QLoRA `Qwen2.5-3B-Instruct`, tersedia di [rayrachman/nutriscale-sppg-3b-gguf](https://huggingface.co/rayrachman/nutriscale-sppg-3b-gguf)).
    2. **Cloud Inference:** Hugging Face Inference Providers (`Qwen/Qwen2.5-7B-Instruct`) via `HF_TOKEN`.
    3. **Fallback lokal:** pencarian langsung konteks TKPI/pedoman jika LLM tidak tersedia.
- **Read-Only Guardrails:** Chatbot landing hanya tanya-jawab edukasi; perintah pencatatan menu/suhu diarahkan ke [Dashboard Streamlit Nutriscale](https://nutriscale.streamlit.app). Jika landing dihosting statis tanpa backend, tombol chat otomatis mengarahkan pengunjung ke dashboard.
- **Dashboard Terpisah:** Aplikasi operasional (siklus menu, log suhu, laporan Word A4, widget AI mengambang dengan pratinjau JSON + konfirmasi simpan) ada di repositori [rayrachman/nutriscale](https://github.com/rayrachman/nutriscale).

---

## Struktur Proyek

```text
nutriscale-landing/
├── frontend/                       # Situs statis siap deploy (HF Spaces Static SDK)
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   ├── assets/logo_nutriscale.png
│   └── README.md                   # README Space (frontmatter sdk: static)
├── backend/                        # FastAPI opsional & logika Hybrid RAG (/api/chat)
│   ├── main.py
│   ├── rag_engine.py
│   └── __init__.py
├── data/
│   └── nutrition.csv               # Basis data 1.166 bahan pangan TKPI
├── prepare_dataset.py              # Skrip pembuatan dataset pelatihan SLM
├── colab_retrain_nutriscale.ipynb  # Notebook fine-tuning QLoRA + ekspor GGUF (Google Colab)
├── nutriscale_train.jsonl          # Dataset instruksi hasil pelatihan (Q&A + tool calling)
├── requirements.txt                # Dependensi Python backend
├── Dockerfile                      # Opsional (Render/Docker/Cloud Run)
└── README.md
```

---

## Deployment Landing Page (Hugging Face Spaces — Static SDK, gratis)

Landing page tidak membutuhkan Docker; cukup **SDK: Static**:

1. Buat Space baru di [Hugging Face Spaces](https://huggingface.co/new-space): nama mis. `nutriscale-landing`, **SDK: Static**, CPU free, Public.
2. Push isi folder `frontend/` ke repositori Space (frontmatter `sdk: static` sudah ada di `frontend/README.md`):
   ```bash
   cd frontend
   git init
   git add .
   git commit -m "Nutriscale SPPG landing page"
   git remote add space https://huggingface.co/spaces/rayrachman/nutriscale-landing
   git push space main
   ```
   Alternatif: upload `index.html`, `style.css`, `app.js`, `assets/logo_nutriscale.png`, dan `README.md` lewat tab **Files** pada Space.
3. Situs tersedia di `https://rayrachman-nutriscale-landing.hf.space`.

---

## Mengaktifkan Chat AI Live di Landing (Opsional)

Landing statis tidak dapat menjalankan FastAPI. Untuk mengaktifkan chat AI:

1. Deploy backend ke **Render Free Web Service** (dari repositori ini):
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - Environment variable: `HF_TOKEN` (token Hugging Face dengan izin *Inference Providers*).
2. Isi meta berikut di `frontend/index.html`, lalu push ulang ke Space:
   ```html
   <meta name="nutriscale-api" content="https://<url-backend-render>" />
   ```
3. Tanpa langkah ini, tombol chat di landing akan menampilkan tautan ke dashboard Streamlit.

---

## Menjalankan Secara Lokal (Frontend + Backend satu origin)

1. **Clone repositori:**
   ```bash
   git clone https://github.com/rayrachman/nutriscale-landing
   cd nutriscale-landing
   ```

2. **Instal dependensi Python:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Konfigurasi environment variable (opsional, untuk cloud inference):**
   ```bash
   export HF_TOKEN="hf_token_anda_disini"   # PowerShell: $env:HF_TOKEN="..."
   ```

4. **Jalankan server FastAPI:**
   ```bash
   uvicorn backend.main:app --reload
   ```
   Buka **`http://127.0.0.1:8000`** — landing page dan `/api/chat` berjalan pada satu origin.
   (Opsional: jalankan Ollama dengan model `nutriscale-3b` agar inference berjalan lokal tanpa token.)

---

## Pelatihan Ulang Model (Opsional)

Model `nutriscale-3b` adalah hasil *fine-tuning* QLoRA `Qwen2.5-3B-Instruct` pada dataset instruksi TKPI + pedoman + tool calling. Notebook `colab_retrain_nutriscale.ipynb` berisi alur lengkap: instalasi Unsloth, augmentasi dataset, training, evaluasi cepat, dan ekspor GGUF ke Hugging Face.

---

## Pengembang

**Moch Rayhan Aulia Rachman**
- **Live Landing (Space):** [huggingface.co/spaces/rayrachman/nutriscale-landing](https://huggingface.co/spaces/rayrachman/nutriscale-landing)
- **Aplikasi Utama (Streamlit):** [nutriscale.streamlit.app](https://nutriscale.streamlit.app)
- **Model (GGUF):** [huggingface.co/rayrachman/nutriscale-sppg-3b-gguf](https://huggingface.co/rayrachman/nutriscale-sppg-3b-gguf)
- **GitHub:** [@rayrachman](https://github.com/rayrachman)
