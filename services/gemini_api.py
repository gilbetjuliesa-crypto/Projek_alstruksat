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