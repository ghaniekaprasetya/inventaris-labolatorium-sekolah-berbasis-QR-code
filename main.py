import streamlit as st
from streamlit_webrtc import webrtc_streamer
from streamlit_autorefresh import st_autorefresh
from utils import (
    setup_files,
    load_inventory,
    process_scan,
    borrow_item,
    return_item,
    add_item,
    update_item,
    delete_item,
    QRVideoProcessor
)

st.set_page_config(
    page_title="Inventaris Lab Berbasis QR Code",
    layout="centered"
)

# =====================
# SETUP FILE (HANYA SEKALI)
# =====================
MASTER_FILE, LOG_FILE = setup_files()


st.set_page_config(
    page_title="Inventaris Lab Berbasis QR Code",
    layout="centered"
)

st.title("📦 Inventaris Laboratorium Sekolah")
st.write("Aplikasi pengelolaan inventaris dan peminjaman alat laboratorium berbasis QR Code")

menu = st.sidebar.selectbox(
    "Menu",
    [
        "📋 Data Inventaris",
        "➕ Tambah Alat",
        "✏️ Edit Alat",
        "🗑️ Hapus Alat",
        "generate",
        "📤 Peminjaman Alat",
        "📥 Pengembalian Alat"
    ]
)

# =====================
# DATA INVENTARIS
# =====================
if menu == "📋 Data Inventaris":
    st.subheader("📋 Data Alat Laboratorium")
    inventory = load_inventory(MASTER_FILE)
    st.dataframe(inventory)
    

# =====================
# TAMBAH ALAT
# =====================
elif menu == "➕ Tambah Alat":
    st.subheader("➕ Tambah Alat Laboratorium")

    kode = st.text_input("Kode Inventaris")
    nama = st.text_input("Nama Alat")
    lokasi = st.text_input("Lokasi")

    if st.button("Simpan"):
        if kode and nama and lokasi:
            if add_item(kode, nama, lokasi, MASTER_FILE):
                st.success("Data alat berhasil ditambahkan")
                st.rerun()
            else:
                st.error("Kode inventaris sudah ada")
        else:
            st.warning("Semua data wajib diisi")

# =====================
# EDIT ALAT
# =====================
elif menu == "✏️ Edit Alat":
    st.subheader("✏️ Edit Data Alat")

    kode = st.text_input("Kode Inventaris")
    nama = st.text_input("Nama Alat Baru")
    lokasi = st.text_input("Lokasi Baru")

    if st.button("Update"):
        if kode and nama and lokasi:
            if update_item(kode, nama, lokasi, MASTER_FILE):
                st.success("Data alat berhasil diperbarui")
                st.rerun()
            else:
                st.error("Kode inventaris tidak ditemukan")
        else:
            st.warning("Lengkapi semua data")

# =====================
# HAPUS ALAT
# =====================
elif menu == "🗑️ Hapus Alat":
    st.subheader("🗑️ Hapus Data Alat")

    kode = st.text_input("Kode Inventaris")

    if st.button("Hapus"):
        if kode:
            if delete_item(kode, MASTER_FILE):
                st.success("Data alat berhasil dihapus")
                st.rerun()
            else:
                st.error("Kode inventaris tidak ditemukan")
        else:
            st.warning("Masukkan kode inventaris")

# =====================
# GENERATE QR
# =====================
elif menu == "generate":
    st.subheader("🧾 Generate QR Code")

    if st.button("Generate QR Code"):
        inventory = load_inventory(MASTER_FILE)
        generate_qr_codes(inventory)

        st.success("QR Code berhasil dibuat")

# =====================
# PEMINJAMAN
# =====================
# =====================
# PEMINJAMAN
# =====================
elif menu == "📤 Peminjaman Alat":
    st.subheader("📤 Peminjaman Alat Laboratorium")

    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=500, key="qr_refresh")

    if "scanned_qr" not in st.session_state:
        st.session_state.scanned_qr = ""

    st.write("📷 Arahkan QR Code ke kamera")

    webrtc_ctx = webrtc_streamer(
        key="qr-scan",
        video_processor_factory=QRVideoProcessor,
        media_stream_constraints={"video": True, "audio": False},
        async_processing=True,
    )

    # 🔥 AMBIL HASIL QR DARI VIDEO PROCESSOR
    if webrtc_ctx and webrtc_ctx.state.playing:
        vp = webrtc_ctx.video_processor
        if vp and vp.last_qr:
            st.session_state.scanned_qr = vp.last_qr

    info_box = st.empty()

    # 🔥 TAMPILKAN HASIL QR
    if st.session_state.scanned_qr:
        inventory = load_inventory(MASTER_FILE)
        alat = inventory[inventory["kode_inventaris"] == st.session_state.scanned_qr]

        if not alat.empty:
            row = alat.iloc[0]
            info_box.success(
                f"""
                ✅ **QR Terdeteksi**
                - **Kode** : {row['kode_inventaris']}
                - **Nama Alat** : {row['nama_alat']}
                - **Lokasi** : {row['lokasi']}
                - **Status** : {row['status']}
                """
            )
        else:
            info_box.error("❌ Kode tidak ditemukan di inventaris")
    else:
        info_box.info("Menunggu QR Code...")

    nama_peminjam = st.text_input("Nama Peminjam")

    if st.button("Pinjam Alat"):
        if st.session_state.scanned_qr and nama_peminjam:
            if process_scan(st.session_state.scanned_qr, inventory):
                borrow_item(
                    st.session_state.scanned_qr,
                    nama_peminjam,
                    MASTER_FILE,
                    LOG_FILE
                )
                st.success("✅ Alat berhasil dipinjam")
                st.session_state.scanned_qr = ""
                st.rerun()
            else:
                st.error("❌ Alat sedang dipinjam")
        else:
            st.warning("⚠️ Scan QR & isi nama peminjam")




# =====================
# PENGEMBALIAN
# =====================
elif menu == "📥 Pengembalian Alat":
    st.subheader("📥 Pengembalian Alat Laboratorium")

    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=500, key="qr_return_refresh")

    # =====================
    # INIT SESSION
    # =====================
    if "scanned_qr" not in st.session_state:
        st.session_state.scanned_qr = ""

    st.write("📷 Arahkan QR Code ke kamera")

    # =====================
    # WEBCAM QR SCAN
    # =====================
    webrtc_ctx = webrtc_streamer(
        key="qr-return",
        video_processor_factory=QRVideoProcessor,
        media_stream_constraints={"video": True, "audio": False},
        async_processing=True,
    )

    # =====================
    # AMBIL HASIL QR
    # =====================
    if webrtc_ctx and webrtc_ctx.state.playing:
        vp = webrtc_ctx.video_processor
        if vp and vp.last_qr and vp.last_qr != st.session_state.scanned_qr:
            st.session_state.scanned_qr = vp.last_qr

    # =====================
    # TAMPILKAN HASIL
    # =====================
    if st.session_state.scanned_qr:
        inventory_latest = load_inventory(MASTER_FILE)

        alat = inventory_latest[
            inventory_latest["kode_inventaris"] == st.session_state.scanned_qr
        ]

        if not alat.empty:
            row = alat.iloc[0]

            status = row["status"].strip().lower()

            st.success(
                f"""
                ✅ **QR Terdeteksi**
                - **Kode** : {row['kode_inventaris']}
                - **Nama Alat** : {row['nama_alat']}
                - **Lokasi** : {row['lokasi']}
                - **Status** : {status}
                """
            )

            # =====================
            # TOMBOL PENGEMBALIAN
            # =====================
            if status == "dipinjam":
                if st.button("🔁 Kembalikan Alat"):
                    return_item(
                        kode=st.session_state.scanned_qr,
                        inventory_file=MASTER_FILE,
                        transaksi_file=LOG_FILE
                    )
                    st.success("✅ Alat berhasil dikembalikan")
                    st.session_state.scanned_qr = ""
                    st.rerun()
            else:
                st.info("ℹ️ Alat sudah tersedia")

        else:
            st.error("❌ Kode tidak ditemukan di inventaris")

    else:
        st.info("Menunggu QR Code...")



