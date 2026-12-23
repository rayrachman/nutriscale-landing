---
title: Nutriscale SPPG
emoji: 🥗
colorFrom: pink
colorTo: red
sdk: docker
pinned: false
---

# Nutriscale SPPG — Landing Page & Asisten AI

Landing page + chatbot RAG gizi/pedoman SPPG (FastAPI + HTML/CSS/JS statis).

## Menjalankan lokal
```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload
```
Buka http://127.0.0.1:8000

## Asisten AI
- Engine: Ollama lokal (`nutriscale-3b`) → Hugging Face Inference (`Qwen/Qwen2.5-7B-Instruct`) → fallback lokal.
- RAG: 1.300+ data TKPI (`data/nutrition.csv`) + pedoman suhu/AKG SPPG; prompt & format konteks sama dengan model fine-tune.
- Landing hanya tanya-jawab (read-only). Perintah pencatatan menu/suhu diarahkan ke dashboard Streamlit.

## Deploy (Hugging Face Spaces — Docker)
1. Buat Space baru (SDK: Docker) di huggingface.co/new-space.
2. Upload isi folder ini (atau push ke repo Space).
3. Settings → Variables and secrets → tambah secret `HF_TOKEN` (token HF dengan akses Inference Providers).
4. Space otomatis build dengan `Dockerfile` dan berjalan di port 7860.

Alternatif: Render Free Web Service dengan start command
`uvicorn backend.main:app --host 0.0.0.0 --port $PORT`.
