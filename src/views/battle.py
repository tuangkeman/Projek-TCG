import streamlit as st

from core import visualisasi
from core.algoritma import kocok_acak_fisher_yates
from core.battle import JUMLAH_KARTU_TIM, NAMA_PIHAK, Pertarungan
from core.bots import (
    TINGKAT_KESULITAN,
    ambil_strategi_bot,
    hitung_total_kekuatan_tim,
    pilih_tim_bot,
)
from core.cards import EMOJI_TIPE

from . import deck as halaman_deck
from . import export_page as halaman_ekspor
from .common import tampilkan_grafik, tampilkan_kotak_kartu, tampilkan_tabel

# Daftar hadiah koin per tingkat kesulitan: (jika menang, jika kalah, jika seri)
HADIAH_KOIN = {
    "easy": (50, 10, 20),
    "medium": (100, 20, 30),
    "hard": (150, 30, 50),
}

PENJELASAN_TINGKAT = {
    "easy": "Easy: serangan acak, tim sepadan",
    "medium": "Medium: biasanya pakai serangan terkuat, tim sedikit lebih kuat",
    "hard": "Hard: bisa KO dan tahu kapan mundur, tim lebih kuat",
}

# Hadiah menang dikali (kekuatan tim Bot : kekuatan tim pemain), dibatasi rentang ini
RASIO_HADIAH_MIN = 0.8
RASIO_HADIAH_MAKS = 1.3


def acak_pilihan_3_kartu(jumlah_kartu_deck):
    """Mengacak 3 nomor kartu dari deck pemain menggunakan algoritma Fisher-Yates."""
    daftar_nomor = list(range(jumlah_kartu_deck))
    nomor_teracak = kocok_acak_fisher_yates(daftar_nomor)[:JUMLAH_KARTU_TIM]
    st.session_state["pilihan_tim"] = sorted(nomor_teracak)


def format_penjelasan_tingkat(tingkat):
    """Mengambil kalimat penjelasan untuk tombol radio tingkat kesulitan Bot."""
    return PENJELASAN_TINGKAT[tingkat]


def tampilkan_persiapan(data_app):
    """Tampilan sebelum mulai bertarung: pilih 3 kartu dari deck & pilih tingkat Bot."""
    kartu_deck = []
    for id_kartu in data_app.progres.deck:
        if id_kartu in data_app.katalog_kartu:
            kartu_deck.append(data_app.katalog_kartu[id_kartu])

    if len(kartu_deck) < JUMLAH_KARTU_TIM:
        st.info(
            f"Deck kamu baru {len(kartu_deck)} kartu. Isi minimal {JUMLAH_KARTU_TIM} kartu "
            "di bagian **Deck** (menu di atas) untuk mulai battle."
        )
        return

    st.subheader("1. Pilih 3 kartu dari deck")

    # Pastikan pilihan awal yang tersimpan di sesi tetap valid
    if "pilihan_tim" not in st.session_state:
        st.session_state["pilihan_tim"] = list(range(JUMLAH_KARTU_TIM))

    pilihan_sah = []
    for nomor in st.session_state["pilihan_tim"]:
        if nomor < len(kartu_deck):
            pilihan_sah.append(nomor)
    st.session_state["pilihan_tim"] = pilihan_sah

    def format_nama_di_deck(nomor):
        kartu = kartu_deck[nomor]
        return f"{kartu['name']} ({kartu['type']}, HP {kartu['hp']})"

    pilihan = st.multiselect(
        "Kartu yang dibawa",
        list(range(len(kartu_deck))),
        key="pilihan_tim",
        max_selections=JUMLAH_KARTU_TIM,
        format_func=format_nama_di_deck,
    )
    st.button(
        "Acak 3 kartu dari deck",
        on_click=acak_pilihan_3_kartu,
        args=(len(kartu_deck),),
    )

    st.subheader("2. Pilih lawan")
    tingkat_bot = st.radio(
        "Tingkat bot",
        TINGKAT_KESULITAN,
        horizontal=True,
        format_func=format_penjelasan_tingkat,
    )

    menang_koin, kalah_koin, seri_koin = HADIAH_KOIN[tingkat_bot]
    st.caption(
        f"Hadiah dasar: menang +{menang_koin} koin (naik atau turun mengikuti kekuatan tim Bot), "
        f"kalah +{kalah_koin} koin, seri +{seri_koin} koin."
    )

    belum_pas_3 = len(pilihan) != JUMLAH_KARTU_TIM
    if st.button("⚔️ Mulai battle", disabled=belum_pas_3, type="primary"):
        tim_pemain = []
        for nomor in pilihan:
            tim_pemain.append(kartu_deck[nomor])

        semua_kartu = list(data_app.katalog_kartu.values())
        tim_bot = pilih_tim_bot(semua_kartu, tingkat_bot, tim_pemain)

        pertarungan = Pertarungan(
            tim_pemain,
            tim_bot,
            mode_bot=tingkat_bot,
            strategi_bot=ambil_strategi_bot(tingkat_bot),
        )
        # Rasio kekuatan Bot : pemain dipakai untuk menyesuaikan hadiah kemenangan
        kekuatan_pemain = max(hitung_total_kekuatan_tim(tim_pemain), 1)
        rasio = hitung_total_kekuatan_tim(tim_bot) / kekuatan_pemain
        rasio = max(RASIO_HADIAH_MIN, min(RASIO_HADIAH_MAKS, rasio))
        pertarungan.rasio_hadiah = rasio

        # Jika hasil undian giliran menempatkan Bot duluan, langsung jalankan langkah Bot
        pertarungan.jalankan_giliran_bot()
        st.session_state["pertarungan"] = pertarungan
        st.rerun()


def tampilkan_petarung(pertarungan, pihak):
    """Menampilkan kartu aktif di arena, batang HP, dan daftar kartu cadangan suatu pihak."""
    aktif = pertarungan.kartu_aktif(pihak)
    st.markdown(f"### {NAMA_PIHAK[pihak]}")
    tampilkan_kotak_kartu(aktif.kartu, lebar=150)

    # Hitung persentase bar HP (harus di antara 0.0 sampai 1.0)
    rasio_hp = aktif.hp / aktif.hp_maks
    rasio_hp = max(rasio_hp, 0.0)
    rasio_hp = min(rasio_hp, 1.0)

    sisa_hp = max(0, aktif.hp)
    st.progress(rasio_hp, text=f"HP {sisa_hp}/{aktif.hp_maks}")

    daftar_cadangan = pertarungan.kartu_cadangan(pihak)
    if daftar_cadangan:
        daftar_teks = []
        for petarung in daftar_cadangan:
            emoji = EMOJI_TIPE.get(petarung.tipe, "")
            hp_cadangan = max(0, petarung.hp)
            daftar_teks.append(f"{emoji} {petarung.nama} ({hp_cadangan} HP)")
        st.caption("Cadangan: " + " · ".join(daftar_teks))
    else:
        st.caption("Tidak ada kartu cadangan")


def tampilkan_tombol_aksi(pertarungan):
    """Menampilkan tombol pilihan serangan dan tombol tukar kartu saat giliran pemain."""
    kartu_ku = pertarungan.kartu_aktif("player")
    kartu_lawan = pertarungan.kartu_aktif("bot")
    st.markdown(f"**Giliranmu.** {kartu_ku.nama} vs {kartu_lawan.nama}")

    # Daftar tombol jurus serangan
    daftar_serangan = kartu_ku.kartu["attacks"]
    daftar_kolom = st.columns(len(daftar_serangan))

    for nomor in range(len(daftar_serangan)):
        kolom = daftar_kolom[nomor]
        serangan = daftar_serangan[nomor]
        perkiraan_damage, catatan = pertarungan.intip_damage_serangan("player", nomor)

        teks_bantuan = serangan["text"] if serangan["text"] else None
        if kolom.button(
            f"{serangan['name']} — {perkiraan_damage} dmg",
            key=f"atk_{pertarungan.giliran}_{nomor}",
            help=teks_bantuan,
            width="stretch",
        ):
            pertarungan.aksi_pemain({"type": "attack", "index": nomor})
            st.rerun()

        if catatan:
            kolom.caption("✅ " + ", ".join(catatan))
        else:
            kolom.caption(f"damage dasar {serangan['damage']}")

    # Daftar tombol tukar ke kartu cadangan (jika masih ada)
    daftar_cadangan = pertarungan.kartu_cadangan("player")
    if daftar_cadangan:
        st.markdown("**Atau tukar kartu** (memakai giliran):")
        kolom_cadangan = st.columns(len(daftar_cadangan))

        for nomor in range(len(daftar_cadangan)):
            kolom = kolom_cadangan[nomor]
            petarung = daftar_cadangan[nomor]
            if kolom.button(
                f"Tukar → {petarung.nama} ({petarung.hp} HP)",
                key=f"sw_{pertarungan.giliran}_{nomor}",
                width="stretch",
            ):
                pertarungan.aksi_pemain({"type": "switch", "index": nomor})
                st.rerun()


def tampilkan_catatan_pertarungan(pertarungan):
    """Menampilkan kotak riwayat pertarungan (kejadian paling baru ada di paling atas)."""
    ikon_per_jenis = {"attack": "⚔️", "switch": "🔁", "ko": "💥", "info": "ℹ️"}
    with st.container(height=300):
        for catatan in pertarungan.catatan_kejadian:
            ikon = ikon_per_jenis.get(catatan["kind"], "")
            st.write(f"{ikon} {catatan['text']}")


def tampilkan_arena_aktif(pertarungan):
    """Tampilan utama arena saat pertarungan sedang berlangsung."""
    kolom_judul, kolom_undo, kolom_menyerah = st.columns([3, 1, 1], vertical_alignment="center")
    kolom_judul.markdown(
        f"**Giliran ke-{pertarungan.giliran + 1}** · lawan: bot {pertarungan.mode_bot}"
    )

    if kolom_undo.button("↩️ Undo", disabled=not pertarungan.bisa_undo(), width="stretch"):
        pertarungan.batalkan_ronde_terakhir()
        st.rerun()

    if kolom_menyerah.button("🏳️ Menyerah", width="stretch"):
        pertarungan.pemenang = "bot"
        pertarungan.alasan_selesai = "Kamu menyerah."
        pertarungan.catatan_kejadian.taruh_atas({
            "turn": pertarungan.giliran,
            "side": "-",
            "kind": "info",
            "text": "Selesai. Kamu menyerah.",
        })
        st.rerun()

    # Kartu Pemain di kiri berhadapan dengan kartu Bot di kanan
    kolom_kiri, kolom_kanan = st.columns(2)
    with kolom_kiri:
        tampilkan_petarung(pertarungan, "player")
    with kolom_kanan:
        tampilkan_petarung(pertarungan, "bot")

    tampilkan_tombol_aksi(pertarungan)
    st.markdown("#### Battle log")
    tampilkan_catatan_pertarungan(pertarungan)


def berikan_hadiah(data_app, pertarungan):
    """Menambahkan koin hadiah dan mencatat hasil menang/kalah ke file simpanan pemain."""
    menang_koin, kalah_koin, seri_koin = HADIAH_KOIN[pertarungan.mode_bot]
    menang_koin = round(menang_koin * getattr(pertarungan, "rasio_hadiah", 1.0))
    pertarungan.hadiah_menang = menang_koin

    if pertarungan.pemenang == "player":
        data_app.progres.menang = data_app.progres.menang + 1
        data_app.progres.koin = data_app.progres.koin + menang_koin
    elif pertarungan.pemenang == "bot":
        data_app.progres.kalah = data_app.progres.kalah + 1
        data_app.progres.koin = data_app.progres.koin + kalah_koin
    else:
        data_app.progres.koin = data_app.progres.koin + seri_koin

    pertarungan.hadiah_sudah_diberikan = True
    data_app.simpan_progres()


def tampilkan_hasil_akhir(data_app, pertarungan):
    """Tampilan setelah pertarungan selesai: pesan pemenang, tabel statistik, dan grafik HP."""
    if not pertarungan.hadiah_sudah_diberikan:
        berikan_hadiah(data_app, pertarungan)

    menang_koin, kalah_koin, seri_koin = HADIAH_KOIN[pertarungan.mode_bot]
    menang_koin = getattr(pertarungan, "hadiah_menang", menang_koin)
    if pertarungan.pemenang == "player":
        st.success(f"🏆 Kamu menang! +{menang_koin} koin. {pertarungan.alasan_selesai}")
    elif pertarungan.pemenang == "bot":
        st.error(f"Kamu kalah. +{kalah_koin} koin hiburan. {pertarungan.alasan_selesai}")
    else:
        st.info(f"Seri. +{seri_koin} koin. {pertarungan.alasan_selesai}")

    # Susun tabel perbandingan statistik Pemain vs Bot
    stat = pertarungan.buat_laporan_pertarungan()["statistik"]
    daftar_baris = [
        ("Total damage", "damage"),
        ("Serangan weakness", "super_effective"),
        ("Serangan teresistensi", "resisted"),
        ("Kartu lawan dikalahkan", "kos"),
        ("Tukar kartu", "switches"),
    ]
    tabel_hasil = []
    for nama_baris, kunci in daftar_baris:
        tabel_hasil.append({
            "Statistik": nama_baris,
            "Kamu": stat["player"][kunci],
            "Bot": stat["bot"][kunci],
        })
    tampilkan_tabel(tabel_hasil)

    # Grafik garis total HP kedua tim per giliran
    grafik = visualisasi.grafik_garis_hp(
        pertarungan.riwayat_hp,
        "Total HP kedua tim pada setiap giliran",
    )
    tampilkan_grafik(grafik)

    with st.expander("Lihat battle log lengkap"):
        tampilkan_catatan_pertarungan(pertarungan)

    if st.button("Battle baru", type="primary"):
        st.session_state.pop("pertarungan", None)
        st.rerun()


def tampilkan_bagian_arena(data_app):
    """Mengatur tampilan Arena: persiapan, sedang bertarung, atau layar hasil akhir."""
    st.caption(
        "3 kartu per pihak, bergiliran menyerang atau menukar kartu. "
        "Damage = damage serangan × weakness − resistance. Menang bila kartu lawan habis."
    )

    pertarungan = st.session_state.get("pertarungan")
    if pertarungan is None:
        tampilkan_persiapan(data_app)
    elif pertarungan.sudah_selesai:
        tampilkan_hasil_akhir(data_app, pertarungan)
    else:
        tampilkan_arena_aktif(pertarungan)


# Daftar 3 sub-menu di dalam halaman Battle
DAFTAR_SUBMENU = {
    "⚔️ Arena": tampilkan_bagian_arena,
    "🃏 Deck": halaman_deck.tampilkan_halaman,
    "📤 Ekspor": halaman_ekspor.tampilkan_halaman,
}


def tampilkan_halaman(data_app):
    """Menampilkan halaman utama Battle dengan tombol pemilih sub-menu."""
    st.header("⚔️ Battle")
    pilihan = st.segmented_control(
        "Bagian",
        list(DAFTAR_SUBMENU.keys()),
        default="⚔️ Arena",
        key="battle_section",
        label_visibility="collapsed",
    )
    if not pilihan:
        pilihan = "⚔️ Arena"

    fungsi_submenu = DAFTAR_SUBMENU[pilihan]
    fungsi_submenu(data_app)
