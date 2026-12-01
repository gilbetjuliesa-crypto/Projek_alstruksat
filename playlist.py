"""Algoritma pemilihan lagu berdasarkan relevansi dan durasi."""
import streamlit as st
import re
import unicodedata
from collections import deque

from dataclasses import dataclass
from services.gemini_api import (nilai_kandidat_ai, nama_playlist_default,)

from services.youtube_api import cari_lagu_youtube

def _normalisasi(teks):
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(char for char in teks if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", teks.lower()).strip()

def saring_lagu(daftar_lagu, kata_kunci="", target_menit=None):
    if not daftar_lagu:
        return []

    kata = [
        x
        for x in _normalisasi(kata_kunci).split()
        if x not in {"the", "and", "feat", "ft", "official", "music", "lagu",}]

    if not kata:
        return list(daftar_lagu)
    hasil = []

    for lagu in daftar_lagu:
        teks = _normalisasi(f"{lagu.get('judul', '')} " f"{lagu.get('artis', '')}")
        if all(item in teks for item in kata):
            hasil.append(lagu)

    return hasil

KATA_REMIX = {
    "remix",
    "lofi",
    "lo fi",
    "slowed",
    "reverb",
    "sped up",
    "nightcore",
    "mashup",
    "bootleg",
    "edit",
    "rework",
}

KATA_COVER = {
    "cover",
    "karaoke",
    "instrumental",
    "acoustic cover",
    "piano cover",
    "guitar cover",
    "live cover",
}

KATA_TIDAK_DIUTAMAKAN = {
    "full album",
    "compilation",
    "playlist",
    "nonstop",
    "1 hour",
    "1 hour loop",
    "extended version",
}

def _mengandung_kata(teks, daftar_kata):
    teks_normal = _normalisasi(teks)
    return any(_normalisasi(kata) in teks_normal for kata in daftar_kata)
        
def _skor_keaslian(lagu, kata_kunci=""):
    judul = str(lagu.get("judul", ""))
    artis = str(lagu.get("artis", ""))

    judul_normal = _normalisasi(judul)
    artis_normal = _normalisasi(artis)

    skor = 0

    """PRIORITAS ARTIS ASLI"""
    if "topic" in artis_normal:
        skor += 12
    if "official" in judul_normal:
        skor += 5

    bagian_judul = re.split(r"\s[-–—|:]\s", judul, maxsplit=1)
    if len(bagian_judul) > 1:
        nama_di_judul = _normalisasi(bagian_judul[0])
        nama_channel = artis_normal.replace(" topic", "").strip()

        if (
            nama_di_judul
            and nama_channel
            and (
                nama_di_judul in nama_channel
                or nama_channel in nama_di_judul
            )
        ):
            skor += 15
        elif nama_di_judul and nama_channel:
            skor -= 8

    """PENALTI REMIX DAN COVER"""
    if _mengandung_kata(judul, KATA_REMIX):
        skor -= 20
    if _mengandung_kata(judul, KATA_COVER):
        skor -= 25
    if _mengandung_kata(judul, KATA_TIDAK_DIUTAMAKAN):
        skor -= 40

    """KECOCOKAN KATA KUNCI"""
    kata = _normalisasi(kata_kunci)
    if kata:
        kata_artis = _normalisasi(artis)
        kata_judul = _normalisasi(judul)

        if kata in kata_artis:
            skor += 15
        elif kata in kata_judul:
            skor += 10
        else:
            skor -= 15

    return skor


def _skor_kualitas(lagu, kata_kunci=""):
    try:
        skor_ai = float(lagu.get("skor_ai", 0))
        skor_relevansi = float(lagu.get("skor_relevansi", 0))
    except (TypeError, ValueError):
        return -100

    # AI menjadi faktor utama.
    kualitas = (skor_ai * 10 + skor_relevansi * 0.5)

    # Tambahkan penilaian keaslian.
    kualitas += _skor_keaslian(lagu, kata_kunci)

    return kualitas

@dataclass(frozen=True)
class KandidatGreedy:
    """Record kandidat internal; menggantikan dictionary sementara."""
    lagu: dict
    durasi: int
    skor_ai: float
    skor_relevansi: float
    kualitas: float
    identitas: str


def pilih_lagu(daftar_lagu, target_menit, kata_kunci=""):
    if not daftar_lagu or target_menit <= 0:
        return []

    target_detik = int(float(target_menit) * 60)

    if target_detik <= 0:
        return []

    kandidat = deque()
    id_terlihat = set()
    judul_terlihat = set()

    """VALIDASI DAN PENYARINGAN KANDIDAT"""
    for lagu in daftar_lagu:
        try:
            durasi = int(lagu.get("durasi_detik", 0))
            skor_ai = float(lagu.get("skor_ai", 0))
            skor_relevansi = float(lagu.get("skor_relevansi", 0))
        except (TypeError, ValueError):
            continue

        identitas = str(lagu.get("id") or lagu.get("tautan") or "").strip()
        judul = _normalisasi(lagu.get("judul", ""))
        artis = _normalisasi(lagu.get("artis", ""))
        identitas_judul = (judul,artis)

        if (
            durasi <= 0
            or durasi > target_detik
            or skor_ai < 0
            or not identitas
            or identitas in id_terlihat
            or identitas_judul in judul_terlihat
        ):
            continue

        id_terlihat.add(identitas)
        judul_terlihat.add(identitas_judul)

        kualitas = _skor_kualitas(lagu,kata_kunci)

        kandidat.append(
            KandidatGreedy(
                lagu=lagu,
                durasi=durasi,
                skor_ai=skor_ai,
                skor_relevansi=skor_relevansi,
                kualitas=kualitas,
                identitas=identitas,
            )
        )

    if not kandidat:
        return []


    """URUTKAN BERDASARKAN KUALITAS"""
    kandidat_terurut = tuple(
        sorted(
            kandidat,
            key=lambda item: (item.kualitas, item.durasi),
            reverse=True,
        )
    )
        
    """ALGORITMA GREEDY"""
    playlist = []
    total = 0
    terpilih = set()
    while total < target_detik:
        sisa = target_detik - total
        pilihan = tuple(
            item
            for item in kandidat_terurut
            if item.durasi <= sisa and item.identitas not in terpilih
        )

        if not pilihan:
            break

        def nilai_pilihan(item):
            kualitas = item.kualitas
            tingkat_kesesuaian = (item.durasi / sisa)
            bonus_durasi = (tingkat_kesesuaian * 8)

            return (kualitas + bonus_durasi, kualitas, item.durasi,)

        terbaik = max(pilihan, key=nilai_pilihan,)
        playlist.append(terbaik.lagu)
        total += terbaik.durasi
        terpilih.add(terbaik.identitas)

    return playlist


"""TOTAL DURASI"""
def total_durasi(playlist):
    return sum(int(lagu.get("durasi_detik", 0)) for lagu in playlist)

"""FORMAT DURASI"""
def format_durasi(detik):
    detik = max(0,int(detik))
    jam, sisa = divmod(detik,3600)
    menit, detik = divmod(sisa,60)
    
    if jam:
        return f"{jam}:{menit:02d}:{detik:02d}"
    return f"{menit}:{detik:02d}"

"""RINGKASAN TARGET VS DURASI PLAYLIST"""
def tampilkan_ringkasan(playlist, target_menit):
    total = total_durasi(playlist)
    a, b, c = st.columns(3)
    a.metric("Target Durasi", f"{target_menit} Menit")
    b.metric("Durasi playlist", format_durasi(total))
    c.metric("Jumlah Lagu", len(playlist))

@dataclass
class HasilPlaylist:
    playlist: list
    nama: str
    alasan: str
    ai_aktif: bool
    pesan_ai: str

class GagalSusun(Exception):
    def __init__(self, pesan, level="error"):
        super().__init__(pesan)
        self.level = level


def susun_playlist(negara, genre, kata_kunci, kegiatan, target_menit, profil_riwayat=None):
    kandidat, pesan = cari_lagu_youtube(
        negara=negara,
        genre=genre,
        kata_kunci=kata_kunci,
        kegiatan=kegiatan,
        target_menit=target_menit,
    )

    if pesan:
        level = (
            "error"
            if "API" in pesan or "timeout" in pesan.lower()
            else "warning"
        )
        raise GagalSusun(pesan, level)
    if not kandidat:
        raise GagalSusun("YouTube belum menemukan kandidat lagu.", "warning",)

    kandidat_ai, nama, alasan, pesan_ai = nilai_kandidat_ai(
        kandidat=kandidat,
        negara=negara,
        genre=genre,
        kata_kunci=kata_kunci,
        kegiatan=kegiatan,
        target_menit=target_menit,
        profil_riwayat=profil_riwayat,
    )

    gemini_gagal = bool(pesan_ai) and (
        pesan_ai.startswith("Penilaian Gemini gagal")
        or pesan_ai.startswith("GEMINI_API_KEY")
    )

    if gemini_gagal:
        playlist = pilih_lagu(kandidat, target_menit, kata_kunci)
        if not playlist:
            raise GagalSusun(
                "Lagu ditemukan, tetapi belum dapat disusun menjadi playlist.",
                "warning",
            )
        return HasilPlaylist(
            playlist=playlist,
            nama=nama_playlist_default(kegiatan),
            alasan=(
                "Playlist disusun dari hasil pencarian YouTube dan "
                "algoritma Greedy tanpa penilaian AI."
            ),
            ai_aktif=False,
            pesan_ai=pesan_ai,
        )

    if pesan_ai:
        raise GagalSusun(pesan_ai, "error",)
    if not kandidat_ai:
        raise GagalSusun("Tidak ada lagu yang memenuhi penilaian Gemini.", "warning",)

    playlist = pilih_lagu(kandidat_ai, target_menit,)
    if not playlist:
        raise GagalSusun(
            "Lagu relevan ditemukan, tetapi belum dapat "
            "disusun menjadi playlist.",
            "warning",
        )

    return HasilPlaylist(
        playlist=playlist,
        nama=nama or nama_playlist_default(kegiatan),
        alasan=alasan or "Lagu dipilih berdasarkan preferensi pengguna.",
        ai_aktif=True,
        pesan_ai="",
    )