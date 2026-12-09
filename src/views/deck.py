import streamlit as st

from core import ai, visualisasi
from core.export import buat_file_csv_deck, buat_file_json_deck
from core.state import (
    BATAS_JUMLAH_DECK,
    BATAS_KARTU_DECK,
    BATAS_PANJANG_NAMA_DECK,
    baca_file_deck_unggahan,
)

from .common import (
    hitung_perbandingan_tipe,
    simpan_pesan_kilat,
    tampilkan_grafik,
    tampilkan_kotak_kartu,
    tampilkan_pemilih_deck,
    tampilkan_pesan_kilat,
    tampilkan_tombol_ai,
)


def format_pilihan_kartu(kartu):
    """Membuat teks label pilihan di kotak dropdown, contoh: 'Pikachu (Lightning, HP 60)'."""
    return f"{kartu['name']} ({kartu['type']}, HP {kartu['hp']})"


def tampilkan_pengelola_deck(data_app):
    """Bagian atas halaman: satu baris untuk memilih deck, membuat deck baru, ganti nama, dan hapus."""
    progres = data_app.progres
    tampilkan_pesan_kilat()

    kolom_pilih, kolom_baru, kolom_nama, kolom_hapus = st.columns(
        [4, 1.3, 1.3, 1.3], vertical_alignment="bottom"
    )

    with kolom_pilih:
        tampilkan_pemilih_deck(data_app, "deck_editor", label="Deck yang diedit")

    # Deck baru: namanya otomatis ("Deck 2", "Deck 3", ...), bisa diganti lewat tombol Nama
    penuh = len(progres.decks) >= BATAS_JUMLAH_DECK
    if kolom_baru.button(
        "➕ Baru",
        key="deck_baru_btn",
        disabled=penuh,
        help=f"Maksimal {BATAS_JUMLAH_DECK} deck" if penuh else None,
        width="stretch",
    ):
        progres.buat_deck_baru(progres.buat_nama_deck_otomatis())
        data_app.simpan_progres()
        simpan_pesan_kilat("success", f"{progres.deck_aktif} dibuat.")
        st.rerun()

    # Ganti nama: kotak kecil yang baru muncul kalau tombolnya diklik
    with kolom_nama.popover("✏️ Nama", width="stretch"):
        nama_ganti = st.text_input(
            "Nama deck",
            value=progres.deck_aktif,
            max_chars=BATAS_PANJANG_NAMA_DECK,
            key=f"ganti_nama_{progres.deck_aktif}",
        )
        if st.button("Simpan", key="deck_nama_btn"):
            berhasil, pesan = progres.ganti_nama_deck(progres.deck_aktif, nama_ganti)
            if berhasil:
                data_app.simpan_progres()
                simpan_pesan_kilat("success", f"Nama deck jadi {progres.deck_aktif}.")
                st.rerun()
            else:
                st.warning(pesan)

    # Hapus deck: kartunya tetap aman di koleksi, cuma susunan deck yang hilang
    if kolom_hapus.button(
        "🗑️ Hapus",
        key="deck_hapus_btn",
        disabled=len(progres.decks) <= 1,
        help="Deck terakhir tidak bisa dihapus" if len(progres.decks) <= 1 else "Kartu tetap ada di koleksi",
        width="stretch",
    ):
        nama_dihapus = progres.deck_aktif
        progres.hapus_deck(nama_dihapus)
        data_app.simpan_progres()
        simpan_pesan_kilat("success", f"{nama_dihapus} dihapus.")
        st.rerun()


def tampilkan_rekomendasi_ai(data_app):
    st.subheader("Rekomendasi deck dari AI")
    kartu_dimiliki = data_app.ambil_kartu_dimiliki()

    if len(kartu_dimiliki) < 3:
        st.info("Kumpulkan minimal 3 kartu dulu supaya AI punya bahan untuk merekomendasikan.")
        return

    if st.button("Minta rekomendasi deck"):
        st.session_state["rekomendasi_deck"] = ai.rekomendasikan_deck(
            kartu_dimiliki,
            BATAS_KARTU_DECK,
        )

    rekomendasi = st.session_state.get("rekomendasi_deck")
    if rekomendasi:
        daftar_nama = []
        for id_kartu in rekomendasi["ids"]:
            if id_kartu in data_app.katalog_kartu:
                daftar_nama.append(data_app.katalog_kartu[id_kartu]["name"])

        st.success("**Deck yang disarankan:** " + ", ".join(daftar_nama))
        st.write(rekomendasi["reason"])

        if st.button(f"Terapkan ke {data_app.progres.deck_aktif}"):
            data_app.progres.ganti_seluruh_deck(rekomendasi["ids"])
            data_app.simpan_progres()
            st.rerun()


def tampilkan_impor_ekspor(data_app):
    """Menampilkan fitur unggah (impor) dan unduh (ekspor) deck dalam format JSON / CSV."""
    st.subheader("📥 Impor dan 📤 ekspor deck")
    kolom_kiri, kolom_kanan = st.columns(2)

    # Sebelah kiri: Impor dari file. Hasilnya langsung jadi deck baru bernama sesuai file.
    with kolom_kiri:
        # Nomor di key dinaikkan setelah impor supaya kotak unggah kosong lagi
        kunci_unggah = f"unggah_deck_{st.session_state.get('versi_unggah_deck', 0)}"
        file_unggahan = st.file_uploader("Impor deck (.json / .csv)", type=["json", "csv"], key=kunci_unggah)
        if file_unggahan is not None and st.button("Impor sebagai deck baru", key="deck_impor_btn"):
            try:
                daftar_id = baca_file_deck_unggahan(file_unggahan.name, file_unggahan.getvalue())
            except ValueError as pesan_error:
                st.error(f"File tidak bisa dibaca: {pesan_error}")
            else:
                id_tidak_dikenal = []
                for id_kartu in daftar_id:
                    if id_kartu not in data_app.katalog_kartu:
                        id_tidak_dikenal.append(id_kartu)

                # Satu saja kartu yang bermasalah -> seluruh import dibatalkan, tidak ada deck dibuat
                if id_tidak_dikenal:
                    st.error(
                        "Import dibatalkan, ada id kartu yang tidak dikenal (set belum dimuat?): "
                        + ", ".join(id_tidak_dikenal[:5])
                    )
                else:
                    nama_baru, daftar_dilewati, pesan_gagal = data_app.progres.impor_sebagai_deck_baru(
                        file_unggahan.name, daftar_id
                    )

                    if nama_baru is None:
                        st.error(pesan_gagal)
                    else:
                        data_app.simpan_progres()
                        jumlah_masuk = len(data_app.progres.ambil_isi_deck(nama_baru))
                        simpan_pesan_kilat("success", f'Deck "{nama_baru}" dibuat: {jumlah_masuk} kartu masuk.')
                        st.session_state["versi_unggah_deck"] = st.session_state.get("versi_unggah_deck", 0) + 1
                        st.rerun()

    # Sebelah kanan: Unduh deck saat ini
    with kolom_kanan:
        st.write(f"Unduh deck aktif: **{data_app.progres.deck_aktif}**")
        deck_kosong = len(data_app.progres.deck) == 0

        st.download_button(
            "Deck (.json)",
            buat_file_json_deck(data_app.progres, data_app.katalog_kartu),
            "deck.json",
            "application/json",
            disabled=deck_kosong,
        )
        st.download_button(
            "Deck (.csv)",
            buat_file_csv_deck(data_app.progres, data_app.katalog_kartu),
            "deck.csv",
            "text/csv",
            disabled=deck_kosong,
        )

def tampilkan_halaman(data_app):
    """Menampilkan seluruh isi tab Deck."""
    progres = data_app.progres
    tampilkan_pengelola_deck(data_app)
    st.write(
        f"**{progres.deck_aktif}**: **{len(progres.deck)}/{BATAS_KARTU_DECK}** kartu. "
        "Battle memakai 3 kartu dari deck yang kamu pilih."
    )

    if not progres.koleksi:
        st.info("Koleksi masih kosong. Tarik kartu dulu di halaman **Gacha**.")
        tampilkan_impor_ekspor(data_app)
        return

    # Kumpulkan data kartu yang saat ini terpasang di deck
    kartu_di_deck = []
    for id_kartu in progres.deck:
        if id_kartu in data_app.katalog_kartu:
            kartu_di_deck.append(data_app.katalog_kartu[id_kartu])

    # Tampilkan kartu-kartu di deck beserta tombol 'Keluarkan'
    if kartu_di_deck:
        daftar_kolom = st.columns(BATAS_KARTU_DECK)
        for nomor in range(len(kartu_di_deck)):
            kolom = daftar_kolom[nomor]
            kartu = kartu_di_deck[nomor]
            with kolom:
                tampilkan_kotak_kartu(kartu, lebar=110)
                if st.button("Keluarkan", key=f"rm_{nomor}", width="stretch"):
                    progres.hapus_dari_deck(nomor)
                    data_app.simpan_progres()
                    st.rerun()
    else:
        st.info(f"{progres.deck_aktif} masih kosong.")

    # Cari kartu mana saja dari koleksi yang masih boleh dimasukkan ke deck
    kartu_bisa_ditambah = []
    for kartu in data_app.ambil_kartu_dimiliki():
        boleh_masuk, _ = progres.cek_boleh_masuk_deck(kartu["id"])
        if boleh_masuk:
            kartu_bisa_ditambah.append(kartu)

    if kartu_bisa_ditambah and len(progres.deck) < BATAS_KARTU_DECK:
            kolom_pilih_kartu, kolom_tambah = st.columns(
                [4, 1.5], vertical_alignment="bottom"
            )
    
            with kolom_pilih_kartu:
                kartu_pilihan = st.selectbox(
                    "Pilih kartu untuk ditambahkan",
                    options=kartu_bisa_ditambah,
                    format_func=format_pilihan_kartu,
                    key="deck_pilih_kartu",
                )
    
            if kartu_pilihan is not None:
                if kolom_tambah.button("Tambah ke deck", key="deck_add_btn", width="stretch"):
                    progres.tambah_ke_deck(kartu_pilihan["id"])
                    data_app.simpan_progres()
                    st.rerun()

    # Bagian Grafik analisis deck (Batang & Radar)
    if progres.koleksi:
        st.divider()
        st.subheader("Grafik deck")
        kolom_batang, kolom_radar = st.columns(2)

        with kolom_batang:
            perbandingan = hitung_perbandingan_tipe(data_app)
            grafik_batang = visualisasi.grafik_batang_tipe(
                perbandingan,
                "Jumlah kartu per tipe: koleksi dan deck",
            )
            tampilkan_grafik(grafik_batang)

        with kolom_radar:
            if kartu_di_deck:
                grafik_radar = visualisasi.grafik_radar_kartu(
                    kartu_di_deck,
                    "Radar statistik kartu di deck",
                )
                tampilkan_grafik(grafik_radar)
            else:
                st.info("Radar muncul setelah ada kartu di deck.")

        if kartu_di_deck:
            st.caption(
                "Skala 0-100: HP dan damage maks dibagi 200, variasi serangan = jumlah serangan (maks 3), "
                "efisiensi = damage per energi (60 = penuh), mobilitas = makin kecil retreat makin tinggi. "
                "Arahkan kursor ke grafik untuk melihat nilai aslinya."
            )

    # Bagian Ringkasan Deck dari AI
    if kartu_di_deck:
        st.divider()
        st.subheader("Ringkasan deck dari AI")
        tampilkan_tombol_ai(
            teks_tombol="Ringkas deck saya",
            kunci_cache=("deck", tuple(progres.deck)),
            fungsi_tanya=ai.ringkas_isi_deck,
            data_dikirim=kartu_di_deck,
            kunci_tombol="ai_deck",
        )

    st.divider()
    tampilkan_rekomendasi_ai(data_app)
    st.divider()
    tampilkan_impor_ekspor(data_app)
