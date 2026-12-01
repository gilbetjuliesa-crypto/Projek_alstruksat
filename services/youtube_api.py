
import os
import re
import unicodedata
import requests
import streamlit as st

BASE_URL = "https://www.googleapis.com/youtube/v3"
SESSION = requests.Session()


BATAS_HASIL_PENCARIAN = 50
MIN_KANDIDAT_TAMBAHAN = 15

MIN_DURASI = 60
MAX_DURASI = 600


DAFTAR_NEGARA = (
    ("Indonesia", "ID"),
    ("Amerika Serikat", "US"),
    ("Inggris", "GB"),
    ("Jepang", "JP"),
    ("Korea Selatan", "KR"),
    ("India", "IN"),
    ("Brasil", "BR"),
    ("Prancis", "FR"),
    ("Jerman", "DE"),
    ("Australia", "AU"),
    ("Kanada", "CA"),
    ("Italia", "IT"),
    ("Spanyol", "ES"),
    ("Thailand", "TH"),
    ("Malaysia", "MY"),
    ("Singapura", "SG"),
    ("Filipina", "PH"),
    ("Meksiko", "MX"),
    ("Turki", "TR"),
    ("Nigeria", "NG"),
)


BAHASA_NEGARA = (
    ("Indonesia", "id"),
    ("Jepang", "ja"),
    ("Korea Selatan", "ko"),
    ("India", "hi"),
    ("Brasil", "pt"),
    ("Prancis", "fr"),
    ("Jerman", "de"),
    ("Italia", "it"),
    ("Spanyol", "es"),
    ("Thailand", "th"),
    ("Malaysia", "ms"),
    ("Filipina", "tl"),
    ("Turki", "tr"),
)


QUERY_NEGARA = (
    ("Indonesia", "lagu Indonesia"),
    ("Amerika Serikat", "American music"),
    ("Inggris", "British music"),
    ("Jepang", "Japanese music"),
    ("Korea Selatan", "Korean music"),
    ("India", "Indian music"),
    ("Brasil", "Brazilian music"),
    ("Prancis", "French music"),
    ("Jerman", "German music"),
    ("Australia", "Australian music"),
    ("Kanada", "Canadian music"),
    ("Italia", "Italian music"),
    ("Spanyol", "Spanish music"),
    ("Thailand", "Thai music"),
    ("Malaysia", "lagu Malaysia"),
    ("Singapura", "Singapore music"),
    ("Filipina", "Filipino music"),
    ("Meksiko", "Mexican music"),
    ("Turki", "Turkish music"),
    ("Nigeria", "Nigerian music"),
)

QUERY_GENRE = (
    ("Semua genre", "popular songs"),
    ("Pop", "pop songs"),
    ("Rock", "rock songs"),
    ("Hip-Hop", "hip hop songs"),
    ("Jazz", "jazz songs"),
    ("Electronic", "electronic songs"),
    ("Indie", "indie songs"),
    ("Classical", "classical music"),
    ("Dance", "dance songs"),
    ("Chillout", "chillout music"),
    ("Metal", "metal songs"),
    ("Reggae", "reggae songs"),
    ("R&B", "R&B soul songs"),
    ("Country", "country songs"),
    ("K-Pop", "K-pop songs"),
    ("J-Pop", "J-pop songs"),
    ("Dangdut", "lagu dangdut"),
)

DAFTAR_GENRE = tuple(
    genre
    for genre, _ in QUERY_GENRE
    if genre != "Semua genre"
)

NAMA_NEGARA = tuple(nama for nama, _ in DAFTAR_NEGARA)

_TIDAK_ADA = object()


def ambil_nilai(pasangan, kunci, bawaan=_TIDAK_ADA):
    """Mencari nilai pada tuple pasangan (kunci, nilai).

    Perilakunya sama seperti dict: tanpa `bawaan` akan KeyError bila kunci
    tidak ada (mirip dict[kunci]); dengan `bawaan` mirip dict.get().
    """
    for k, nilai in pasangan:
        if k == kunci:
            return nilai
    if bawaan is _TIDAK_ADA:
        raise KeyError(kunci)
    return bawaan


def ada_kunci(pasangan, kunci):
    return any(k == kunci for k, _ in pasangan)


def unik_berurutan(daftar):
    """Menghapus duplikat dengan urutan kemunculan pertama dipertahankan."""
    terlihat = set()
    hasil = []
    for item in daftar:
        if item not in terlihat:
            terlihat.add(item)
            hasil.append(item)
    return tuple(hasil)


QUERY_KEGIATAN = (
    ("Fokus & Produktivitas", (
        "focus music",
        "study music",
        "work music",
        "deep concentration music",
    )),

    ("Santai & Relaksasi", (
        "relaxing music",
        "chill music",
        "calm music",
        "meditation music",
    )),

    ("Olahraga & Energi", (
        "workout music",
        "running music",
        "gym motivation music",
        "high energy music",
    )),

    ("Perjalanan & Berkendara", (
        "road trip music",
        "driving music",
        "travel playlist",
        "long drive music",
    )),

    ("Hiburan & Gaming", (
        "gaming music",
        "fun music",
        "upbeat music",
        "entertainment playlist",
    )),

    ("Sosial & Perayaan", (
        "party music",
        "dance music",
        "hangout music",
        "celebration music",
    )),

    ("Kreativitas", (
        "creative music",
        "inspiration music",
        "writing music",
        "art music playlist",
    )),

    ("Suasana & Mood", (
        "happy mood music",
        "sad mood music",
        "romantic music",
        "morning music",
        "night music",
    )),
)


KATA_KEGIATAN = (
    ("Fokus & Produktivitas", (
        "musik untuk fokus belajar bekerja membaca "
        "dan mengerjakan tugas"
    )),

    ("Santai & Relaksasi", (
        "musik santai menenangkan pikiran istirahat "
        "yoga dan relaksasi"
    )),

    ("Olahraga & Energi", (
        "musik berenergi untuk olahraga lari gym "
        "workout dan meningkatkan semangat"
    )),

    ("Perjalanan & Berkendara", (
        "musik untuk perjalanan road trip berkendara "
        "dan menemani perjalanan jauh"
    )),

    ("Hiburan & Gaming", (
        "musik untuk hiburan bermain game "
        "dan aktivitas menyenangkan"
    )),

    ("Sosial & Perayaan", (
        "musik untuk berkumpul nongkrong pesta "
        "menari dan merayakan sesuatu"
    )),

    ("Kreativitas", (
        "musik untuk menggambar melukis menulis "
        "berkreasi dan mencari inspirasi"
    )),

    ("Suasana & Mood", (
        "musik berdasarkan suasana hati bahagia "
        "sedih romantis pagi dan malam"
    )),
)


KATA_UMUM = {
    "the",
    "and",
    "official",
    "music",
    "lagu",
    "ft",
    "feat",
    "audio",
    "video",
    "song",
    "songs",
}

KATA_VIDEO_TIDAK_LAYAK = (
    "full album",
    "album lengkap",
    "official playlist",
    "music playlist",
    "playlist",
    "compilation",
    "compilations",
    "nonstop",
    "non stop",
    "medley",
    "best of",
    "top hits",
    "karaoke",
    "instrumental version compilation",
    "1 hour",
    "2 hours",
    "3 hours",
    "1 jam",
    "2 jam",
    "3 jam",
)


def ambil_api_key():
    try:
        key = st.secrets.get("YOUTUBE_API_KEY", "")

        if key:
            return str(key).strip()

    except Exception:
        pass

    return os.getenv("YOUTUBE_API_KEY", "").strip()


def normalisasi(teks):
    teks = unicodedata.normalize(
        "NFKD",
        str(teks or "")
    )

    teks = "".join(
        karakter
        for karakter in teks
        if not unicodedata.combining(karakter)
    )

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        teks.lower()
    ).strip()


def durasi_iso_ke_detik(value):
    pola = r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?"

    hasil = re.fullmatch(
        pola,
        value or ""
    )

    if not hasil:
        return 0

    jam, menit, detik = (
        int(x or 0)
        for x in hasil.groups()
    )

    return (
        jam * 3600
        + menit * 60
        + detik
    )


def video_tidak_layak(
    judul,
    deskripsi,
    channel,
    durasi
):
    if not MIN_DURASI <= durasi <= MAX_DURASI:
        return True

    judul_n = normalisasi(judul)

    for kata in KATA_VIDEO_TIDAK_LAYAK:

        if normalisasi(kata) in judul_n:
            return True

    return False


def buat_daftar_query(
    negara,
    genre,
    kegiatan,
    kata_kunci
):
    negara_query = ambil_nilai(
        QUERY_NEGARA,
        negara,
        ""
    )

    genre_query = ambil_nilai(
        QUERY_GENRE,
        genre,
        ""
    )

    aktivitas = ambil_nilai(
        QUERY_KEGIATAN,
        kegiatan,
        ambil_nilai(QUERY_KEGIATAN, "Santai & Relaksasi")
    )

    kata_kunci = (kata_kunci or "").strip()

    dasar = [
        negara_query,
        genre_query,
        kata_kunci,
    ]

    dasar = [
        bagian.strip()
        for bagian in dasar
        if bagian and bagian.strip()
    ]

    query_pertama = " ".join(
        dasar + [
            aktivitas[0],
            "official audio",
        ]
    ).strip()

    query_kedua = " ".join(
        dasar + [
            aktivitas[1],
            "official music video",
        ]
    ).strip()

    hasil = []

    for query in [
        query_pertama,
        query_kedua,
    ]:

        if query and query not in hasil:
            hasil.append(query)

    return hasil


def buat_query(
    negara,
    genre,
    kegiatan,
    kata_kunci
):
    daftar = buat_daftar_query(
        negara,
        genre,
        kegiatan,
        kata_kunci,
    )

    return daftar[0] if daftar else ""


def cocok_kata_kunci(
    judul,
    channel,
    kata_kunci
):
    if not kata_kunci:
        return True

    kata = [
        bagian
        for bagian in normalisasi(
            kata_kunci
        ).split()
        if bagian not in KATA_UMUM
    ]

    if not kata:
        return True

    teks = normalisasi(
        f"{judul} {channel}"
    )

    kata_teks = set(teks.split())
    return all(
        bagian in kata_teks
        for bagian in kata
    )


def skor_relevansi(
    judul,
    deskripsi,
    channel,
    kegiatan
):
    judul_n = normalisasi(judul)
    channel_n = normalisasi(channel)

    skor = 0

    if "official music video" in judul_n:
        skor += 8

    elif "official audio" in judul_n:
        skor += 8

    elif "official video" in judul_n:
        skor += 5

    elif "audio" in judul_n.split():
        skor += 2

    if "topic" in channel_n.split():
        skor += 3

    istilah = ambil_nilai(
        KATA_KEGIATAN,
        kegiatan,
        ""
    )

    kata_kegiatan = [
        kata
        for kata in normalisasi(
            istilah
        ).split()
        if len(kata) >= 5
        and kata not in {
            "musik",
            "untuk",
            "dengan",
            "dalam",
            "dan",
        }
    ]

    cocok_judul = 0

    for kata in set(kata_kegiatan):

        if kata in judul_n.split():
            cocok_judul += 1

        elif kata in channel_n.split():
            skor += 1

    # Batasi kontribusi kegiatan agar tidak
    # mengalahkan kecocokan lagu sebenarnya.
    skor += min(cocok_judul * 2, 6)

    return skor

def ambil_video(
    query,
    negara,
    api_key
):
    response = SESSION.get(
        f"{BASE_URL}/search",
        params={
            "part": "snippet",
            "q": query,
            "type": "video",
            "videoCategoryId": "10",
            "maxResults": BATAS_HASIL_PENCARIAN,
            "regionCode": ambil_nilai(DAFTAR_NEGARA, negara),
            "relevanceLanguage": ambil_nilai(
                BAHASA_NEGARA,
                negara,
                "en"
            ),
            "order": "relevance",
            "videoEmbeddable": "true",
            "key": api_key,
        },
        timeout=25,
    )

    if response.status_code == 403:

        try:
            detail = (
                response.json()
                .get("error", {})
                .get("message", "")
            )

        except ValueError:
            detail = ""

        raise RuntimeError(
            "YouTube API menolak permintaan. "
            "Periksa API key, izin API, dan kuota. "
            + detail
        )

    response.raise_for_status()

    return response.json().get(
        "items",
        []
    )

def ambil_detail_video(
    daftar_id,
    api_key
):
    if not daftar_id:
        return []

    hasil = []
    for awal in range(0, len(daftar_id), 50):

        kelompok = daftar_id[
            awal:awal + 50
        ]

        response = SESSION.get(
            f"{BASE_URL}/videos",
            params={
                "part": "snippet,contentDetails",
                "id": ",".join(kelompok),
                "key": api_key,
            },
            timeout=25,
        )

        response.raise_for_status()

        hasil.extend(
            response.json().get(
                "items",
                []
            )
        )

    return hasil

def proses_kandidat(
    detail_items,
    negara,
    genre,
    kata_kunci,
    kegiatan,
):
    hasil = []
    sudah = set()

    for item in detail_items:

        video_id = item.get("id")

        if not video_id or video_id in sudah:
            continue

        sudah.add(video_id)

        snippet = item.get(
            "snippet",
            {}
        )

        judul = snippet.get(
            "title",
            ""
        )

        deskripsi = snippet.get(
            "description",
            ""
        )

        channel = snippet.get(
            "channelTitle",
            "Artis tidak diketahui"
        )

        durasi = durasi_iso_ke_detik(
            item.get(
                "contentDetails",
                {}
            ).get("duration", "")
        )

        if video_tidak_layak(
            judul,
            deskripsi,
            channel,
            durasi,
        ):
            continue

        if not cocok_kata_kunci(
            judul,
            channel,
            kata_kunci,
        ):
            continue

        thumbnail = (
            snippet.get(
                "thumbnails",
                {}
            )
            .get("medium", {})
            .get("url", "")
        )

        skor = skor_relevansi(
            judul,
            deskripsi,
            channel,
            kegiatan,
        )

        hasil.append({
            "id": video_id,
            "judul": judul,
            "artis": channel,
            "album": "",
            "genre": genre,
            "durasi_detik": durasi,
            "tautan": (
                f"https://www.youtube.com/watch?v={video_id}"
            ),
            "gambar": thumbnail,
            "negara_pencarian": negara,
            "negara_channel": "",
            "kegiatan": kegiatan,
            "skor_relevansi": skor,
            "audio": "",
        })

    return hasil

def ambil_negara_channel(
    detail_items,
    api_key
):
    channel_ids = unik_berurutan(
        item.get(
            "snippet",
            {}
        ).get("channelId")

        for item in detail_items

        if item.get(
            "snippet",
            {}
        ).get("channelId")
    )

    if not channel_ids:
        return {}

    hasil = {}

    for awal in range(0, len(channel_ids), 50):

        kelompok = channel_ids[
            awal:awal + 50
        ]

        response = SESSION.get(
            f"{BASE_URL}/channels",
            params={
                "part": "snippet,brandingSettings",
                "id": ",".join(kelompok),
                "key": api_key,
            },
            timeout=25,
        )

        response.raise_for_status()

        for item in response.json().get(
            "items",
            []
        ):

            kode = (
                item.get(
                    "brandingSettings",
                    {}
                )
                .get("channel", {})
                .get("country")
            )

            hasil[item.get("id")] = kode or ""

    return hasil

def perbarui_skor_negara(
    kandidat,
    negara_channel,
    negara
):
    kode_target = ambil_nilai(DAFTAR_NEGARA, negara)

    for lagu in kandidat:

        kode = negara_channel.get(
            lagu.get("channel_id", ""),
            ""
        )

        lagu["negara_channel"] = kode

        if kode == kode_target:
            lagu["skor_relevansi"] += 3

        elif kode:
            lagu["skor_relevansi"] -= 2

    return kandidat

@st.cache_data(
    ttl=900,
    show_spinner=False
)
def _cari_lagu(
    api_key,
    negara,
    genre,
    kata_kunci,
    kegiatan,
):
    try:
        daftar_query = buat_daftar_query(
            negara,
            genre,
            kegiatan,
            kata_kunci,
        )

        if not daftar_query:
            return [], "Query pencarian tidak tersedia."

        items_pertama = ambil_video(
            daftar_query[0],
            negara,
            api_key,
        )

        ids_pertama = unik_berurutan(
            item.get(
                "id",
                {}
            ).get("videoId")

            for item in items_pertama

            if item.get(
                "id",
                {}
            ).get("videoId")
        )

        detail_pertama = ambil_detail_video(
            ids_pertama,
            api_key,
        )

        kandidat_pertama = proses_kandidat(
            detail_pertama,
            negara,
            genre,
            kata_kunci,
            kegiatan,
        )

        semua_detail = list(detail_pertama)
        semua_kandidat = list(kandidat_pertama)

        if (
            len(kandidat_pertama) < MIN_KANDIDAT_TAMBAHAN
            and len(daftar_query) > 1
        ):

            items_kedua = ambil_video(
                daftar_query[1],
                negara,
                api_key,
            )

            id_sudah = set(ids_pertama)

            ids_kedua = unik_berurutan(
                item.get(
                    "id",
                    {}
                ).get("videoId")

                for item in items_kedua

                if (
                    item.get(
                        "id",
                        {}
                    ).get("videoId")
                    and item.get(
                        "id",
                        {}
                    ).get("videoId") not in id_sudah
                )
            )

            detail_kedua = ambil_detail_video(
                ids_kedua,
                api_key,
            )

            kandidat_kedua = proses_kandidat(
                detail_kedua,
                negara,
                genre,
                kata_kunci,
                kegiatan,
            )

            semua_detail.extend(detail_kedua)
            semua_kandidat.extend(kandidat_kedua)

        id_kandidat = set()
        hasil = []

        for lagu in semua_kandidat:
            if lagu["id"] in id_kandidat:
                continue
            id_kandidat.add(lagu["id"])
            hasil.append(lagu)

        if not hasil:
            return [], (
                "Tidak ditemukan lagu yang memenuhi filter. "
                "Coba ubah wilayah, genre, atau kata kunci."
            )

        negara_channel = ambil_negara_channel(
            semua_detail,
            api_key,
        )

        id_channel_video = {
            item.get("id"): (
                item.get(
                    "snippet",
                    {}
                ).get("channelId", "")
            )
            for item in semua_detail
        }

        for lagu in hasil:

            channel_id = id_channel_video.get(
                lagu["id"],
                ""
            )

            kode = negara_channel.get(
                channel_id,
                ""
            )

            lagu["negara_channel"] = kode

            if kode == ambil_nilai(DAFTAR_NEGARA, negara):
                lagu["skor_relevansi"] += 3

            elif kode:
                lagu["skor_relevansi"] -= 2

        hasil.sort(
            key=lambda lagu: (
                lagu.get("skor_relevansi", 0),
                lagu.get("durasi_detik", 0),
            ),
            reverse=True,
        )

        return hasil, None

    except RuntimeError as exc:
        return [], str(exc)

    except requests.exceptions.Timeout:
        return [], (
            "Permintaan ke YouTube timeout. Coba lagi."
        )

    except requests.exceptions.HTTPError as exc:
        return [], (
            f"HTTP error dari YouTube API: {exc}"
        )

    except requests.exceptions.RequestException as exc:
        return [], (
            f"Gagal menghubungi YouTube API: {exc}"
        )

    except (KeyError, TypeError, ValueError) as exc:
        return [], (
            f"Respons YouTube tidak dapat diproses: {exc}"
        )

def cari_lagu_youtube(
    negara,
    genre="Semua genre",
    kata_kunci="",
    target_menit=30,
    kegiatan="Santai & Relaksasi",
):
    api_key = ambil_api_key()

    if not api_key:
        return [], (
            "YOUTUBE_API_KEY belum diatur. "
            "Tambahkan di .streamlit/secrets.toml."
        )

    if not ada_kunci(DAFTAR_NEGARA, negara):
        return [], "Wilayah tidak dikenali."

    if not ada_kunci(QUERY_KEGIATAN, kegiatan):
        kegiatan = "Santai & Relaksasi"

    if not ada_kunci(QUERY_GENRE, genre):
        genre = "Semua genre"

    return _cari_lagu(
        api_key,
        negara,
        genre,
        (kata_kunci or "").strip(),
        kegiatan,
    )
