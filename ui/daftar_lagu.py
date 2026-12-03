"""Daftar lagu dengan kontrol yang cukup lebar untuk semua tombol."""
import streamlit as st

from playlist import format_durasi


def _geser(playlist, indeks, arah):
    tujuan = indeks + arah
    if 0 <= tujuan < len(playlist):
        playlist[indeks], playlist[tujuan] = playlist[tujuan], playlist[indeks]
        st.rerun()


def tampilkan_lagu(playlist):
    if not playlist:
        st.info("Playlist masih kosong.")
        return

    st.caption(f"{len(playlist)} lagu dalam playlist")

    for indeks, lagu in enumerate(playlist):
        with st.container(border=True):
            nomor, gambar, info, durasi, aksi = st.columns(
                [0.45, 0.75, 4.8, 0.85, 2.8],
                vertical_alignment="center",
                gap="small",
            )

            nomor.markdown(f"**{indeks + 1:02d}**")

            with gambar:
                if lagu.get("gambar"):
                    st.image(lagu["gambar"], width=54)
                else:
                    st.markdown("🎵")

            with info:
                st.markdown(f"**{lagu.get('judul', 'Tanpa judul')}**")
                st.caption(
                    f"{lagu.get('artis', 'Tidak diketahui')} · "
                    f"{lagu.get('negara_pencarian', '')}"
                )
                tautan = lagu.get("tautan", "")
                if tautan:
                    st.markdown(f"[Buka di YouTube]({tautan})")
                if "skor_ai" in lagu:
                    st.caption(f"✨ Penilaian Gemini AI: {lagu['skor_ai']}/10")
                    if lagu.get("alasan_ai"):
                        st.caption(f"Alasan: {lagu['alasan_ai']}")

            durasi.markdown(f"**{format_durasi(lagu.get('durasi_detik', 0))}**")

            with aksi:
                naik, turun, hapus = st.columns(3, gap="small")

                if naik.button(
                    "↑ Naik",
                    key=f"naik_{indeks}",
                    help="Pindahkan lagu ke atas",
                    disabled=indeks == 0,
                    use_container_width=True,
                ):
                    _geser(playlist, indeks, -1)

                if turun.button(
                    "↓ Turun",
                    key=f"turun_{indeks}",
                    help="Pindahkan lagu ke bawah",
                    disabled=indeks == len(playlist) - 1,
                    use_container_width=True,
                ):
                    _geser(playlist, indeks, 1)

                if hapus.button("✕ Hapus",key=f"hapus_{indeks}",help="Hapus lagu dari playlist",use_container_width=True,):
                    playlist.pop(indeks)
                    st.rerun()