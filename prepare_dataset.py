import json
import random
import sqlite3
import sys
from pathlib import Path

# Gunakan database.py dari proyek utama untuk memuat 1.200+ data TKPI secara otomatis
MAIN_DIR = Path(r"D:\Rayhan\nutriscale-main")
sys.path.insert(0, str(MAIN_DIR))
import database as db  # noqa: E402

db.init_db()
bahan_list = db.semua_bahan()

OUT_PATH = Path("nutriscale_train.jsonl")

SYSTEM_PROMPT = (
    "Anda adalah Asisten AI resmi Nutriscale SPPG. "
    "Jika pengguna bertanya informasi, jawab ramah dan akurat HANYA berdasarkan konteks TKPI/pedoman. "
    "Jika pengguna memerintahkan pencatatan atau input data (menu, suhu makanan, atau suhu ruang), "
    "balas HANYA dengan objek JSON valid sesuai skema tool Nutriscale tanpa teks tambahan."
)

samples = []

# 1. Generate Q&A dari 1.200+ bahan pangan TKPI yang sudah ter-parse rapi
for b in bahan_list:
    nama = str(b["nama"]).strip()
    if not nama:
        continue

    kal = round(float(b.get("kalori") or 0), 1)
    prot = round(float(b.get("protein") or 0), 1)
    lemak = round(float(b.get("lemak") or 0), 1)
    kh = round(float(b.get("karbohidrat") or 0), 1)
    bdd = round(float(b.get("bdd") or 100), 1)

    konteks = (
        f"[DATA TKPI per 100g] Bahan: {nama} | Energi: {kal} kkal | "
        f"Protein: {prot} g | Lemak: {lemak} g | Karbohidrat: {kh} g | BDD: {bdd}%"
    )

    samples.append({
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Konteks:\n{konteks}\n\nPertanyaan: Berapa kandungan gizi 100 gram {nama}?"},
            {"role": "assistant", "content": (
                f"Berdasarkan data TKPI, dalam **100 gram {nama}** (BDD {bdd}%) terkandung:\n"
                f"- **Energi:** {kal} kkal\n"
                f"- **Protein:** {prot} g\n"
                f"- **Lemak:** {lemak} g\n"
                f"- **Karbohidrat:** {kh} g"
            )},
        ]
    })

    bersih_200 = round(200 * (bdd / 100.0), 1)
    samples.append({
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Konteks:\n{konteks}\n\nPertanyaan: Jika saya menimbang 200 g berat kotor {nama}, berapa berat bersihnya?"},
            {"role": "assistant", "content": (
                f"Dengan nilai **BDD {bdd}%**, berat bersih untuk **200 g berat kotor {nama}** adalah:\n"
                f"`200 g × ({bdd}% / 100) = {bersih_200} gram`."
            )},
        ]
    })

# 2. Generate Q&A Pedoman SPPG & Aplikasi Nutriscale
pedoman_qa = [
    (
        "[PEDOMAN] Batas aman suhu makanan matang masuk ompreng adalah minimal >= 60 °C. Di bawah 60 °C termasuk zona bahaya pangan.",
        "Berapa batas suhu aman makanan saat masuk ke ompreng di SPPG?",
        "Suhu makanan matang yang masuk ke dalam ompreng harus dijaga minimal **≥ 60 °C**. Jika berada di bawah 60 °C, makanan masuk ke zona bahaya (*danger zone*) yang berisiko menumbuhkan bakteri."
    ),
    (
        "[PEDOMAN] Suhu ruang penyimpanan dicek 2x sehari: Freezer <= -18 °C, Chiller 0–5 °C, Gudang Kering <= 25 °C, Gudang Basah 10–15 °C.",
        "Apa saja standar suhu ruang penyimpanan di SPPG?",
        "Pengecekan suhu ruang dilakukan **2 kali sehari** pada 4 titik standar:\n- **Freezer:** ≤ -18 °C\n- **Chiller:** 0–5 °C\n- **Gudang Kering:** ≤ 25 °C\n- **Gudang Basah:** 10–15 °C"
    ),
    (
        "[PEDOMAN] Nutriscale SPPG menghasilkan 4 laporan Word A4: Laporan Kandungan Gizi Harian, Siklus Menu 2 Minggu, Rekapitulasi Suhu Makanan, dan Diagram Suhu Ruang.",
        "Laporan apa saja yang bisa dicetak dari aplikasi Nutriscale SPPG?",
        "Nutriscale SPPG menyediakan **4 laporan resmi Word (.docx) ukuran A4**:\n1. Laporan Harian Kandungan Gizi Makanan\n2. Laporan Siklus Menu 2 Minggu\n3. Laporan Harian Rekapitulasi Suhu Makanan\n4. Diagram Pencatatan Suhu Ruang"
    ),
    (
        "[PEDOMAN] Kelompok sasaran AKG di Nutriscale: Porsi Kecil (TK/PAUD & SD 1–3), Porsi Besar (SD 4–6, SMP, SMA), dan B3 (Bumil, Busui, Balita).",
        "Bagaimana pembagian kelompok porsi di Nutriscale?",
        "Nutriscale membagi standar AKG ke dalam tiga kelompok sasaran: **Porsi Kecil** (TK/PAUD & SD kelas 1–3), **Porsi Besar** (SD kelas 4–6, SMP, & SMA), serta **B3** (Ibu Hamil, Ibu Menyusui, & Balita)."
    ),
    (
        "[PEDOMAN] Tidak ditemukan referensi spesifik di database lokal.",
        "Siapa presiden pertama Indonesia?",
        "Maaf, informasi tersebut tidak tersedia dalam basis data gizi TKPI maupun pedoman operasional Nutriscale SPPG."
    ),
]

for _ in range(40):
    for k, q, a in pedoman_qa:
        samples.append({
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Konteks:\n{k}\n\nPertanyaan: {q}"},
                {"role": "assistant", "content": a},
            ]
        })

# 3. Generate Data Latih Tool Calling (Input Otomatis ke Database)
hari_list = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat"]
komponen_list = ["Karbohidrat", "Protein Hewani", "Protein Nabati", "Serat", "Buah"]
porsi_map = [("porsi kecil", "kecil"), ("porsi besar", "besar")]

sample_bahan = random.sample(bahan_list, min(250, len(bahan_list)))

# A. Tool: simpan_siklus (Input Menu Otomatis)
for b in sample_bahan:
    nama = str(b["nama"]).strip()
    hari = random.choice(hari_list)
    minggu = random.choice([1, 2])
    komp = random.choice(komponen_list)
    p_teks, p_kode = random.choice(porsi_map)
    gram = random.choice([50, 75, 100, 120, 150])

    user_cmd = random.choice([
        f"Masukkan {gram} gram {nama} untuk komponen {komp} hari {hari} minggu {minggu} {p_teks}.",
        f"Tolong tambahkan {nama} {gram}g ke jadwal {hari} minggu ke-{minggu} ({p_teks}) bagian {komp}.",
        f"Isi menu {hari} minggu {minggu} {p_teks}: {komp} pakai {nama} sebanyak {gram} gram.",
    ])

    tool_json = json.dumps({
        "tool": "simpan_siklus",
        "args": {
            "minggu": minggu,
            "hari": hari,
            "komponen": komp,
            "porsi": p_kode,
            "nama_bahan": nama,
            "berat_kotor": gram,
        }
    }, ensure_ascii=False)

    samples.append({
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_cmd},
            {"role": "assistant", "content": tool_json},
        ]
    })

# B. Tool: simpan_log_suhu_makanan (Catat Suhu Masak & Ompreng)
for _ in range(120):
    kloter = f"Kloter {random.randint(1, 3)}"
    komp = random.choice(komponen_list)
    menu_cth = random.choice(["Nasi putih", "Ayam goreng", "Tempe orek", "Sayur bayam", "Pisang ambon"])
    s_masak = random.randint(80, 95)
    s_omp = random.randint(62, 75)
    j_masak = f"0{random.randint(5, 7)}:30"
    j_omp = f"0{random.randint(7, 8)}:15"

    user_cmd = (
        f"Catat suhu {kloter} komponen {komp} ({menu_cth}): "
        f"suhu masak {s_masak} derajat jam {j_masak}, suhu ompreng {s_omp} derajat jam {j_omp}."
    )
    tool_json = json.dumps({
        "tool": "simpan_log_suhu_makanan",
        "args": {
            "kloter": kloter,
            "komponen": komp,
            "item_menu": menu_cth,
            "suhu_masak": s_masak,
            "jam_masak": j_masak,
            "suhu_ompreng": s_omp,
            "jam_ompreng": j_omp,
        }
    }, ensure_ascii=False)

    samples.append({
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_cmd},
            {"role": "assistant", "content": tool_json},
        ]
    })

# C. Tool: simpan_log_suhu_ruang (Catat Suhu Ruang 4 Titik)
for _ in range(120):
    sesi = random.choice([1, 2])
    fz = random.randint(-22, -18)
    ch = random.randint(1, 4)
    gk = random.randint(21, 25)
    gb = random.randint(11, 14)

    user_cmd = (
        f"Simpan pengecekan suhu ruang Cek {sesi}: "
        f"Freezer {fz} derajat, Chiller {ch} derajat, Gudang Kering {gk} derajat, Gudang Basah {gb} derajat."
    )
    tool_json = json.dumps({
        "tool": "simpan_log_suhu_ruang",
        "args": {
            "sesi": sesi,
            "Freezer": fz,
            "Chiller": ch,
            "Ruang Penyimpanan Kering": gk,
            "Ruang Penyimpanan Basah": gb,
        }
    }, ensure_ascii=False)

    samples.append({
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_cmd},
            {"role": "assistant", "content": tool_json},
        ]
    })


random.shuffle(samples)
with OUT_PATH.open("w", encoding="utf-8") as f:
    for item in samples:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

print(f"Selesai! {len(bahan_list)} bahan TKPI diproses menjadi {len(samples)} data latih di {OUT_PATH}")
