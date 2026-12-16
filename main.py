"""Điểm khởi chạy WiIELTS: python main.py [duong_dan_file_json]."""
import os
import shutil
import sys

THU_MUC = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
THU_MUC_APP = os.path.join(THU_MUC, "app")
if THU_MUC_APP not in sys.path:
    sys.path.insert(0, THU_MUC_APP)

from exceptions import FileDuLieuError
from utils import duong_dan_tai_nguyen, ghi_log


def _chuan_bi_duong_dan_mac_dinh():
    """Tạo dữ liệu mặc định khi chạy bản đóng gói nếu chưa có."""
    duong_dan = os.path.join(THU_MUC, "data", "trung_tam.json")
    if not os.path.exists(duong_dan) and getattr(sys, "frozen", False):
        nguon = duong_dan_tai_nguyen("data", "trung_tam.json")
        if os.path.exists(nguon):
            os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
            shutil.copy2(nguon, duong_dan)
    return duong_dan


def main(argv):
    if sys.version_info < (3, 8):
        print("Cần Python 3.8 trở lên.", file=sys.stderr)
        return 1
    try:
        from gui import UngDung
    except ImportError as loi:
        print(f"Thiếu Tkinter hoặc module giao diện: {loi}", file=sys.stderr)
        return 2
    duong_dan = argv[1] if len(argv) > 1 else _chuan_bi_duong_dan_mac_dinh()
    try:
        app = UngDung(duong_dan)
    except FileDuLieuError as loi:
        ghi_log("KHOI_DONG", str(loi))
        print(f"Không mở được dữ liệu: {loi}", file=sys.stderr)
        return 3
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
