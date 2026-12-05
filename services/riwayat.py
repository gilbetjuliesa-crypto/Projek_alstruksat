from collections import Counter, deque
from datetime import datetime, timezone
import json
import threading
from pathlib import Path

FILE_RIWAYAT = Path(__file__).resolve().parents[1] / "riwayat.json"
_LOCK = threading.Lock()
BATAS_RIWAYAT = 500
MIN_DETIK_DIDENGARKAN = 30

def _baca():
    try:
        data = json.loads(FILE_RIWAYAT.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}

def _tulis(data):
    sementara = FILE_RIWAYAT.with_suffix(".tmp")
    sementara.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    sementara.replace(FILE_RIWAYAT)

def catat_pemutaran(username, event):
    if not username or not isinstance(event, dict):
        return False
    try:
        detik = max(0, int(event.get("watched_seconds", 0)))
    except (TypeError, ValueError):
        return False
    if detik < MIN_DETIK_DIDENGARKAN:
        return False

    video_id = str(event.get("id", "")).strip()
    if not video_id:
        return False

    with _LOCK:
        data = _baca()
        sesi = data.setdefault(username.lower(), [])
        sesi.append({
            "id": video_id,
            "judul": str(event.get("title", "Tanpa judul"))[:200],
            "artis": str(event.get("artist", "Tidak diketahui"))[:150],
            "genre": str(event.get("genre", "Tidak diketahui"))[:80],
            "detik_didengarkan": detik,
            "selesai": bool(event.get("completed", False)),
            "waktu": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
        data[username.lower()] = sesi[-BATAS_RIWAYAT:]
        _tulis(data)
    return True

def ambil_riwayat(username, batas=100):
    if not username:
        return tuple()
    data = _baca()
    return tuple(data.get(username.lower(), ())[-batas:])

def buat_profil(username):
    riwayat = ambil_riwayat(username)
    genre = Counter(item.get("genre", "Tidak diketahui") for item in riwayat)
    artis = Counter(item.get("artis", "Tidak diketahui") for item in riwayat)
    lagu = Counter(item.get("id", "") for item in riwayat)
    terbaru = deque(riwayat, maxlen=10)
    return {
        "jumlah_sesi": len(riwayat),
        "genre_teratas": genre.most_common(5),
        "artis_teratas": artis.most_common(5),
        "lagu_sering_diputar": lagu.most_common(5),
        "riwayat_terbaru": tuple(terbaru),
    }

def hapus_riwayat(username):
    if not username:
        return
    with _LOCK:
        data = _baca()
        data.pop(username.lower(), None)
        _tulis(data)
