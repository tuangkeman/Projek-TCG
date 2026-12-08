import streamlit as st

from core import ai, visualisasi
from core.algoritma import cari_kartu_berdasarkan_nama, urutkan_merge_sort
from core.cards import cari_damage_tertinggi
from core.export import buat_tabel_kartu
from core.gacha import ambil_peringkat_rarity

from .common import (
    buat_teks_detail_serangan,
    hitung_perbandingan_tipe,
    tampilkan_grafik,
    simpan_pesan_kilat,
    tampilkan_kotak_kartu,
    tampilkan_pemilih_deck,
    tampilkan_pesan_kilat,
    tampilkan_tabel,
    tampilkan_tombol_ai,
)

# Maksimal 8 kartu ditampilkan dalam 1 halaman agar tampilan tetap rapi
JUMLAH_KARTU_PER_HALAMAN = 8


# Fungsi-fungsi bantu kecil sebagai kunci pengurutan kartu (pengganti lambda agar mudah dibaca)
def kunci_urut_nama(kartu):
    return kartu["name"].lower()


def kunci_urut_hp(kartu):
    return kartu["hp"]


def kunci_urut_rarity(kartu):
    return (ambil_peringkat_rarity(kartu["rarity"]), kartu["hp"])


PILIHAN_URUTAN = {
    "Nama": kunci_urut_nama,
    "HP": kunci_urut_hp,
    "Rarity": kunci_urut_rarity,
    "Damage maks": cari_damage_tertinggi,
}


def tambah_satu_ke_deck(data_app, kartu):
    """Menambah 1 salinan kartu ke deck yang dipilih, lalu memuat ulang halaman agar angka ikut berubah."""
    progres = data_app.progres
    berhasil, pesan = progres.tambah_ke_deck(kartu["id"])
    if berhasil:
        data_app.simpan_progres()
        simpan_pesan_kilat("success", f"{kartu['name']} masuk ke {progres.deck_aktif}.")
        st.rerun()
    else:
        st.warning(f"{progres.deck_aktif}: {pesan}")


def tampilkan_detail_kartu(data_app, kartu):
    """Menampilkan kotak detail 1 kartu lengkap dengan tampilan 3D, tombol Deck, dan ringkasan AI."""
    with st.container(border=True):
        kolom_kiri, kolom_kanan = st.columns([1, 2])

        with kolom_kiri:
            tampilkan_kotak_kartu(kartu, lebar=200)

        with kolom_kanan:
            st.subheader(kartu["name"])
            jumlah_punya = data_app.progres.hitung_jumlah_dimiliki(kartu["id"])
            st.caption(f"{kartu['set_name']} · #{kartu['number']} · dimiliki: {jumlah_punya}")
            st.markdown(buat_teks_detail_serangan(kartu))

            nama_deck = data_app.progres.deck_aktif
            kolom_tambah, kolom_tutup = st.columns(2)

            if kolom_tambah.button(
                f"Tambah ke {nama_deck}",
                key=f"detail_add_{kartu['id']}",
                width="stretch",
            ):
                tambah_satu_ke_deck(data_app, kartu)

            if kolom_tutup.button("Tutup detail", key="close_detail", width="stretch"):
                st.session_state.pop("id_kartu_detail", None)
                st.rerun()

        tampilkan_tombol_ai(
            teks_tombol="Ringkas kartu ini dengan AI",
            kunci_cache=("card", kartu["id"]),
            fungsi_tanya=ai.ringkas_satu_kartu,
            data_dikirim=kartu,
            kunci_tombol=f"ai_card_{kartu['id']}",
        )


def pindah_halaman_koleksi(nomor_halaman):
    """Dipanggil saat tombol panah atau tombol angka diklik: simpan nomor halaman yang dipilih."""
    st.session_state["nomor_halaman_koleksi"] = nomor_halaman


def pindah_halaman_dari_ketikan(total_halaman):
    """Dipanggil saat pemain menekan Enter di kotak 'ketik halaman': lompat ke halaman itu."""
    teks = str(st.session_state.get("ketik_halaman_koleksi", "")).strip()

    # Kosongkan kotak ketik supaya siap dipakai lagi
    st.session_state["ketik_halaman_koleksi"] = ""

    if teks.isdigit():
        nomor = max(1, min(int(teks), total_halaman))
        st.session_state["nomor_halaman_koleksi"] = nomor


def tampilkan_pemilih_halaman(halaman_sekarang, total_halaman):
    """
    Menampilkan barisan pemilih halaman dengan urutan:
    panah kiri | halaman 1 | halaman sekarang | kotak ketik halaman | halaman terakhir | panah kanan

    - Tombol 'halaman sekarang' hanya muncul jika bukan halaman 1 dan bukan halaman terakhir
      (kalau tidak, tombol '1' atau tombol halaman terakhir yang berwarna merah).
    - Halaman yang sedang dibuka selalu berwarna merah.
    """
    # Susun daftar komponen yang akan ditampilkan, urut dari kiri ke kanan
    daftar_komponen = ["kiri", 1]
    if 1 < halaman_sekarang < total_halaman:
        daftar_komponen.append(halaman_sekarang)
    daftar_komponen.append("ketik")
    if total_halaman > 1:
        daftar_komponen.append(total_halaman)
    daftar_komponen.append("kanan")

    # Tombol selebar 1 bagian, kotak ketik selebar 2 bagian, dan ada ruang kosong di kiri-kanan
    lebar_kolom = [3]
    for komponen in daftar_komponen:
        if komponen == "ketik":
            lebar_kolom.append(2)
        else:
            lebar_kolom.append(1)
    lebar_kolom.append(3)

    daftar_kolom = st.columns(lebar_kolom, vertical_alignment="center")
    kolom_isi = daftar_kolom[1:-1]

    for posisi in range(len(daftar_komponen)):
        komponen = daftar_komponen[posisi]
        kolom = kolom_isi[posisi]

        if komponen == "kiri":
            kolom.button(
                "←",
                key="hal_koleksi_sebelumnya",
                disabled=halaman_sekarang <= 1,
                on_click=pindah_halaman_koleksi,
                args=(halaman_sekarang - 1,),
                width="stretch",
            )
        elif komponen == "kanan":
            kolom.button(
                "→",
                key="hal_koleksi_berikutnya",
                disabled=halaman_sekarang >= total_halaman,
                on_click=pindah_halaman_koleksi,
                args=(halaman_sekarang + 1,),
                width="stretch",
            )
        elif komponen == "ketik":
            kolom.text_input(
                "Ketik halaman",
                key="ketik_halaman_koleksi",
                placeholder=f"Ke hal. (1-{total_halaman})",
                label_visibility="collapsed",
                on_change=pindah_halaman_dari_ketikan,
                args=(total_halaman,),
            )
        else:
            if komponen == halaman_sekarang:
                warna_tombol = "primary"
            else:
                warna_tombol = "secondary"

            kolom.button(
                str(komponen),
                key=f"hal_koleksi_{komponen}",
                type=warna_tombol,
                on_click=pindah_halaman_koleksi,
                args=(komponen,),
                width="stretch",
            )


def tampilkan_halaman(data_app):
    """Menampilkan seluruh isi halaman Koleksi."""
    st.header("📚 Koleksi")
    kartu_dimiliki = data_app.ambil_kartu_dimiliki()

    if not kartu_dimiliki:
        st.info("Koleksi masih kosong. Tarik kartu dulu di halaman **Gacha**.")
        return

    # Pilih deck tujuan: tombol "+ Deck" di bawah memakai deck ini
    tampilkan_pesan_kilat()
    tampilkan_pemilih_deck(data_app, "deck_koleksi", label="Tambah kartu ke deck")

    # Jika pemain sedang membuka detail sebuah kartu, tampilkan kotaknya di paling atas
    id_detail = st.session_state.get("id_kartu_detail")
    if id_detail in data_app.katalog_kartu:
        if data_app.progres.hitung_jumlah_dimiliki(id_detail) > 0:
            tampilkan_detail_kartu(data_app, data_app.katalog_kartu[id_detail])

    # Grafik batang perbandingan jumlah tipe (Koleksi vs Deck)
    with st.expander("Grafik jumlah kartu per tipe", expanded=True):
        perbandingan = hitung_perbandingan_tipe(data_app)
        grafik = visualisasi.grafik_batang_tipe(perbandingan, "Jumlah kartu per tipe: koleksi dan deck")
        tampilkan_grafik(grafik)

    # Kumpulkan daftar pilihan Tipe dan Rarity yang ada di koleksi pemain
    kumpulan_tipe = set()
    kumpulan_rarity = set()
    for kartu in kartu_dimiliki:
        kumpulan_tipe.add(kartu["type"])
        kumpulan_rarity.add(kartu["rarity"])

    pilihan_tipe = sorted(kumpulan_tipe)
    pilihan_rarity = sorted(kumpulan_rarity, key=ambil_peringkat_rarity)

    # Baris 1 kontrol: Pencarian nama, Filter Tipe, Filter Rarity
    kolom_1, kolom_2, kolom_3 = st.columns(3)
    kata_cari = kolom_1.text_input("Cari nama kartu", placeholder="mis. char")
    filter_tipe = kolom_2.multiselect("Tipe", pilihan_tipe)
    filter_rarity = kolom_3.multiselect("Rarity", pilihan_rarity)

    # Baris 2 kontrol: Urutkan, Arah urutan, Mode tampilan (Kartu atau Tabel)
    kolom_1, kolom_2, kolom_3 = st.columns(3)
    urut_berdasarkan = kolom_1.selectbox("Urutkan berdasarkan", list(PILIHAN_URUTAN.keys()))


    # Langkah 1: Cari berdasarkan nama (Binary Search)
    hasil = cari_kartu_berdasarkan_nama(kartu_dimiliki, kata_cari)

    # Langkah 2: Saring berdasarkan Tipe yang dipilih (jika ada)
    if filter_tipe:
        hasil_saring_tipe = []
        for kartu in hasil:
            if kartu["type"] in filter_tipe:
                hasil_saring_tipe.append(kartu)
        hasil = hasil_saring_tipe

    # Langkah 3: Saring berdasarkan Rarity yang dipilih (jika ada)
    if filter_rarity:
        hasil_saring_rarity = []
        for kartu in hasil:
            if kartu["rarity"] in filter_rarity:
                hasil_saring_rarity.append(kartu)
        hasil = hasil_saring_rarity

    # Langkah 4: Urutkan hasil akhir (Merge Sort)
    hasil = urutkan_merge_sort(
        hasil,
        fungsi_ambil_nilai=PILIHAN_URUTAN[urut_berdasarkan]
    )

    st.caption(f"{len(hasil)} dari {len(kartu_dimiliki)} kartu unik")

    if not hasil:
        st.warning("Tidak ada kartu yang cocok dengan pencarian atau filter.")
        return


    # Jika pemain memilih tampilan Kartu: bagi menjadi beberapa halaman (8 kartu per halaman)
    total_halaman = (len(hasil) - 1) // JUMLAH_KARTU_PER_HALAMAN + 1

    # Jika pencarian/filter/urutan berubah, kembali ke halaman 1
    tanda_filter = (kata_cari, tuple(filter_tipe), tuple(filter_rarity), urut_berdasarkan)
    if st.session_state.get("tanda_filter_koleksi") != tanda_filter:
        st.session_state["tanda_filter_koleksi"] = tanda_filter
        st.session_state["nomor_halaman_koleksi"] = 1

    # Pastikan nomor halaman tersimpan masih berada dalam rentang yang sah
    nomor_halaman = st.session_state.get("nomor_halaman_koleksi", 1)
    nomor_halaman = max(1, min(nomor_halaman, total_halaman))
    st.session_state["nomor_halaman_koleksi"] = nomor_halaman

    indeks_awal = (nomor_halaman - 1) * JUMLAH_KARTU_PER_HALAMAN
    indeks_akhir = nomor_halaman * JUMLAH_KARTU_PER_HALAMAN
    kartu_halaman_ini = hasil[indeks_awal:indeks_akhir]

    # Tampilkan kartu berjejer 4 kartu per baris
    for awal_baris in range(0, len(kartu_halaman_ini), 4):
        kartu_sebaris = kartu_halaman_ini[awal_baris : awal_baris + 4]
        daftar_kolom = st.columns(4)

        for nomor in range(len(kartu_sebaris)):
            kolom = daftar_kolom[nomor]
            kartu = kartu_sebaris[nomor]
            id_kartu = kartu["id"]

            with kolom:
                jumlah_punya = data_app.progres.koleksi[id_kartu]
                tampilkan_kotak_kartu(kartu, jumlah=jumlah_punya)

                tombol_detail, tombol_deck = st.columns(2)
                if tombol_detail.button("Detail", key=f"det_{id_kartu}", width="stretch"):
                    st.session_state["id_kartu_detail"] = id_kartu
                    st.rerun()

                if tombol_deck.button(
                    "+ Deck",
                    key=f"add_{id_kartu}",
                    help=f"Tambah ke {data_app.progres.deck_aktif}",
                    width="stretch",
                ):
                    tambah_satu_ke_deck(data_app, kartu)

    # Pemilih halaman di bawah daftar kartu (hanya jika halamannya lebih dari 1)
    if total_halaman > 1:
        st.divider()
        tampilkan_pemilih_halaman(nomor_halaman, total_halaman)