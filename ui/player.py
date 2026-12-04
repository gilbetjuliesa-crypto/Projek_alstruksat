from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

_COMPONENT = components.declare_component(
    "music_playlist_youtube_player",
    path=str(Path(__file__).with_name("youtube_player")),
)

def tampilkan_player(playlist):
    st.subheader("🎵 Pemutar Musik")

    if not playlist:
        st.info("Buat playlist terlebih dahulu.")
        return

    lagu_valid = tuple(
        {
            "id": str(lagu.get("id", "")),
            "title": str(lagu.get("judul", "Tanpa judul")),
            "artist": str(lagu.get("artis", "Tidak diketahui")),
            "genre": str(lagu.get("genre", "Tidak diketahui")),
        }
        for lagu in playlist
        if lagu.get("id")
    )

    if not lagu_valid:
        st.warning("Video tidak memiliki ID YouTube yang valid.")
        return

    labels = tuple(f"{indeks + 1}. {lagu['title']} — {lagu['artist']}"for indeks, lagu in enumerate(lagu_valid))

    mulai = st.selectbox("Mulai dari lagu",range(len(labels)),format_func=lambda indeks: labels[indeks],key="lagu_diputar",)

    event = _COMPONENT(tracks=lagu_valid,start_index=mulai,key="youtube_player_component",default=None,)

    if isinstance(event, dict):
        event_id = event.get("event_id")
        if event_id and event_id != st.session_state.get("last_player_event_id"):
            st.session_state.last_player_event_id = event_id

            from services.riwayat import catat_pemutaran

            if catat_pemutaran(st.session_state.get("username", ""),event,):
                st.toast(f"Riwayat tersimpan: {event.get('title', 'Lagu')}",icon="🎧",)