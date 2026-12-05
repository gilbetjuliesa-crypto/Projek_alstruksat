import os
import json
import re
import time
import random
import requests
import streamlit as st

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip().removeprefix("models/")

MODEL_CADANGAN = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.1-flash-lite").strip().removeprefix("models/")

BASE_URL = ("https://generativelanguage.googleapis.com/v1beta/models/")

SESSION = requests.Session()
TIMEOUT = (5, 60)

BATAS_KANDIDAT = 50
UKURAN_BATCH = 15

SKOR_MINIMUM = 6
MAKS_PERBAIKAN_PENILAIAN = 1

MAKS_PERCOBAAN = 3

STATUS_RETRY = {408, 429, 500, 502, 503, 504}

STATUS_FALLBACK = {408, 500, 502, 503, 504}

class GeminiSementaraError(RuntimeError):
    """Gangguan sementara yang memungkinkan fallback."""

def ambil_api_key():
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")

        if key:
            return str(key).strip()

    except Exception:
        pass

    return os.getenv("GEMINI_API_KEY", "").strip()

def nama_playlist_default(kegiatan):
    nama = (
        ("Fokus & Produktivitas", "Deep Focus"),
        ("Santai & Relaksasi", "Slow Moments"),
        ("Olahraga & Energi", "Power in Motion"),
        ("Perjalanan & Berkendara", "On The Way"),
        ("Hiburan & Gaming", "Game On"),
        ("Sosial & Perayaan", "Good Times"),
        ("Kreativitas", "Creative Flow"),
        ("Suasana & Mood", "Mood Collection"),
    )

    for kunci, nilai in nama:
        if kunci == kegiatan:
            return nilai

    return "My Music Playlist"

def siapkan_kandidat(kandidat):
    daftar = []

    for lagu in kandidat:
        daftar.append({
            "id": str(lagu.get("id", "")),
            "judul": str(lagu.get("judul", "")),
            "artis": str(lagu.get("artis", "")),
            "durasi_detik": int(
                lagu.get("durasi_detik", 0)
            ),
            "negara_channel": str(
                lagu.get("negara_channel", "")
            ),
            "skor_relevansi_youtube": int(
                lagu.get("skor_relevansi", 0)
            ),
        })

    return daftar

def buat_prompt(kandidat,negara,genre,kata_kunci,kegiatan,target_menit,id_yang_hilang=None,profil_riwayat=None,):
    daftar = siapkan_kandidat(kandidat)

    konteks = {
        "wilayah": negara,
        "genre": genre,
        "kata_kunci": kata_kunci or "Tidak ditentukan",
        "kegiatan": kegiatan,
        "target_durasi_menit": target_menit,
    }

    tambahan = ""
    konteks_riwayat = profil_riwayat or {}

    if id_yang_hilang:
        tambahan = f"""
PERHATIAN:
Penilaian sebelumnya belum lengkap.

Kamu WAJIB menilai ID berikut:
{json.dumps(id_yang_hilang, ensure_ascii=False)}

Jangan menghilangkan ID tersebut.
"""

    return f"""
Kamu adalah kurator musik profesional untuk aplikasi
Music PlaylistPas.

TUGAS UTAMA:
Menilai kecocokan setiap kandidat lagu dengan preferensi
pengguna secara objektif.

PREFERENSI PENGGUNA:
{json.dumps(konteks, ensure_ascii=False)}

RIWAYAT MENDENGARKAN PENGGUNA (data aktual dari pemutar):
{json.dumps(konteks_riwayat, ensure_ascii=False, default=str)}
Gunakan genre dan artis yang sering didengarkan sebagai sinyal personalisasi.
Jangan menyimpulkan preferensi dari satu sesi saja. Jika riwayat kosong, abaikan bagian ini.

DAFTAR KANDIDAT:
{json.dumps(daftar, ensure_ascii=False)}

KRITERIA PENILAIAN:

1. KESESUAIAN KEGIATAN (30%)
Perhatikan apakah lagu masuk akal untuk kegiatan pengguna.

2. KESESUAIAN GENRE (25%)
Perhatikan genre musik berdasarkan judul dan identitas artis
yang dapat dikenali. Jangan mengarang informasi.

3. KESESUAIAN KATA KUNCI (25%)
Jika pengguna memasukkan nama artis atau judul lagu,
periksa kecocokan secara serius.

Jika tidak ada kata kunci, nilai aspek ini secara netral.

4. KESESUAIAN WILAYAH (10%)
Perhatikan keterkaitan lagu dan artis dengan wilayah pilihan.
Negara channel hanya petunjuk, bukan bukti asal artis.

5. KUALITAS VIDEO (10%)
Utamakan lagu individual, official audio, atau official
music video.

Hindari video yang jelas berupa kompilasi, playlist,
karaoke, atau konten yang bukan lagu individual.

ATURAN SKOR:

9-10 = Sangat sesuai
7-8 = Sesuai
6 = Cukup sesuai
4-5 = Kurang sesuai
0-3 = Tidak sesuai

ATURAN PENTING:

- Nilai SEMUA kandidat yang diberikan.
- Setiap ID harus muncul tepat satu kali.
- Jangan membuat ID baru.
- Jangan mengubah ID, judul, atau artis.
- Jangan menilai hanya berdasarkan kemunculan kata tertentu.
- Jangan menganggap semua lagu cocok hanya karena populer.
- Jangan mengarang informasi tentang lagu.
- Jangan menilai tempo atau energi seolah-olah kamu
  sudah mendengarkan audionya.
- Target durasi akan diatur oleh algoritma Greedy.
- Jangan memilih jumlah lagu.
- Jangan membuat kandidat lagu baru.

{tambahan}

BALAS HANYA DALAM FORMAT JSON:

{{
    "nama_playlist": "Nama playlist yang menarik",
    "alasan": "Penjelasan singkat mengenai konsep playlist",
    "penilaian": [
        {{
            "id": "ID_VIDEO",
            "skor": 8,
            "alasan": "Alasan singkat penilaian"
        }}
    ]
}}
"""

def buat_url(model):
    return (f"{BASE_URL}{model}:generateContent")

def kirim_ke_satu_model(prompt,api_key,model):
    url = buat_url(model)

    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
    }

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
            "maxOutputTokens": 8192,
        },
    }

    error_terakhir = None

    for percobaan in range(MAKS_PERCOBAAN):

        try:
            response = SESSION.post(url,headers=headers,json=payload,timeout=TIMEOUT,)

            status = response.status_code

            if status in STATUS_RETRY:
                detail = response.text[:500]
                error_terakhir = (f"HTTP {status}: {detail}")

                if percobaan < MAKS_PERCOBAAN - 1:
                    retry_after = response.headers.get("Retry-After")

                    try:
                        waktu_tunggu = float(retry_after)
                    except (ValueError, TypeError):
                        waktu_tunggu = 2 ** (percobaan + 1)
                    waktu_tunggu = min(waktu_tunggu,10)
                    waktu_tunggu += random.uniform(0.2, 0.8)
                    time.sleep(waktu_tunggu)
                    continue

                if status == 429:
                    raise RuntimeError(f"Gemini HTTP 429: {detail}")
                if status in STATUS_FALLBACK:
                    raise GeminiSementaraError(error_terakhir)
                raise RuntimeError(error_terakhir)

            if not response.ok:
                raise RuntimeError(
                    f"Gemini HTTP {status}: "
                    f"{response.text[:500]}"
                )

            data = response.json()
            candidates = data.get("candidates",[])

            if not candidates:
                feedback = data.get("promptFeedback",{})
                block_reason = feedback.get("blockReason","Tidak diketahui")
                raise RuntimeError("Gemini tidak memberikan hasil. "f"Alasan: {block_reason}")

            parts = (candidates[0].get("content", {}).get("parts", []))
            teks = "".join(bagian.get("text", "")for bagian in parts).strip()

            if not teks:
                raise RuntimeError("Respons Gemini kosong.")

            teks = re.sub(r"^```(?:json)?\s*|\s*```$","",teks,flags=re.IGNORECASE,).strip()
            hasil = json.loads(teks)

            if not isinstance(hasil, dict):
                raise ValueError("Format JSON Gemini bukan objek.")
            return hasil

        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
        ) as exc:

            error_terakhir = str(exc)

            if percobaan == MAKS_PERCOBAAN - 1:
                raise GeminiSementaraError(
                    f"Gangguan koneksi pada {model}: "
                    f"{error_terakhir}"
                ) from exc

        except requests.exceptions.RequestException as exc:
            raise RuntimeError(f"Gagal menghubungi Gemini: {exc}") from exc

        except (ValueError, KeyError, IndexError) as exc:
            raise RuntimeError(f"Respons Gemini tidak valid: {exc}") from exc

        if percobaan < MAKS_PERCOBAAN - 1:
            waktu_tunggu = (2 ** (percobaan + 1)) + random.uniform(0.2, 0.8)
            time.sleep(waktu_tunggu)

    raise GeminiSementaraError(f"Model {model} gagal: {error_terakhir}")

def kirim_ke_gemini(prompt, api_key):
    try:
        return kirim_ke_satu_model(prompt=prompt,api_key=api_key,model=MODEL,)
    except GeminiSementaraError as error_utama:

        if MODEL_CADANGAN == MODEL:
            raise RuntimeError(
                f"Model utama gagal: {error_utama}. "
                "Model cadangan sama dengan model utama."
            ) from error_utama

        try:
            hasil = kirim_ke_satu_model(prompt=prompt,api_key=api_key,model=MODEL_CADANGAN,)
            return hasil

        except Exception as error_cadangan:
            raise RuntimeError(
                "Model Gemini utama dan cadangan gagal.\n"
                f"Model utama ({MODEL}): {error_utama}\n"
                f"Model cadangan ({MODEL_CADANGAN}): "
                f"{error_cadangan}"
            ) from error_cadangan