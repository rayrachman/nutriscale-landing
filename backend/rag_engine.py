"""RAG Asisten AI untuk landing page Nutriscale SPPG.

Logika RAG & prompt disamakan dengan ai_agent.py di nutriscale-main (read-only: tidak menulis database).
Engine: Ollama lokal (nutriscale-3b) -> HF Inference (Qwen2.5-7B-Instruct, HF_TOKEN) -> fallback lokal.
"""

import asyncio
import json
import os
import re
from pathlib import Path

import httpx
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "data" / "nutrition.csv"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "nutriscale-3b"
HF_MODEL = "Qwen/Qwen2.5-7B-Instruct"

# Identik dengan system prompt + skema tool yang dipakai untuk fine-tuning nutriscale-3b.
SYSTEM_PROMPT = (
    "Anda adalah Asisten AI resmi Nutriscale SPPG. "
    "Jika pengguna bertanya informasi, jawab ramah dan akurat HANYA berdasarkan konteks TKPI/pedoman. "
    "Jika pengguna memerintahkan pencatatan atau input data (menu, suhu makanan, atau suhu ruang), "
    "balas HANYA dengan objek JSON valid sesuai skema tool Nutriscale tanpa teks tambahan."
)
SKEMA_TOOL = (
    "Skema JSON tool Nutriscale (balas HANYA satu objek JSON valid):\n"
    '{"tool": "simpan_siklus", "args": {"minggu": 1 atau 2, "hari": "Senin".."Jumat", '
    '"komponen": "Karbohidrat|Protein Hewani|Protein Nabati|Serat|Buah", "porsi": "kecil|besar", '
    '"nama_bahan": "<nama bahan TKPI>", "berat_kotor": <gram>}}\n'
    '{"tool": "simpan_log_suhu_makanan", "args": {"kloter": "Kloter 1", "komponen": "...", '
    '"item_menu": "...", "suhu_masak": <derajat C>, "jam_masak": "HH:MM", '
    '"suhu_ompreng": <derajat C>, "jam_ompreng": "HH:MM"}}\n'
    '{"tool": "simpan_log_suhu_ruang", "args": {"sesi": 1 atau 2, "Freezer": <derajat C>, '
    '"Chiller": <derajat C>, "Ruang Penyimpanan Kering": <derajat C>, '
    '"Ruang Penyimpanan Basah": <derajat C>}}'
)
SYSTEM = SYSTEM_PROMPT + "\n\n" + SKEMA_TOOL
TOOLS = ("simpan_siklus", "simpan_log_suhu_makanan", "simpan_log_suhu_ruang")

# Chunk pedoman mengikuti format data latih nutriscale-3b.
PEDOMAN = (
    (("suhu", "ompreng", "masak", "bahaya", "panas"),
     "[PEDOMAN] Batas aman suhu makanan matang masuk ompreng adalah minimal >= 60 °C. "
     "Di bawah 60 °C termasuk zona bahaya pangan."),
    (("suhu", "ruang", "freezer", "chiller", "kering", "basah", "gudang"),
     "[PEDOMAN] Suhu ruang penyimpanan dicek 2x sehari: Freezer <= -18 °C, Chiller 0–5 °C, "
     "Gudang Kering <= 25 °C, Gudang Basah 10–15 °C."),
    (("akg", "gizi", "kelompok", "porsi", "kalori", "protein", "serat"),
     "[PEDOMAN] Kelompok sasaran AKG di Nutriscale: Porsi Kecil (TK/PAUD & SD 1–3), "
     "Porsi Besar (SD 4–6, SMP, SMA), dan B3 (Bumil, Busui, Balita)."),
    (("laporan", "word", "cetak", "docx"),
     "[PEDOMAN] Nutriscale SPPG menghasilkan 4 laporan Word A4: Laporan Kandungan Gizi Harian, "
     "Siklus Menu 2 Minggu, Rekapitulasi Suhu Makanan, dan Diagram Suhu Ruang."),
)


def _angka(val) -> float:
    """Konversi angka format Indonesia ('435,00') ke float."""
    try:
        return float(str(val).replace(".", "").replace(",", ".").strip())
    except ValueError:
        return 0.0


class NutriscaleRAG:
    def __init__(self):
        self.df_tkpi = self._load_tkpi()

    def _load_tkpi(self) -> pd.DataFrame:
        if not CSV_PATH.exists():
            return pd.DataFrame(columns=["nama", "energi", "protein", "lemak", "karbohidrat", "bdd"])
        # CSV TKPI punya 4 baris header; kolom: nama=2, BDD=5, energi=8, protein=9, lemak=10, karbo=11
        df = pd.read_csv(CSV_PATH, sep=";", skiprows=4, header=None, encoding="utf-8", on_bad_lines="skip")
        df = df.iloc[:, [2, 8, 9, 10, 11, 5]].copy()
        df.columns = ["nama", "energi", "protein", "lemak", "karbohidrat", "bdd"]
        df = df.dropna(subset=["nama"])
        df["nama"] = df["nama"].astype(str).str.strip()
        df = df[df["nama"] != ""]
        for kol in ("energi", "protein", "lemak", "karbohidrat", "bdd"):
            df[kol] = df[kol].map(_angka)
        return df.reset_index(drop=True)

    def retrieve(self, query: str) -> str:
        q = query.lower()
        bagian = [teks for kunci, teks in PEDOMAN if any(k in q for k in kunci)]
        dilihat = set()
        if not self.df_tkpi.empty:
            for kata in re.findall(r"[A-Za-z]+", query):
                if len(kata) < 4:
                    continue
                mask = self.df_tkpi["nama"].str.contains(re.escape(kata), case=False, na=False)
                for _, row in self.df_tkpi[mask].head(2).iterrows():
                    if row["nama"] in dilihat:
                        continue
                    dilihat.add(row["nama"])
                    bagian.append(
                        f"[DATA TKPI per 100g] Bahan: {row['nama']} | Energi: {row['energi']:.1f} kkal | "
                        f"Protein: {row['protein']:.1f} g | Lemak: {row['lemak']:.1f} g | "
                        f"Karbohidrat: {row['karbohidrat']:.1f} g | BDD: {row['bdd']:.1f}%")
                    if len(bagian) >= 6:
                        return "\n".join(bagian)
        return "\n".join(bagian) if bagian else "[PEDOMAN] Tidak ditemukan referensi spesifik di database lokal."

    @staticmethod
    def _deteksi_tool(teks: str) -> bool:
        decoder = json.JSONDecoder()
        for m in re.finditer(r"\{", teks or ""):
            try:
                data, _ = decoder.raw_decode(teks, m.start())
            except ValueError:
                continue
            if isinstance(data, dict) and data.get("tool") in TOOLS:
                return True
        return False

    def _hf(self, pesan_user: str) -> str:
        token = os.getenv("HF_TOKEN", "")
        if not token:
            return ""
        from huggingface_hub import InferenceClient
        resp = InferenceClient(model=HF_MODEL, token=token).chat_completion(
            messages=[{"role": "system", "content": SYSTEM},
                      {"role": "user", "content": pesan_user}],
            temperature=0.2, max_tokens=400)
        return (resp.choices[0].message.content or "").strip()

    async def ask(self, question: str) -> dict:
        context = self.retrieve(question)
        pesan_user = f"Konteks:\n{context}\n\nPertanyaan: {question}"
        answer, engine = "", ""
        try:
            payload = {
                "model": OLLAMA_MODEL,
                "messages": [{"role": "system", "content": SYSTEM},
                             {"role": "user", "content": pesan_user}],
                "stream": False,
                "keep_alive": "30m",
                "options": {"temperature": 0.2, "num_ctx": 1024, "num_predict": 260},
            }
            async with httpx.AsyncClient(timeout=240.0) as client:
                resp = await client.post(OLLAMA_URL, json=payload)
                resp.raise_for_status()
                answer = resp.json()["message"]["content"].strip()
                engine = f"Ollama {OLLAMA_MODEL}"
        except Exception:
            pass
        if not answer:
            try:
                answer = await asyncio.to_thread(self._hf, pesan_user)
                if answer:
                    engine = f"HF {HF_MODEL}"
            except Exception:
                pass
        if not answer:
            answer = "LLM lokal/online tidak aktif — jawaban diambil langsung dari database lokal:\n\n" + context
            engine = "Lokal (offline)"
        if self._deteksi_tool(answer):
            answer = ("Perintah pencatatan data (menu & suhu) hanya tersedia di dashboard Nutriscale "
                      "(Live Demo). Di sini saya hanya bisa menjawab pertanyaan gizi & pedoman SPPG.")
        return {"answer": answer, "sources": context.splitlines(), "engine": engine}
