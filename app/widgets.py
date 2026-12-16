"""Widget tự xây dựng: DateEntry (chọn ngày), GradeBadge (huy hiệu xếp loại), BieuDoCot (biểu đồ Canvas)."""
import calendar
import math
import tkinter as tk
from datetime import date
from tkinter import ttk

from exceptions import DuLieuKhongHopLeError
from theme import BANG_MAU
from utils import format_date, parse_date


class DateEntry(ttk.Frame):
    """Ô nhập ngày dd/mm/yyyy kèm nút mở lịch chọn ngày (không phụ thuộc thư viện ngoài)."""

    def __init__(self, master, value=None, width=12, style="Card.TFrame"):
        super().__init__(master, style=style)
        self._var = tk.StringVar(value=format_date(value) if value else format_date(date.today()))
        ttk.Entry(self, textvariable=self._var, width=width).pack(side="left")
        ttk.Button(self, text="▾", width=3, command=self._mo_lich).pack(side="left", padx=(2, 0))

    def get(self):
        return self._var.get().strip()

    def get_date(self):
        return parse_date(self.get())

    def set(self, value):
        self._var.set(format_date(value) if value else "")

    def _mo_lich(self):
        try:
            hien_tai = self.get_date()
        except DuLieuKhongHopLeError:
            hien_tai = date.today()
        _LichChon(self, hien_tai, self.set)


class _LichChon(tk.Toplevel):
    def __init__(self, master, ngay, callback):
        super().__init__(master)
        self.title("Chọn ngày")
        self.resizable(False, False)
        self.configure(bg=BANG_MAU["nen"])
        self.transient(master.winfo_toplevel())
        self._nam, self._thang, self._callback = ngay.year, ngay.month, callback
        dau = ttk.Frame(self)
        dau.pack(fill="x", padx=6, pady=6)
        ttk.Button(dau, text="◀", width=3, command=lambda: self._doi_thang(-1)).pack(side="left")
        self._nhan = ttk.Label(
            dau, anchor="center", width=16,
            foreground=BANG_MAU["navy"], font=("Segoe UI", 9, "bold")
        )
        self._nhan.pack(side="left", expand=True)
        ttk.Button(dau, text="▶", width=3, command=lambda: self._doi_thang(1)).pack(side="left")
        self._luoi = ttk.Frame(self)
        self._luoi.pack(padx=6, pady=(0, 6))
        self._ve()

    def _doi_thang(self, d):
        thang = self._thang + d
        if thang > 12:
            self._nam, thang = self._nam + 1, 1
        elif thang < 1:
            self._nam, thang = self._nam - 1, 12
        self._thang = thang
        self._ve()

    def _ve(self):
        for w in self._luoi.winfo_children():
            w.destroy()
        self._nhan.config(text=f"Tháng {self._thang}/{self._nam}")
        for c, t in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "CN"]):
            ttk.Label(
                self._luoi, text=t, width=4, anchor="center",
                foreground=BANG_MAU["chinh"], font=("Segoe UI", 8, "bold")
            ).grid(row=0, column=c)
        for r, tuan in enumerate(calendar.monthcalendar(self._nam, self._thang), start=1):
            for c, ngay in enumerate(tuan):
                if ngay:
                    ttk.Button(self._luoi, text=str(ngay), width=4,
                               command=lambda n=ngay: self._chon(n)).grid(row=r, column=c)

    def _chon(self, ngay):
        self._callback(date(self._nam, self._thang, ngay))
        self.destroy()



class GradeBadge(tk.Canvas):
    """Huy hiệu xếp loại bo tròn, đổi màu theo xếp loại."""
    MAU = {
        "Xuất sắc": BANG_MAU["xanh_la_dam"],
        "Giỏi": BANG_MAU["chinh"],
        "Khá": BANG_MAU["vang"],
        "Trung bình": BANG_MAU["cam"],
        "Yếu": BANG_MAU["do"],
        "Chưa có điểm": BANG_MAU["chu_phu"]
    }

    def __init__(self, master, width=190, height=40, bg=BANG_MAU["trang"]):
        super().__init__(
            master,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0
        )

        # Không sử dụng self._w vì Tkinter đã dùng tên này
        self._rong = width
        self._cao = height

        self.dat_xep_loai("Chưa có điểm", None)

    def dat_xep_loai(self, xep_loai, diem=None):
        self.delete("all")

        mau = self.MAU.get(
            xep_loai,
            self.MAU["Chưa có điểm"]
        )

        w, h = self._rong, self._cao

        self.create_oval(
            2, 2, h - 2, h - 2,
            fill=mau, outline=mau
        )

        self.create_oval(
            w - h + 2, 2, w - 2, h - 2,
            fill=mau, outline=mau
        )

        self.create_rectangle(
            h / 2, 2, w - h / 2, h - 2,
            fill=mau, outline=mau
        )

        chu = (
            xep_loai
            if diem is None
            else f"{xep_loai} ({diem:.2f})"
        )
        mau_chu = BANG_MAU["chu_chinh"] if xep_loai == "Khá" else BANG_MAU["trang"]

        self.create_text(
            w / 2,
            h / 2,
            text=chu,
            fill=mau_chu,
            font=("Segoe UI", 11, "bold")
        )

class BieuDoCot(tk.Canvas):
    """Biểu đồ cột vẽ bằng Canvas, tự vẽ lại khi đổi kích thước cửa sổ."""

    def __init__(self, master, tieu_de="", gia_tri_toi_da=None, **kw):
        kw.setdefault("height", 210)
        kw.setdefault("bg", BANG_MAU["trang"])
        kw.setdefault("highlightthickness", 1)
        kw.setdefault("highlightbackground", BANG_MAU["vien"])
        super().__init__(master, **kw)
        self._tieu_de, self._tran = tieu_de, gia_tri_toi_da
        self._nhan, self._gia_tri = [], []
        self._mau_cot = None
        self._chu_thich = None
        self.bind("<Configure>", lambda _e: self.ve())

    def dat_du_lieu(self, nhan, gia_tri, tieu_de=None, mau_cot=None, chu_thich=None):
        self._nhan, self._gia_tri = list(nhan), list(gia_tri)
        self._mau_cot = list(mau_cot) if mau_cot is not None else None
        self._chu_thich = list(chu_thich) if chu_thich is not None else None
        if tieu_de is not None:
            self._tieu_de = tieu_de
        self.ve()

    @staticmethod
    def _dinh_dang_so(gt):
        if gt >= 1_000_000:
            so = gt / 1_000_000
            return f"{so:.1f}tr".replace(".0tr", "tr")
        if gt >= 10_000:
            return f"{gt / 1_000:.0f}k"
        return f"{gt:g}"

    @staticmethod
    def _xuong_dong(chu, so_ky_tu):
        """Chia nhãn thành nhiều dòng, ưu tiên ngắt ở khoảng trắng."""
        import textwrap
        return "\\n".join(textwrap.wrap(str(chu), width=max(5, so_ky_tu),
                                         break_long_words=True, break_on_hyphens=False)) or ""

    def ve(self):
        self.delete("all")
        # Luôn dùng kích thước thật của Canvas. Không ép tối thiểu 260px,
        # vì khi đó tọa độ vẽ có thể vượt khỏi vùng hiển thị và bị cắt.
        w = max(1, self.winfo_width())
        h = max(1, self.winfo_height())
        if w < 120 or h < 110:
            return

        self.create_text(w / 2, 14, text=self._tieu_de, fill=BANG_MAU["navy"],
                         font=("Segoe UI", 10, "bold"), width=max(80, w - 16))

        # Chú thích tự chia cột theo chiều rộng thực tế; nội dung ngắn gọn,
        # có giới hạn chiều rộng để không đè lên nhau.
        legend_rows = 0
        if self._chu_thich:
            so_muc = len(self._chu_thich)
            item_w = 92 if w >= 300 else 78
            per_row = max(1, min(so_muc, int((w - 16) // item_w)))
            legend_rows = math.ceil(so_muc / per_row)
            cell_w = (w - 16) / per_row
            for idx, (mau, mo_ta) in enumerate(self._chu_thich):
                row, col = divmod(idx, per_row)
                x = 8 + col * cell_w
                y = 31 + row * 17
                self.create_rectangle(x, y - 4, x + 9, y + 5, fill=mau, outline=mau)
                self.create_text(x + 14, y, text=str(mo_ta), anchor="w",
                                 width=max(45, cell_w - 19),
                                 fill=BANG_MAU["chu_phu"], font=("Segoe UI", 7))

        tren = 34 + legend_rows * 17
        trai = min(48, max(34, int(w * 0.15)))
        phai = 8
        duoi = 50
        if not self._nhan or not any(self._gia_tri):
            self.create_text(w / 2, h / 2, text="Chưa có dữ liệu",
                             fill=BANG_MAU["chu_phu"])
            return

        vung_w = max(20, w - trai - phai)
        vung_h = max(20, h - tren - duoi)
        y_day = h - duoi
        lon_nhat = max(self._gia_tri) if self._gia_tri else 0
        tran = self._tran or max(1, math.ceil(lon_nhat))
        if tran <= 10:
            buoc = max(1, math.ceil(tran / 5))
            cac_muc = list(range(0, int(tran) + 1, buoc))
            if not cac_muc or cac_muc[-1] != tran:
                cac_muc.append(tran)
        else:
            cac_muc = [round(tran * i / 4) for i in range(5)]

        for v in cac_muc:
            y = y_day - v / tran * vung_h
            self.create_line(trai, y, w - phai, y, fill=BANG_MAU["xanh_nhat"])
            self.create_text(trai - 5, y, text=self._dinh_dang_so(v), anchor="e",
                             fill=BANG_MAU["chu_phu"], font=("Segoe UI", 7))
        self.create_line(trai, tren, trai, y_day, fill=BANG_MAU["vien"])
        self.create_line(trai, y_day, w - phai, y_day, fill=BANG_MAU["vien"])

        rong_o = vung_w / max(1, len(self._nhan))
        rong_cot = max(5, min(56, rong_o * 0.58))
        for i, (nhan, gt) in enumerate(zip(self._nhan, self._gia_tri)):
            x0 = trai + i * rong_o + (rong_o - rong_cot) / 2
            y0 = y_day - max(0, gt) / tran * vung_h
            mau = (self._mau_cot[i] if self._mau_cot and i < len(self._mau_cot)
                   else GradeBadge.MAU.get(nhan, BANG_MAU["chinh"]))
            self.create_rectangle(x0, y0, x0 + rong_cot, y_day, fill=mau, outline=mau)
            self.create_text(x0 + rong_cot / 2, max(tren + 5, y0 - 8),
                             text=self._dinh_dang_so(gt), fill=BANG_MAU["chu_chinh"],
                             font=("Segoe UI", 8, "bold"))
            # Nhãn được ngắt dòng theo chiều rộng ô, không vượt ra ngoài Canvas.
            so_ky_tu = max(4, int(max(24, rong_o - 4) / 6))
            label = self._xuong_dong(nhan, so_ky_tu)
            self.create_text(x0 + rong_cot / 2, y_day + 4, text=label,
                             width=max(24, rong_o - 4), justify="center", anchor="n",
                             fill=BANG_MAU["chu_chinh"], font=("Segoe UI", 7))

