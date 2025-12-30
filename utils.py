import pandas as pd
import qrcode
import os
from datetime import datetime
import cv2
import av

# =========================
# SETUP QR FOLDER
# =========================
def ensure_qr_folder(folder="qr_codes"):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    qr_path = os.path.join(base_dir, folder)

    if not os.path.exists(qr_path):
        os.makedirs(qr_path)

    return qr_path


# =========================
# SETUP FILE MASTER & LOG
# =========================
def setup_files():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")

    if not os.path.exists(data_dir):
        os.makedirs(data_dir)

    master_path = os.path.join(data_dir, "master.csv")
    log_path = os.path.join(data_dir, "log.csv")

    if not os.path.exists(master_path):
        pd.DataFrame(columns=[
            "kode_inventaris",
            "nama_alat",
            "lokasi",
            "status"
        ]).to_csv(master_path, index=False)

    if not os.path.exists(log_path):
        pd.DataFrame(columns=[
            "kode_inventaris",
            "nama_peminjam",
            "tanggal_pinjam",
            "tanggal_kembali"
        ]).to_csv(log_path, index=False)

    return master_path, log_path


# =========================
# LOAD INVENTORY
# =========================
def load_inventory(file_path):
    return pd.read_csv(file_path)


# =========================
# GENERATE QR CODE
# =========================
def generate_qr_codes(inventory_df):
    qr_folder = ensure_qr_folder()

    for _, row in inventory_df.iterrows():
        kode = row["kode_inventaris"]
        qr = qrcode.make(kode)
        qr.save(os.path.join(qr_folder, f"{kode}.png"))


# =========================
# PROSES SCAN
# =========================
def process_scan(kode, inventory_df):
    data = inventory_df[
        (inventory_df["kode_inventaris"] == kode) &
        (inventory_df["status"] == "tersedia")
    ]
    return not data.empty


# =========================
# TAMBAH ALAT
# =========================
def add_item(kode, nama, lokasi, inventory_file):
    df = pd.read_csv(inventory_file)
    kode = kode.strip()

    if kode in df["kode_inventaris"].values:
        return False

    new_row = {
        "kode_inventaris": kode,
        "nama_alat": nama,
        "lokasi": lokasi,
        "status": "tersedia"
    }

    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_csv(inventory_file, index=False)

    qr_folder = ensure_qr_folder()
    qrcode.make(kode).save(os.path.join(qr_folder, f"{kode}.png"))

    return True


# =========================
# UPDATE ALAT
# =========================
def update_item(kode, nama, lokasi, inventory_file):
    df = pd.read_csv(inventory_file)

    if kode not in df["kode_inventaris"].values:
        return False

    df.loc[df["kode_inventaris"] == kode, ["nama_alat", "lokasi"]] = [nama, lokasi]
    df.to_csv(inventory_file, index=False)
    return True


# =========================
# DELETE ALAT
# =========================
def delete_item(kode, inventory_file):
    df = pd.read_csv(inventory_file)

    if kode not in df["kode_inventaris"].values:
        return False

    df = df[df["kode_inventaris"] != kode]
    df.to_csv(inventory_file, index=False)
    return True


# =========================
# PEMINJAMAN
# =========================
def borrow_item(kode, peminjam, inventory_file, transaksi_file):
    inventory = pd.read_csv(inventory_file)

    if kode not in inventory["kode_inventaris"].values:
        return False

    inventory.loc[inventory["kode_inventaris"] == kode, "status"] = "dipinjam"
    inventory.to_csv(inventory_file, index=False)

    transaksi = {
        "kode_inventaris": kode,
        "nama_peminjam": peminjam,
        "tanggal_pinjam": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tanggal_kembali": "-"
    }

    df_log = pd.read_csv(transaksi_file)
    df_log = pd.concat([df_log, pd.DataFrame([transaksi])], ignore_index=True)
    df_log.to_csv(transaksi_file, index=False)

    return True


# =========================
# PENGEMBALIAN
# =========================
def return_item(kode, inventory_file, transaksi_file):
    inventory = pd.read_csv(inventory_file)
    log = pd.read_csv(transaksi_file)

    if kode not in inventory["kode_inventaris"].values:
        return False

    inventory.loc[inventory["kode_inventaris"] == kode, "status"] = "tersedia"
    inventory.to_csv(inventory_file, index=False)

    idx = log[
        (log["kode_inventaris"] == kode) &
        (log["tanggal_kembali"] == "-")
    ].index

    if not idx.empty:
        log.loc[idx, "tanggal_kembali"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log.to_csv(transaksi_file, index=False)

    return True


# =========================
# QR SCANNER PROCESSOR
# =========================
qr_detector = cv2.QRCodeDetector()

class QRVideoProcessor:
    def __init__(self):
        self.last_qr = ""

    def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
        img = frame.to_ndarray(format="bgr24")
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        data, bbox, _ = qr_detector.detectAndDecode(gray)

        if data:
            self.last_qr = data.strip()
            cv2.putText(
                img,
                f"QR: {self.last_qr}",
                (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

        return av.VideoFrame.from_ndarray(img, format="bgr24")
