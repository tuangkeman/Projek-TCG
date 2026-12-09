import streamlit as st

from core.export import (
    buat_file_excel,
    buat_file_json_deck,
    buat_file_json_koleksi,
    buat_laporan_pdf,
    buat_tabel_kartu,
    hitung_jumlah_kartu_di_deck,
)

from .common import tampilkan_tabel

TIPE_FILE_EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def tampilkan_halaman(data_app):
    """Menampilkan seluruh isi tab Ekspor."""
    progres = data_app.progres
    if not progres.koleksi:
        st.info("Belum ada data untuk diekspor. Tarik kartu dulu di halaman **Gacha**.")
        return

    # Bagian 1: Tombol unduh Excel & JSON
    st.subheader("Koleksi dan deck")
    kolom_1, kolom_2, kolom_3 = st.columns(3)

    kolom_1.download_button(
        "Excel (koleksi, deck, statistik)",
        buat_file_excel(progres, data_app.katalog_kartu),
        "koleksi_tcg.xlsx",
        TIPE_FILE_EXCEL,
        width="stretch",
    )
    kolom_2.download_button(
        "Koleksi (.json)",
        buat_file_json_koleksi(progres, data_app.katalog_kartu),
        "koleksi.json",
        "application/json",
        width="stretch",
    )
    kolom_3.download_button(
        "Deck (.json)",
        buat_file_json_deck(progres, data_app.katalog_kartu),
        "deck.json",
        "application/json",
        disabled=len(progres.deck) == 0,
        width="stretch",
    )

    # Bagian 2: Tombol unduh laporan PDF pertarungan terakhir
    st.subheader("Laporan battle terakhir")
    pertarungan = st.session_state.get("pertarungan")
    if pertarungan is not None and pertarungan.sudah_selesai:
        laporan = pertarungan.buat_laporan_pertarungan()
        st.download_button(
            "📄 Laporan battle (.pdf)",
            buat_laporan_pdf(laporan),
            "laporan_battle.pdf",
            "application/pdf",
        )
    else:
        st.info("Selesaikan satu battle dulu untuk membuat laporan PDF.")

    # Bagian 3: Pratinjau tabel sebelum mengunduh
    st.subheader("Pratinjau data")
    st.write("Koleksi")
    tampilkan_tabel(buat_tabel_kartu(progres.koleksi, data_app.katalog_kartu))

    if progres.deck:
        st.write("Deck")
        jumlah_deck = hitung_jumlah_kartu_di_deck(progres.deck)
        tampilkan_tabel(buat_tabel_kartu(jumlah_deck, data_app.katalog_kartu))
