"""Halaman 1: Temukan & Dengarkan."""

import streamlit as st

from config import KEGIATAN, kosongkan_playlist, simpan_playlist
from playlist import tampilkan_ringkasan, GagalSusun, susun_playlist
from services.youtube_api import DAFTAR_GENRE, NAMA_NEGARA


def _indeks(pilihan, nilai):
    return pilihan.index(nilai) if nilai in pilihan else 0


def _form_pencarian():
    """Menampilkan form; mengembalikan None jika belum disubmit."""
    daftar_negara = NAMA_NEGARA

    with st.form("form_pencarian"):
        col1, col2 = st.columns(2)

        with col1:
            negara = st.selectbox(
                "Wilayah pencarian",
                daftar_negara,
                index=_indeks(daftar_negara, st.session_state.negara),
            )
            genre = st.selectbox(
                "Genre musik", ["Semua genre"] + list(DAFTAR_GENRE)
            )
            kata_kunci = st.text_input(
                "Kata kunci lagu / artis (opsional)",
                placeholder="Contoh: pop Indonesia, Coldplay, NIKI",
            )

        with col2:
            kegiatan = st.selectbox(
                "Jenis kegiatan",
                KEGIATAN,
                index=_indeks(KEGIATAN, st.session_state.kegiatan),
            )
            target_menit = st.number_input(
                "Target durasi playlist (menit)",
                min_value=5,
                max_value=600,
                value=int(st.session_state.target_menit),
                step=5,
            )

        kirim = st.form_submit_button(
            "🔎 Cari dan Buat Playlist",
            type="primary",
            use_container_width=True,
        )

    if not kirim:
        return None
    return negara, genre, kata_kunci, kegiatan, target_menit


def _proses_pencarian(negara, genre, kata_kunci, kegiatan, target_menit):
    try:
        with st.spinner(f"Mencari video musik dari wilayah {negara}..."):
            hasil = susun_playlist(
                negara, genre, kata_kunci, kegiatan, target_menit
            )
    except GagalSusun as exc:
        (st.error if exc.level == "error" else st.warning)(str(exc))
        return

    simpan_playlist(hasil, negara, kegiatan, target_menit)
    st.rerun()


def _tampilkan_playlist_saya():
    playlist = st.session_state.playlist

    st.header("🎶 Playlist Saya")

    if not playlist:
        st.info(
            "Belum ada playlist. Isi pengaturan pencarian di atas, "
            "lalu tekan tombol Cari dan Buat Playlist."
        )
        return

    st.subheader(f"🎧 {st.session_state.nama_playlist}")
    st.caption(
        f"Kegiatan: {st.session_state.kegiatan} · "
        f"Wilayah pencarian: {st.session_state.negara}"
    )

    tampilkan_ringkasan(playlist, st.session_state.target_menit)
    st.write(st.session_state.alasan_ai)

    if st.session_state.ai_aktif:
        st.success("Urutan playlist telah disarankan oleh Gemini AI.")
    elif st.session_state.pesan_ai:
        st.caption(f"AI tidak digunakan: {st.session_state.pesan_ai}")

def tampil():
    st.header("🎧 Temukan & Dengarkan")
    st.subheader("🔎 Cari dan Buat Playlist")
    st.info(
        "Pilih wilayah pencarian, genre, jenis kegiatan, dan durasi. "
        "Playlist Saya akan muncul langsung di halaman ini setelah dibuat."
    )

    input_pengguna = _form_pencarian()
    if input_pengguna:
        _proses_pencarian(*input_pengguna)

    st.divider()
    _tampilkan_playlist_saya()
