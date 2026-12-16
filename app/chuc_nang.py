import os
import tkinter as tk
from datetime import date, datetime
from tkinter import filedialog, messagebox, ttk

import storage
from exceptions import DuLieuKhongHopLeError, RangBuocError, TrungTamError
from models import (
    CHUNG_CHI,
    KHOA_THEO_LOAI,
    TEN_TRUNG_TAM,
    TRANG_THAI_KHOA,
    TRANG_THAI_LOP,
    TRINH_DO_KHOA,
    GiaoVien,
    HocVien,
    LopHoc,
    tao_khoa
)
from theme import BANG_MAU
from utils import (
    NHAN_XEP_LOAI,
    chuyen_so,
    dinh_dang_tien,
    format_date,
    parse_date
)
from widgets import BieuDoCot, DateEntry, GradeBadge


TAG_XEP_LOAI = {
    "Xuất sắc": "xl_xuat_sac",
    "Giỏi": "xl_gioi",
    "Khá": "xl_kha",
    "Trung bình": "xl_tb",
    "Yếu": "xl_yeu",
    "Chưa có điểm": "xl_chua",
}

CHU_THICH_3_MAU = [
    (BANG_MAU["chinh"], "Tích cực"),
    (BANG_MAU["vang"], "Trung gian"),
    (BANG_MAU["do"], "Cần chú ý"),
]


def cau_hinh_tag_xep_loai(tree):
    """Đồng bộ màu sắc xếp loại trên Treeview với GradeBadge và biểu đồ."""
    tree.tag_configure("xl_xuat_sac", foreground=BANG_MAU["xanh_la_dam"])
    tree.tag_configure("xl_gioi", foreground=BANG_MAU["chinh"])
    tree.tag_configure("xl_kha", foreground="#B45309")
    tree.tag_configure("xl_tb", foreground="#C2410C")
    tree.tag_configure("xl_yeu", foreground=BANG_MAU["do"])
    tree.tag_configure("xl_chua", foreground=BANG_MAU["chu_phu"])


def cau_hinh_tag_hoc_phi(tree):
    """Đồng bộ màu trạng thái công nợ: Đỏ (còn nợ), Cam (1 phần), Xanh lá (đủ)."""
    tree.tag_configure("no", foreground=BANG_MAU["do"])
    tree.tag_configure("mot_phan", foreground="#C2410C")
    tree.tag_configure("du", foreground=BANG_MAU["thanh_cong"])


def nhan_trang_thai_hoc_phi(trang_thai):
    return {
        "du": "✔ Đã thanh toán",
        "mot_phan": "◐ Thanh toán 1 phần",
        "no": "● Còn nợ học phí",
    }.get(trang_thai, "● Còn nợ học phí")


def lay_ma(chuoi):
    """Tách mã từ chuỗi combobox dạng 'MA - Tên'."""
    return chuoi.split(" - ")[0].strip() if chuoi else ""


def nhan_doi_tuong(doi_tuong):
    return f"{doi_tuong.ma} - {getattr(doi_tuong, 'ten', None) or doi_tuong.ho_ten}"


def khop(tu_khoa, *chuoi):
    return tu_khoa in " ".join(str(c) for c in chuoi).lower()


class Truong:
    """Mô tả một trường nhập của form."""

    def __init__(self, khoa, nhan, kieu="text", gia_tri="", chi_doc=False, danh_sach=()):
        self.khoa, self.nhan, self.kieu = khoa, nhan, kieu
        self.gia_tri, self.chi_doc, self.danh_sach = gia_tri, chi_doc, list(danh_sach)


class CrudTab(ttk.Frame):
    """Tab CRUD tổng quát: bảng Treeview bên trái, form + nút bên phải.
    Lớp con ghi đè các phương thức lay_dong, nap_form, tao_doi_tuong, them, cap_nhat, xoa, ma_moi."""
    TIEU_DE_FORM = "Thông tin"

    def __init__(self, master, app, cot, truong):
        super().__init__(master, padding=8)
        self.app, self.truong = app, truong
        self.bien, self.o_nhap, self.combo = {}, {}, {}

        # Hai khu vực nằm trong Panedwindow để người dùng kéo thanh chia.
        self.pane = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        self.pane.pack(fill="both", expand=True)
        trai = ttk.Frame(self.pane)
        self.pane.add(trai, weight=4)
        tim = ttk.Frame(trai)
        tim.pack(fill="x", pady=(0, 6))
        ttk.Label(tim, text="Tìm kiếm:").pack(side="left")
        self.tim_var = tk.StringVar()
        ttk.Entry(tim, textvariable=self.tim_var, width=30).pack(side="left", padx=6)
        self.tim_var.trace_add("write", lambda *_: self.lam_moi())

        khung = ttk.Frame(trai)
        khung.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(khung, columns=[c[0] for c in cot], show="headings", selectmode="browse")
        for ma_cot, tieu_de, rong in cot:
            self.tree.heading(ma_cot, text=tieu_de)
            self.tree.column(ma_cot, width=rong, anchor="w")
        thanh = ttk.Scrollbar(khung, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=thanh.set)
        self.tree.pack(side="left", fill="both", expand=True)
        thanh.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._khi_chon)

        phai = ttk.LabelFrame(self.pane, text="  " + self.TIEU_DE_FORM + "  ", padding=14)
        phai.configure(width=390)
        self.pane.add(phai, weight=1)
        phai.grid_columnconfigure(1, weight=1)
        for i, t in enumerate(truong):
            ttk.Label(phai, text=t.nhan + ":", style="Card.TLabel").grid(row=i, column=0, sticky="w", pady=4)
            if t.kieu == "date":
                w = DateEntry(phai, t.gia_tri or None)
                self.o_nhap[t.khoa] = w
            else:
                bien = tk.StringVar(value=t.gia_tri)
                self.bien[t.khoa] = bien
                if t.kieu == "combo":
                    w = ttk.Combobox(phai, textvariable=bien, values=t.danh_sach, width=28, state="readonly")
                    self.combo[t.khoa] = w
                else:
                    w = ttk.Entry(phai, textvariable=bien, width=30,
                                  state="readonly" if t.chi_doc else "normal")
            w.grid(row=i, column=1, sticky="ew", pady=4, padx=(10, 0))
        nut = ttk.Frame(phai, style="Card.TFrame")
        nut.grid(row=len(truong), column=0, columnspan=2, sticky="ew", pady=(12, 0))
        for col in range(2):
            nut.columnconfigure(col, weight=1, uniform="btn")
        self._tao_cac_nut(nut)
        self.khung_phu = ttk.Frame(phai, style="Card.TFrame")
        self.khung_phu.grid(row=len(truong) + 1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.lam_trong()

    def _tao_cac_nut(self, nut):
        for i, (chu, lenh, kieu_nut) in enumerate((
            ("＋  Thêm", self._them, "Primary.TButton"),
            ("✓  Cập nhật", self._cap_nhat, "TButton"),
            ("⌫  Xóa", self._xoa, "Danger.TButton"),
            ("↺  Làm trống", self.lam_trong, "TButton"),
        )):
            ttk.Button(nut, text=chu, command=lenh, style=kieu_nut).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=3, pady=3
            )

    # ------------------------------------------------ đọc/ghi giá trị form
    def doc_form(self):
        return {t.khoa: (self.o_nhap[t.khoa].get() if t.kieu == "date" else self.bien[t.khoa].get().strip())
                for t in self.truong}

    def dat_form(self, d):
        for t in self.truong:
            gia_tri = d.get(t.khoa, t.gia_tri)
            if t.kieu == "date":
                self.o_nhap[t.khoa].set(gia_tri or format_date(date.today()))
            else:
                self.bien[t.khoa].set("" if gia_tri is None else str(gia_tri))

    def lam_trong(self):
        if self.tree.selection():
            self.tree.selection_remove(self.tree.selection())
        self.dat_form({t.khoa: t.gia_tri for t in self.truong})
        if "ma" in self.bien:
            self.bien["ma"].set("(tự sinh)")

    def ma_dang_chon(self):
        sel = self.tree.selection()
        if not sel:
            raise RangBuocError("Hãy chọn một dòng trong bảng trước.")
        return sel[0]

    def _khi_chon(self, _event=None):
        sel = self.tree.selection()
        if sel:
            self.dat_form(self.nap_form(sel[0]))

    def lam_moi(self):
        dang_chon = self.tree.selection()
        self.cap_nhat_combo()
        self.tree.delete(*self.tree.get_children())
        tu_khoa = self.tim_var.get().strip().lower()
        for item in self.lay_dong(tu_khoa):
            if len(item) == 3:
                iid, gia_tri, tags = item
            else:
                iid, gia_tri = item
                tags = ()
            self.tree.insert("", "end", iid=iid, values=gia_tri, tags=tags)
        if dang_chon and self.tree.exists(dang_chon[0]):
            self.tree.selection_set(dang_chon[0])

    # --------------------------------------------------------- hành động
    def _them(self):
        def tac_vu():
            doi_tuong = self.tao_doi_tuong(self.doc_form(), self.ma_moi())
            self.them(doi_tuong)
            self.lam_trong()
            return f"Đã thêm {doi_tuong.ma}"
        self.app.thuc_hien(tac_vu)

    def _cap_nhat(self):
        def tac_vu():
            ma = self.ma_dang_chon()
            self.cap_nhat(self.tao_doi_tuong(self.doc_form(), ma))
            return f"Đã cập nhật {ma}"
        self.app.thuc_hien(tac_vu)

    def _xoa(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Xóa", "Hãy chọn một dòng trong bảng trước.")
            return
        if not messagebox.askyesno("Xác nhận", f"Xóa {sel[0]}?"):
            return

        def tac_vu():
            self.xoa(sel[0])
            self.lam_trong()
            return f"Đã xóa {sel[0]}"
        self.app.thuc_hien(tac_vu)

    # ---------------------------------------- các hook cho lớp con ghi đè
    def cap_nhat_combo(self):
        pass

    def lay_dong(self, tu_khoa):
        raise NotImplementedError

    def nap_form(self, ma):
        raise NotImplementedError

    def tao_doi_tuong(self, form, ma):
        raise NotImplementedError

    def ma_moi(self):
        raise NotImplementedError

    def them(self, doi_tuong):
        raise NotImplementedError

    def cap_nhat(self, doi_tuong):
        raise NotImplementedError

    def xoa(self, ma):
        raise NotImplementedError


class HocVienTab(CrudTab):
    TIEU_DE_FORM = "Học viên"

    def __init__(self, master, app):
        super().__init__(master, app,
                         [("ma", "Mã", 65), ("ho_ten", "Họ tên", 160), ("ngay_sinh", "Ngày sinh", 88),
                          ("sdt", "Điện thoại", 96), ("email", "Email", 150), ("so_lop", "Số lớp", 52),
                          ("diem_tb", "Điểm TB", 65), ("xep_loai", "Xếp loại", 100)],
                         [Truong("ma", "Mã", chi_doc=True), Truong("ho_ten", "Họ tên"),
                          Truong("ngay_sinh", "Ngày sinh", "date", "01/01/2005"),
                          Truong("sdt", "Điện thoại"), Truong("email", "Email")])
        cau_hinh_tag_xep_loai(self.tree)
        ttk.Button(self.khung_phu, text="Nhập từ CSV…", command=self._nhap_csv).pack(side="left", padx=2)
        ttk.Button(self.khung_phu, text="Xuất CSV…", command=self._xuat_csv).pack(side="left", padx=2)

    def lay_dong(self, tu_khoa):
        sv = self.app.service
        for hv in sorted(sv.hoc_vien.values(), key=lambda h: h.ma):
            tb, xl = sv.xep_loai_hoc_vien(hv.ma)
            if khop(tu_khoa, hv.ma, hv.ho_ten, hv.sdt, hv.email, xl):
                so_lop = sum(1 for dk in sv.dang_ky.values() if dk.ma_hv == hv.ma)
                yield hv.ma, (
                    hv.ma, hv.ho_ten, format_date(hv.ngay_sinh), hv.sdt, hv.email,
                    so_lop, "" if tb is None else f"{tb:.2f}", xl
                ), (TAG_XEP_LOAI.get(xl, "xl_chua"),)

    def nap_form(self, ma):
        hv = self.app.service.lay_hoc_vien(ma)
        return {"ma": hv.ma, "ho_ten": hv.ho_ten, "ngay_sinh": format_date(hv.ngay_sinh),
                "sdt": hv.sdt, "email": hv.email}

    def tao_doi_tuong(self, f, ma):
        return HocVien(ma, f["ho_ten"], f["ngay_sinh"], f["sdt"], f["email"])

    def ma_moi(self):
        return self.app.service.ma_hoc_vien_moi()

    def them(self, doi_tuong):
        self.app.service.them_hoc_vien(doi_tuong)

    def cap_nhat(self, doi_tuong):
        self.app.service.cap_nhat_hoc_vien(doi_tuong)

    def xoa(self, ma):
        self.app.service.xoa_hoc_vien(ma)

    def _nhap_csv(self):
        duong_dan = filedialog.askopenfilename(title="Chọn file CSV học viên",
                                               filetypes=[("CSV", "*.csv"), ("Tất cả", "*.*")])
        if not duong_dan:
            return

        def tac_vu():
            ok, loi = storage.nhap_hoc_vien_csv(self.app.service, duong_dan)
            if loi:
                messagebox.showwarning("Một số dòng bị bỏ qua",
                                       f"Nhập thành công {ok} dòng.\n\n" + "\n".join(loi[:15]))
            return f"Nhập CSV: {ok} thành công, {len(loi)} lỗi"
        self.app.thuc_hien(tac_vu)

    def _xuat_csv(self):
        duong_dan = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="hoc_vien.csv",
                                                 filetypes=[("CSV", "*.csv")])
        if duong_dan:
            self.app.thuc_hien(lambda: (storage.xuat_hoc_vien_csv(self.app.service, duong_dan),
                                        f"Đã xuất {duong_dan}")[1], luu=False)


class GiaoVienTab(CrudTab):
    TIEU_DE_FORM = "Giáo viên"

    def __init__(self, master, app):
        super().__init__(master, app,
                         [("ma", "Mã", 70), ("ho_ten", "Họ tên", 160), ("ngay_sinh", "Ngày sinh", 90),
                          ("sdt", "Điện thoại", 100), ("chuyen_mon", "Chuyên môn", 110),
                          ("luong_gio", "Lương/giờ", 90), ("so_lop", "Số lớp", 55)],
                         [Truong("ma", "Mã", chi_doc=True), Truong("ho_ten", "Họ tên"),
                          Truong("ngay_sinh", "Ngày sinh", "date", "01/01/1990"),
                          Truong("sdt", "Điện thoại"), Truong("email", "Email"),
                          Truong("chuyen_mon", "Chuyên môn"), Truong("luong_gio", "Lương/giờ (đ)", gia_tri="0")])

    def lay_dong(self, tu_khoa):
        sv = self.app.service
        for gv in sorted(sv.giao_vien.values(), key=lambda g: g.ma):
            if khop(tu_khoa, gv.ma, gv.ho_ten, gv.sdt, gv.chuyen_mon):
                so_lop = sum(1 for lop in sv.lop_hoc.values() if lop.ma_gv == gv.ma)
                yield gv.ma, (gv.ma, gv.ho_ten, format_date(gv.ngay_sinh), gv.sdt, gv.chuyen_mon,
                              dinh_dang_tien(gv.luong_gio), so_lop)

    def nap_form(self, ma):
        gv = self.app.service.lay_giao_vien(ma)
        d = gv.to_dict()
        d["luong_gio"] = f"{gv.luong_gio:.0f}"
        return d

    def tao_doi_tuong(self, f, ma):
        return GiaoVien(ma, f["ho_ten"], f["ngay_sinh"], f["sdt"], f["email"],
                        f["chuyen_mon"], f["luong_gio"] or 0)

    def ma_moi(self):
        return self.app.service.ma_giao_vien_moi()

    def them(self, doi_tuong):
        self.app.service.them_giao_vien(doi_tuong)

    def cap_nhat(self, doi_tuong):
        self.app.service.cap_nhat_giao_vien(doi_tuong)

    def xoa(self, ma):
        self.app.service.xoa_giao_vien(ma)


class KhoaHocTab(CrudTab):
    TIEU_DE_FORM = "Khóa học"

    def __init__(self, master, app):
        super().__init__(master, app,
                         [("ma", "Mã khóa", 68), ("ten", "Tên khóa học", 175), ("trinh_do", "Trình độ", 125),
                          ("so_buoi", "Số buổi", 62), ("hoc_phi", "Học phí", 105),
                          ("trang_thai", "Trạng thái", 105), ("so_hv", "Số HV", 58)],
                         [Truong("ma", "Mã khóa học", chi_doc=True),
                          Truong("ten", "Tên khóa học"),
                          Truong("loai", "Loại khóa", "combo", "Cơ bản", danh_sach=list(KHOA_THEO_LOAI)),
                          Truong("trinh_do", "Trình độ", "combo", TRINH_DO_KHOA[0], danh_sach=TRINH_DO_KHOA),
                          Truong("so_buoi", "Số buổi học", gia_tri="30"),
                          Truong("hoc_phi_co_ban", "Học phí cơ bản (đ)", gia_tri="3000000"),
                          Truong("phu_phi", "Phụ phí tài liệu/thi thử (đ)", gia_tri="0"),
                          Truong("chung_chi", "Chứng chỉ (luyện thi)", "combo", "IELTS", danh_sach=CHUNG_CHI),
                          Truong("trang_thai", "Trạng thái", "combo", TRANG_THAI_KHOA[0], danh_sach=TRANG_THAI_KHOA)])

    def _tao_cac_nut(self, nut):
        nut_ds = [
            ("＋  Thêm", self._them, "Primary.TButton"),
            ("✎  Sửa", self._cap_nhat, "TButton"),
            ("⌫  Xóa", self._xoa, "Danger.TButton"),
            ("↺  Làm trống", self.lam_trong, "TButton"),
            ("👁  Xem chi tiết", self._xem_chi_tiet, "TButton"),
            ("✓  Đăng ký", self._mo_dang_ky_khoa, "Primary.TButton"),
        ]
        for i, (chu, lenh, kieu_nut) in enumerate(nut_ds):
            ttk.Button(nut, text=chu, command=lenh, style=kieu_nut).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=3, pady=3
            )

    def lay_dong(self, tu_khoa):
        sv = self.app.service
        for k in sorted(sv.khoa_hoc.values(), key=lambda x: x.ma):
            trinh_do = k.trinh_do_hien_thi
            if khop(tu_khoa, k.ma, k.ten, k.LOAI, trinh_do, k.trang_thai):
                so_hv = sv.so_hoc_vien_khoa(k.ma)
                yield k.ma, (
                    k.ma, k.ten, trinh_do, k.so_buoi,
                    dinh_dang_tien(k.tinh_hoc_phi()), k.trang_thai, so_hv
                )

    def nap_form(self, ma):
        k = self.app.service.lay_khoa(ma)
        return {"ma": k.ma, "ten": k.ten, "loai": k.LOAI, "trinh_do": k.trinh_do_hien_thi,
                "so_buoi": k.so_buoi, "hoc_phi_co_ban": f"{k.hoc_phi_co_ban:.0f}",
                "phu_phi": f"{k.phu_phi:.0f}", "chung_chi": getattr(k, "chung_chi", "IELTS"),
                "trang_thai": k.trang_thai}

    def tao_doi_tuong(self, f, ma):
        return tao_khoa(
            f["loai"], ma, f["ten"], f["so_buoi"], f["hoc_phi_co_ban"],
            f["phu_phi"] or 0, f["chung_chi"], f["trinh_do"], f["trang_thai"]
        )

    def ma_moi(self):
        return self.app.service.ma_khoa_moi()

    def them(self, doi_tuong):
        self.app.service.them_khoa(doi_tuong)

    def cap_nhat(self, doi_tuong):
        self.app.service.cap_nhat_khoa(doi_tuong)

    def xoa(self, ma):
        self.app.service.xoa_khoa(ma)

    def _xem_chi_tiet(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Xem chi tiết", "Hãy chọn một khóa học trong bảng trước.")
            return
        sv = self.app.service
        k = sv.lay_khoa(sel[0])
        cua_so = tk.Toplevel(self)
        cua_so.title(f"Chi tiết khóa học {k.ma}")
        cua_so.geometry("680x440")
        cua_so.configure(bg=BANG_MAU["nen"])
        cua_so.transient(self.winfo_toplevel())

        khung = ttk.LabelFrame(cua_so, text=f"  {k.ma} - {k.ten}  ", padding=14)
        khung.pack(fill="x", padx=14, pady=(12, 8))
        thong_tin = [
            ("Loại khóa:", k.LOAI), ("Trình độ:", k.trinh_do_hien_thi),
            ("Số buổi học:", f"{k.so_buoi} buổi"), ("Học phí cơ bản:", dinh_dang_tien(k.hoc_phi_co_ban)),
            ("Phụ phí:", k.mo_ta_phu_phi()), ("Học phí thực tế:", dinh_dang_tien(k.tinh_hoc_phi())),
            ("Trạng thái:", k.trang_thai), ("Số lượng học viên:", str(sv.so_hoc_vien_khoa(k.ma))),
        ]
        for idx, (nhan, gt) in enumerate(thong_tin):
            r, c = divmod(idx, 2)
            ttk.Label(khung, text=nhan, style="CardMuted.TLabel").grid(row=r, column=c * 2, sticky="w", padx=(0, 6), pady=3)
            ttk.Label(khung, text=gt, style="Card.TLabel", font=("Segoe UI", 9, "bold")).grid(
                row=r, column=c * 2 + 1, sticky="w", padx=(0, 22), pady=3
            )

        ttk.Label(cua_so, text="Các lớp thuộc khóa học:", foreground=BANG_MAU["navy"],
                  font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(4, 4))
        cot = [("ma", "Mã lớp", 70), ("ten", "Tên lớp", 170), ("gv", "Giáo viên", 130),
               ("si_so", "Sĩ số", 65), ("phong", "Phòng", 75), ("lich", "Lịch học", 140)]
        tree = ttk.Treeview(cua_so, columns=[c[0] for c in cot], show="headings", height=6)
        for mc, td, rong in cot:
            tree.heading(mc, text=td)
            tree.column(mc, width=rong, anchor="w")
        for lop in sorted(sv.lop_hoc.values(), key=lambda x: x.ma):
            if lop.ma_khoa == k.ma:
                gv = sv.giao_vien.get(lop.ma_gv)
                tree.insert("", "end", values=(
                    lop.ma, lop.ten, gv.ho_ten if gv else "?",
                    f"{sv.si_so(lop.ma)}/{lop.si_so_toi_da}", lop.phong_hoc or "Chưa xếp", lop.lich_hoc
                ))
        tree.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        ttk.Button(cua_so, text="Đóng", command=cua_so.destroy).pack(pady=(0, 12))

    def _mo_dang_ky_khoa(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Đăng ký khóa học", "Hãy chọn một khóa học trong bảng trước.")
            return
        sv = self.app.service
        k = sv.lay_khoa(sel[0])
        ds_lop = sv.lop_con_cho_cua_khoa(k.ma)
        if not ds_lop:
            messagebox.showwarning("Chưa có lớp trống", f"Khóa học '{k.ten}' hiện chưa có lớp mở còn chỗ.")
            return

        cua_so = tk.Toplevel(self)
        cua_so.title(f"Đăng ký khóa học - {k.ten}")
        cua_so.geometry("450x310")
        cua_so.resizable(False, False)
        cua_so.configure(bg=BANG_MAU["nen"])
        cua_so.transient(self.winfo_toplevel())
        cua_so.grab_set()

        card = ttk.LabelFrame(cua_so, text=f"  Đăng ký khóa: {k.ma} - {k.ten}  ", padding=16)
        card.pack(fill="both", expand=True, padx=14, pady=14)
        card.columnconfigure(1, weight=1)

        hv_var = tk.StringVar()
        lop_var = tk.StringVar()
        giam_var = tk.StringVar(value="0")

        ds_hv = [nhan_doi_tuong(h) for h in sorted(sv.hoc_vien.values(), key=lambda x: x.ma)]
        ds_lop_str = [f"{nhan_doi_tuong(l)} ({sv.si_so(l.ma)}/{l.si_so_toi_da})" for l in ds_lop]
        if ds_lop_str:
            lop_var.set(ds_lop_str[0])

        ttk.Label(card, text="Học viên:", style="Card.TLabel").grid(row=0, column=0, sticky="w", pady=6)
        ttk.Combobox(card, textvariable=hv_var, values=ds_hv, state="readonly").grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=6)
        ttk.Label(card, text="Lớp mở:", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=6)
        ttk.Combobox(card, textvariable=lop_var, values=ds_lop_str, state="readonly").grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=6)
        ttk.Label(card, text="Giảm giá (%):", style="Card.TLabel").grid(row=2, column=0, sticky="w", pady=6)
        ttk.Entry(card, textvariable=giam_var).grid(row=2, column=1, sticky="ew", padx=(8, 0), pady=6)
        ttk.Label(card, text="Học phí gốc:", style="CardMuted.TLabel").grid(row=3, column=0, sticky="w", pady=6)
        ttk.Label(card, text=dinh_dang_tien(k.tinh_hoc_phi()), style="Card.TLabel",
                  foreground=BANG_MAU["chinh"], font=("Segoe UI", 10, "bold")).grid(row=3, column=1, sticky="w", padx=(8, 0), pady=6)

        def xac_nhan():
            ma_hv = lay_ma(hv_var.get())
            ma_lop = lay_ma(lop_var.get())
            if not ma_hv:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn học viên.", parent=cua_so)
                return

            def tac_vu():
                giam = chuyen_so(giam_var.get() or 0, "Giảm giá (%)", float, 0, 100)
                dk = sv.dang_ky_lop(ma_hv, ma_lop, giam, date.today())
                cua_so.destroy()
                messagebox.showinfo("Đăng ký thành công", f"Đã tạo đăng ký {dk.ma} cho học viên {ma_hv}.")
                return f"Đã đăng ký {dk.ma} vào lớp {ma_lop}"

            self.app.thuc_hien(tac_vu)

        btns = ttk.Frame(card, style="Card.TFrame")
        btns.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        btns.columnconfigure((0, 1), weight=1)
        ttk.Button(btns, text="Xác nhận đăng ký", command=xac_nhan, style="Primary.TButton").grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(btns, text="Hủy", command=cua_so.destroy).grid(row=0, column=1, sticky="ew", padx=(4, 0))


class LopHocTab(CrudTab):
    TIEU_DE_FORM = "Lớp học"

    def __init__(self, master, app):
        super().__init__(master, app,
                         [("ma", "Mã lớp", 60), ("ten", "Tên lớp", 150), ("khoa", "Khóa học", 135),
                          ("gv", "Giáo viên", 115), ("si_so", "Sĩ số", 55),
                          ("lich", "Lịch học", 145), ("phong", "Phòng học", 80),
                          ("trang_thai", "Trạng thái", 95)],
                         [Truong("ma", "Mã lớp", chi_doc=True),
                          Truong("ten", "Tên lớp"),
                          Truong("khoa", "Khóa học", "combo"),
                          Truong("giao_vien", "Giáo viên phụ trách", "combo"),
                          Truong("si_so_toi_da", "Sĩ số tối đa", gia_tri="10"),
                          Truong("ngay_khai_giang", "Ngày khai giảng", "date"),
                          Truong("lich_hoc", "Lịch học"),
                          Truong("phong_hoc", "Phòng học", gia_tri="P.101"),
                          Truong("trang_thai", "Trạng thái lớp", "combo", TRANG_THAI_LOP[0], danh_sach=TRANG_THAI_LOP)])

    def _tao_cac_nut(self, nut):
        for i, (chu, lenh, kieu_nut) in enumerate((
            ("＋  Thêm lớp", self._them, "Primary.TButton"),
            ("✎  Sửa lớp", self._cap_nhat, "TButton"),
            ("⌫  Xóa lớp", self._xoa, "Danger.TButton"),
            ("↺  Làm trống", self.lam_trong, "TButton"),
        )):
            ttk.Button(nut, text=chu, command=lenh, style=kieu_nut).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=3, pady=3
            )
        ttk.Button(nut, text="👥  Xem danh sách học viên", command=self._xem_danh_sach_hv,
                   style="Navy.TButton").grid(row=2, column=0, columnspan=2, sticky="ew", padx=3, pady=(6, 2))

    def cap_nhat_combo(self):
        sv = self.app.service
        self.combo["khoa"]["values"] = [nhan_doi_tuong(k) for k in sorted(sv.khoa_hoc.values(), key=lambda x: x.ma)]
        self.combo["giao_vien"]["values"] = [nhan_doi_tuong(g) for g in sorted(sv.giao_vien.values(), key=lambda x: x.ma)]

    def lay_dong(self, tu_khoa):
        sv = self.app.service
        for lop in sorted(sv.lop_hoc.values(), key=lambda x: x.ma):
            khoa, gv = sv.khoa_hoc.get(lop.ma_khoa), sv.giao_vien.get(lop.ma_gv)
            ten_khoa, ten_gv = (khoa.ten if khoa else "?"), (gv.ho_ten if gv else "?")
            if khop(tu_khoa, lop.ma, lop.ten, ten_khoa, ten_gv, lop.phong_hoc, lop.trang_thai):
                yield lop.ma, (
                    lop.ma, lop.ten, ten_khoa, ten_gv, f"{sv.si_so(lop.ma)}/{lop.si_so_toi_da}",
                    lop.lich_hoc, lop.phong_hoc or "Chưa xếp", lop.trang_thai
                )

    def nap_form(self, ma):
        sv = self.app.service
        lop = sv.lay_lop(ma)
        return {"ma": lop.ma, "ten": lop.ten, "khoa": nhan_doi_tuong(sv.lay_khoa(lop.ma_khoa)),
                "giao_vien": nhan_doi_tuong(sv.lay_giao_vien(lop.ma_gv)),
                "si_so_toi_da": lop.si_so_toi_da, "ngay_khai_giang": format_date(lop.ngay_khai_giang),
                "lich_hoc": lop.lich_hoc, "phong_hoc": lop.phong_hoc or "P.101",
                "trang_thai": lop.trang_thai}

    def tao_doi_tuong(self, f, ma):
        return LopHoc(
            ma, f["ten"], lay_ma(f["khoa"]), lay_ma(f["giao_vien"]),
            f["si_so_toi_da"], f["ngay_khai_giang"], f["lich_hoc"],
            f["phong_hoc"], f["trang_thai"]
        )

    def ma_moi(self):
        return self.app.service.ma_lop_moi()

    def them(self, doi_tuong):
        self.app.service.them_lop(doi_tuong)

    def cap_nhat(self, doi_tuong):
        self.app.service.cap_nhat_lop(doi_tuong)

    def xoa(self, ma):
        self.app.service.xoa_lop(ma)

    def _xem_danh_sach_hv(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Danh sách học viên", "Hãy chọn một lớp học trong bảng trước.")
            return
        sv = self.app.service
        lop = sv.lay_lop(sel[0])
        khoa = sv.khoa_hoc.get(lop.ma_khoa)
        gv = sv.giao_vien.get(lop.ma_gv)
        ds_dk = sorted(sv.dang_ky_cua_lop(lop.ma), key=lambda x: x.ma)

        cua_so = tk.Toplevel(self)
        cua_so.title(f"Danh sách học viên - {lop.ma} ({lop.ten})")
        cua_so.geometry("820x460")
        cua_so.configure(bg=BANG_MAU["nen"])
        cua_so.transient(self.winfo_toplevel())

        top = ttk.LabelFrame(cua_so, text=f"  Lớp {lop.ma} - {lop.ten}  ", padding=12)
        top.pack(fill="x", padx=14, pady=(12, 8))
        ttk.Label(
            top,
            text=(f"Khóa: {khoa.ten if khoa else '?'}   |   Giáo viên: {gv.ho_ten if gv else '?'}   |   "
                  f"Phòng: {lop.phong_hoc or 'Chưa xếp'}   |   Sĩ số: {len(ds_dk)}/{lop.si_so_toi_da}   |   "
                  f"Trạng thái: {lop.trang_thai}"),
            style="Card.TLabel"
        ).pack(anchor="w")

        cot = [("ma_dk", "Mã ĐK", 70), ("ma_hv", "Mã HV", 70), ("ho_ten", "Học viên", 170),
               ("sdt", "SĐT", 95), ("da_dong", "Đã đóng", 95), ("cong_no", "Công nợ", 95),
               ("tt_hp", "Học phí", 130), ("diem", "Điểm TK", 65), ("xl", "Xếp loại", 85)]
        tree = ttk.Treeview(cua_so, columns=[c[0] for c in cot], show="headings")
        for mc, td, rong in cot:
            tree.heading(mc, text=td)
            tree.column(mc, width=rong, anchor="w")
        cau_hinh_tag_hoc_phi(tree)
        for dk in ds_dk:
            hv = sv.hoc_vien.get(dk.ma_hv)
            tt = sv.trang_thai_hoc_phi(dk)
            tk_ = dk.diem_tong_ket
            tree.insert("", "end", tags=(tt,), values=(
                dk.ma, dk.ma_hv, hv.ho_ten if hv else dk.ma_hv, hv.sdt if hv else "",
                dinh_dang_tien(dk.da_dong), dinh_dang_tien(dk.cong_no),
                nhan_trang_thai_hoc_phi(tt), "" if tk_ is None else f"{tk_:.2f}", dk.xep_loai
            ))
        tree.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        ttk.Button(cua_so, text="Đóng", command=cua_so.destroy).pack(pady=(0, 12))


class DangKyTab(ttk.Frame):
    """Đăng ký lớp (kiểm tra sĩ số), hủy đăng ký và theo dõi học phí, công nợ."""

    def __init__(self, master, app):
        super().__init__(master, padding=8)
        self.app = app

        dk = ttk.LabelFrame(self, text="  Đăng ký mới  ", padding=12)
        dk.pack(fill="x")
        dk.columnconfigure(1, weight=2)
        dk.columnconfigure(3, weight=2)
        dk.columnconfigure(5, weight=1)
        self.hv_var, self.lop_var, self.giam_var = tk.StringVar(), tk.StringVar(), tk.StringVar(value="0")

        ttk.Label(dk, text="Học viên:", style="Card.TLabel").grid(row=0, column=0, sticky="w", pady=4)
        self.cb_hv = ttk.Combobox(dk, textvariable=self.hv_var, width=32, state="readonly")
        self.cb_hv.grid(row=0, column=1, sticky="ew", padx=(6, 14), pady=4)

        ttk.Label(dk, text="Lớp học:", style="Card.TLabel").grid(row=0, column=2, sticky="w", pady=4)
        self.cb_lop = ttk.Combobox(dk, textvariable=self.lop_var, width=36, state="readonly")
        self.cb_lop.grid(row=0, column=3, sticky="ew", padx=(6, 14), pady=4)

        ttk.Button(dk, text="✓  Xác nhận đăng ký", command=self._dang_ky,
                   style="Primary.TButton").grid(row=0, column=4, columnspan=2, sticky="ew", padx=4, pady=4)

        ttk.Label(dk, text="Giảm giá (%):", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(dk, textvariable=self.giam_var, width=10).grid(row=1, column=1, sticky="w", padx=(6, 14), pady=4)

        ttk.Label(dk, text="Ngày đăng ký:", style="Card.TLabel").grid(row=1, column=2, sticky="w", pady=4)
        self.ngay_dk = DateEntry(dk)
        self.ngay_dk.grid(row=1, column=3, sticky="w", padx=(6, 14), pady=4)

        ttk.Button(dk, text="✖  Hủy đăng ký", command=self._huy,
                   style="Danger.TButton").grid(row=1, column=4, columnspan=2, sticky="ew", padx=4, pady=4)

        cot = [("ma", "Mã ĐK", 68), ("hv", "Học viên", 155), ("lop", "Lớp", 155), ("hoc_phi", "Học phí", 92),
               ("giam", "Giảm", 48), ("phai_dong", "Phải đóng", 92), ("da_dong", "Đã đóng", 92),
               ("cong_no", "Công nợ", 92), ("tt", "Trạng thái học phí", 145)]
        khung = ttk.Frame(self)
        khung.pack(fill="both", expand=True, pady=8)
        self.tree = ttk.Treeview(khung, columns=[c[0] for c in cot], show="headings", selectmode="browse")
        for ma_cot, tieu_de, rong in cot:
            self.tree.heading(ma_cot, text=tieu_de)
            self.tree.column(ma_cot, width=rong, anchor="w")
        cau_hinh_tag_hoc_phi(self.tree)
        thanh = ttk.Scrollbar(khung, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=thanh.set)
        self.tree.pack(side="left", fill="both", expand=True)
        thanh.pack(side="left", fill="y")

        hp = ttk.LabelFrame(self, text="  Thu học phí & Trạng thái công nợ  ", padding=10)
        hp.pack(fill="x")
        hang_1 = ttk.Frame(hp, style="Card.TFrame")
        hang_1.pack(fill="x")
        self.tien_var, self.chi_no = tk.StringVar(), tk.BooleanVar(value=False)
        ttk.Label(hang_1, text="Số tiền nộp (đ):", style="Card.TLabel").pack(side="left")
        ttk.Entry(hang_1, textvariable=self.tien_var, width=14).pack(side="left", padx=6)
        ttk.Label(hang_1, text="Ngày nộp:", style="Card.TLabel").pack(side="left")
        self.ngay_nop = DateEntry(hang_1)
        self.ngay_nop.pack(side="left", padx=6)
        ttk.Button(hang_1, text="Thu học phí", command=self._thu, style="Primary.TButton").pack(side="left", padx=4)
        ttk.Checkbutton(hang_1, text="Chỉ hiện còn nợ", variable=self.chi_no,
                        command=self.lam_moi, style="Card.TCheckbutton").pack(side="left", padx=12)
        ttk.Button(hang_1, text="Xuất công nợ CSV…", command=self._xuat_cong_no).pack(side="left", padx=4)
        self.tong_no = ttk.Label(hang_1, text="", background=BANG_MAU["trang"],
                                 foreground=BANG_MAU["do"], font=("Segoe UI", 9, "bold"))
        self.tong_no.pack(side="right")

        hang_2 = ttk.Frame(hp, style="Card.TFrame")
        hang_2.pack(fill="x", pady=(8, 0))
        self.lbl_no = ttk.Label(hang_2, text="● Còn nợ: 0", background=BANG_MAU["trang"],
                                foreground=BANG_MAU["do"], font=("Segoe UI", 9, "bold"))
        self.lbl_no.pack(side="left", padx=(0, 18))
        self.lbl_mot_phan = ttk.Label(hang_2, text="◐ Thanh toán 1 phần: 0", background=BANG_MAU["trang"],
                                      foreground=BANG_MAU["cam"], font=("Segoe UI", 9, "bold"))
        self.lbl_mot_phan.pack(side="left", padx=(0, 18))
        self.lbl_du = ttk.Label(hang_2, text="✔ Đã thanh toán: 0", background=BANG_MAU["trang"],
                                foreground=BANG_MAU["thanh_cong"], font=("Segoe UI", 9, "bold"))
        self.lbl_du.pack(side="left")

    def lam_moi(self):
        sv = self.app.service
        self.cb_hv["values"] = [nhan_doi_tuong(h) for h in sorted(sv.hoc_vien.values(), key=lambda x: x.ma)]
        self.cb_lop["values"] = [f"{nhan_doi_tuong(l)} ({sv.si_so(l.ma)}/{l.si_so_toi_da})"
                                 for l in sorted(sv.lop_hoc.values(), key=lambda x: x.ma)]
        dang_chon = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        dem = {"no": 0, "mot_phan": 0, "du": 0}
        for dk in sorted(sv.dang_ky.values(), key=lambda x: x.ma):
            tt = sv.trang_thai_hoc_phi(dk)
            dem[tt] += 1
            if self.chi_no.get() and dk.cong_no <= 0:
                continue
            hv, lop = sv.hoc_vien.get(dk.ma_hv), sv.lop_hoc.get(dk.ma_lop)
            self.tree.insert("", "end", iid=dk.ma, tags=(tt,), values=(
                dk.ma, hv.ho_ten if hv else dk.ma_hv, lop.ten if lop else dk.ma_lop,
                dinh_dang_tien(dk.hoc_phi), f"{dk.giam_gia:g}%", dinh_dang_tien(dk.phai_dong),
                dinh_dang_tien(dk.da_dong), dinh_dang_tien(dk.cong_no),
                nhan_trang_thai_hoc_phi(tt)))
        if dang_chon and self.tree.exists(dang_chon[0]):
            self.tree.selection_set(dang_chon[0])
        tong_cong_no = sv.tong_quan()["cong_no"]
        self.tong_no.config(
            text=f"Tổng công nợ: {dinh_dang_tien(tong_cong_no)}",
            foreground=BANG_MAU["do"] if tong_cong_no > 0 else BANG_MAU["thanh_cong"]
        )
        self.lbl_no.config(text=f"● Còn nợ học phí: {dem['no']}")
        self.lbl_mot_phan.config(text=f"◐ Thanh toán 1 phần: {dem['mot_phan']}")
        self.lbl_du.config(text=f"✔ Đã thanh toán: {dem['du']}")

    def _ma_dk_chon(self):
        sel = self.tree.selection()
        if not sel:
            raise RangBuocError("Hãy chọn một đăng ký trong bảng.")
        return sel[0]

    def _dang_ky(self):
        ma_hv = lay_ma(self.hv_var.get())
        ma_lop = lay_ma(self.lop_var.get())
        if not ma_hv or not ma_lop:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn đầy đủ Học viên và Lớp học trước khi xác nhận.")
            return

        def tac_vu():
            ngay = self.ngay_dk.get_date()
            giam = chuyen_so(self.giam_var.get() or 0, "Giảm giá (%)", float, 0, 100)
            dk = self.app.service.dang_ky_lop(ma_hv, ma_lop, giam, ngay)
            messagebox.showinfo(
                "Đăng ký thành công",
                f"Đã đăng ký {dk.ma} thành công!\nHọc phí phải đóng: {dinh_dang_tien(dk.phai_dong)}"
            )
            return f"Đã đăng ký {dk.ma}, học phí phải đóng {dinh_dang_tien(dk.phai_dong)}"

        self.app.thuc_hien(tac_vu)

    def _huy(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Hủy đăng ký", "Hãy chọn một đăng ký trong bảng trước khi hủy.")
            return
        ma = sel[0]
        sv = self.app.service
        dk = sv.lay_dang_ky(ma)
        hv = sv.hoc_vien.get(dk.ma_hv)
        lop = sv.lop_hoc.get(dk.ma_lop)
        ten_hv = hv.ho_ten if hv else dk.ma_hv
        ten_lop = lop.ten if lop else dk.ma_lop
        if not messagebox.askyesno(
            "Xác nhận hủy đăng ký",
            f"Bạn có chắc chắn muốn hủy đăng ký {ma}\ncủa học viên '{ten_hv}' khỏi lớp '{ten_lop}'?\n\n"
            "(Thông tin học viên vẫn được giữ nguyên trong hệ thống.)"
        ):
            return

        def tac_vu():
            sv.huy_dang_ky(ma)
            messagebox.showinfo("Thành công", f"Đã hủy đăng ký {ma} thành công.")
            return f"Đã hủy đăng ký {ma}"

        self.app.thuc_hien(tac_vu)

    def _thu(self):
        def tac_vu():
            ma = self._ma_dk_chon()
            self.app.service.thu_hoc_phi(ma, self.tien_var.get(), self.ngay_nop.get_date())
            self.tien_var.set("")
            return f"Đã thu học phí cho {ma}"
        self.app.thuc_hien(tac_vu)

    def _xuat_cong_no(self):
        duong_dan = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="cong_no.csv",
                                                 filetypes=[("CSV", "*.csv")])
        if not duong_dan:
            return
        sv = self.app.service

        def tac_vu():
            dong = [[dk.ma, dk.ma_hv, sv.hoc_vien[dk.ma_hv].ho_ten, dk.ma_lop, dk.phai_dong, dk.da_dong, dk.cong_no]
                    for dk in sv.danh_sach_cong_no()]
            storage.xuat_csv(duong_dan, ["ma_dk", "ma_hv", "ho_ten", "ma_lop", "phai_dong", "da_dong", "cong_no"], dong)
            return f"Đã xuất {len(dong)} dòng công nợ"
        self.app.thuc_hien(tac_vu, luu=False)


class DiemTab(ttk.Frame):
    """Nhập điểm, xếp loại, GradeBadge, biểu đồ Canvas và xuất chứng nhận."""

    def __init__(self, master, app):
        super().__init__(master, padding=8)
        self.app = app
        trai = ttk.Frame(self)
        trai.pack(side="left", fill="both", expand=True)
        dau = ttk.Frame(trai)
        dau.pack(fill="x")
        ttk.Label(dau, text="Chọn lớp:").pack(side="left")
        self.lop_var = tk.StringVar()
        self.cb_lop = ttk.Combobox(dau, textvariable=self.lop_var, width=45, state="readonly")
        self.cb_lop.pack(side="left", padx=6)
        self.cb_lop.bind("<<ComboboxSelected>>", lambda _e: self.lam_moi())

        cot = [("ma", "Mã ĐK", 70), ("hv", "Học viên", 160), ("gk", "Giữa kỳ (40%)", 90),
               ("ck", "Cuối kỳ (60%)", 90), ("tk", "Tổng kết", 70), ("xl", "Xếp loại", 95)]
        khung = ttk.Frame(trai)
        khung.pack(fill="both", expand=True, pady=8)
        self.tree = ttk.Treeview(khung, columns=[c[0] for c in cot], show="headings", selectmode="browse")
        for ma_cot, tieu_de, rong in cot:
            self.tree.heading(ma_cot, text=tieu_de)
            self.tree.column(ma_cot, width=rong, anchor="w")
        cau_hinh_tag_xep_loai(self.tree)
        thanh = ttk.Scrollbar(khung, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=thanh.set)
        self.tree.pack(side="left", fill="both", expand=True)
        thanh.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._khi_chon)

        form = ttk.LabelFrame(trai, text="  Nhập điểm (thang 10)  ", padding=8)
        form.pack(fill="x")
        hang_nhap = ttk.Frame(form, style="Card.TFrame")
        hang_nhap.pack(fill="x")
        self.gk_var, self.ck_var = tk.StringVar(), tk.StringVar()
        ttk.Label(hang_nhap, text="Giữa kỳ:", style="Card.TLabel").pack(side="left")
        ttk.Entry(hang_nhap, textvariable=self.gk_var, width=7).pack(side="left", padx=6)
        ttk.Label(hang_nhap, text="Cuối kỳ:", style="Card.TLabel").pack(side="left")
        ttk.Entry(hang_nhap, textvariable=self.ck_var, width=7).pack(side="left", padx=6)
        ttk.Button(hang_nhap, text="Lưu điểm", command=self._luu_diem, style="Primary.TButton").pack(side="left", padx=6)
        ttk.Button(hang_nhap, text="Xuất chứng nhận", command=self._xuat_chung_nhan).pack(side="left", padx=6)
        self.badge = GradeBadge(hang_nhap, bg=BANG_MAU["trang"])
        self.badge.pack(side="right")

        hang_mau = ttk.Frame(form, style="Card.TFrame")
        hang_mau.pack(fill="x", pady=(6, 0))
        for nhan in ("Xuất sắc", "Giỏi", "Khá", "Trung bình", "Yếu"):
            ttk.Label(
                hang_mau, text=f"● {nhan}", background=BANG_MAU["trang"],
                foreground=GradeBadge.MAU[nhan], font=("Segoe UI", 8, "bold")
            ).pack(side="left", padx=(0, 12))

        phai = ttk.Frame(self)
        phai.pack(side="right", fill="both", padx=(10, 0))
        self.bd_phan_bo = BieuDoCot(phai, "Phân bố xếp loại của lớp", width=380)
        self.bd_phan_bo.pack(fill="both", expand=True, pady=(0, 8))
        self.bd_diem = BieuDoCot(phai, "Điểm tổng kết từng học viên", gia_tri_toi_da=10, width=380)
        self.bd_diem.pack(fill="both", expand=True)

    def lam_moi(self):
        sv = self.app.service
        self.cb_lop["values"] = [nhan_doi_tuong(l) for l in sorted(sv.lop_hoc.values(), key=lambda x: x.ma)]
        dang_chon = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        ma_lop = lay_ma(self.lop_var.get())
        ds = sorted(sv.dang_ky_cua_lop(ma_lop), key=lambda x: x.ma) if ma_lop in sv.lop_hoc else []
        nhan_bd, diem_bd, mau_bd = [], [], []
        for dk in ds:
            hv = sv.hoc_vien.get(dk.ma_hv)
            ten = hv.ho_ten if hv else dk.ma_hv
            tk_ = dk.diem_tong_ket
            xl = dk.xep_loai
            self.tree.insert("", "end", iid=dk.ma, tags=(TAG_XEP_LOAI.get(xl, "xl_chua"),), values=(
                dk.ma, ten, "" if dk.diem_gk is None else dk.diem_gk,
                "" if dk.diem_ck is None else dk.diem_ck, "" if tk_ is None else f"{tk_:.2f}", xl))
            if tk_ is not None:
                nhan_bd.append(ten.split()[-1])
                diem_bd.append(tk_)
                mau_bd.append(
                    BANG_MAU["chinh"] if tk_ >= 8 else (BANG_MAU["vang"] if tk_ >= 5 else BANG_MAU["do"])
                )
        if dang_chon and self.tree.exists(dang_chon[0]):
            self.tree.selection_set(dang_chon[0])
        phan_bo = sv.phan_bo_xep_loai(ds)
        self.bd_phan_bo.dat_du_lieu(NHAN_XEP_LOAI, [phan_bo[n] for n in NHAN_XEP_LOAI])
        self.bd_diem.dat_du_lieu(nhan_bd, diem_bd, mau_cot=mau_bd, chu_thich=CHU_THICH_3_MAU)

    def _khi_chon(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        dk = self.app.service.lay_dang_ky(sel[0])
        self.gk_var.set("" if dk.diem_gk is None else dk.diem_gk)
        self.ck_var.set("" if dk.diem_ck is None else dk.diem_ck)
        self.badge.dat_xep_loai(dk.xep_loai, dk.diem_tong_ket)

    def _ma_dk_chon(self):
        sel = self.tree.selection()
        if not sel:
            raise RangBuocError("Hãy chọn một học viên trong bảng.")
        return sel[0]

    def _luu_diem(self):
        def tac_vu():
            ma = self._ma_dk_chon()
            self.app.service.nhap_diem(ma, self.gk_var.get(), self.ck_var.get())
            dk = self.app.service.lay_dang_ky(ma)
            self.badge.dat_xep_loai(dk.xep_loai, dk.diem_tong_ket)
            return f"Đã lưu điểm {ma}: {dk.xep_loai}"
        self.app.thuc_hien(tac_vu)

    def _xuat_chung_nhan(self):
        def tac_vu():
            duong_dan = self.app.service.xuat_chung_nhan(
                self._ma_dk_chon(), os.path.join(self.app.thu_muc_du_lieu, "chung_nhan"))
            messagebox.showinfo("Chứng nhận", f"Đã xuất chứng nhận:\n{duong_dan}\n\nMở file bằng trình duyệt để in.")
            return f"Đã xuất {duong_dan}"
        self.app.thuc_hien(tac_vu, luu=False)


class ThongKeTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, padding=8)
        self.app = app
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        self.trang_tong_quan = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.trang_tong_quan, text="Tổng quan")
        self.tong_quan = ttk.Label(self.trang_tong_quan, foreground=BANG_MAU["navy"],
                                   font=("Segoe UI", 10, "bold"))
        self.tong_quan.pack(anchor="w")
        giua = ttk.Frame(self.trang_tong_quan)
        giua.pack(fill="both", expand=True, pady=8)

        # Chia khu vực bằng Panedwindow: ưu tiên diện tích cho biểu đồ,
        # tránh tình trạng hai cột bị chia đôi khiến biểu đồ bị khuất.
        self.paned_tong_quan = ttk.Panedwindow(giua, orient="horizontal")
        self.paned_tong_quan.pack(fill="both", expand=True)

        trai = ttk.Frame(self.paned_tong_quan)
        phai = ttk.Frame(self.paned_tong_quan)
        self.paned_tong_quan.add(trai, weight=4)
        self.paned_tong_quan.add(phai, weight=6)
        self.paned_tong_quan.bind("<Configure>", self._can_chinh_paned, add="+")
        self._da_can_chinh_paned = False
        ttk.Label(trai, text="Thống kê theo lớp", foreground=BANG_MAU["navy"],
                  font=("Segoe UI", 9, "bold")).pack(anchor="w")
        cot_lop = [("ma", "Lớp", 55), ("ten", "Tên lớp", 135), ("si_so", "Sĩ số", 52), ("ty_le", "Lấp đầy", 60),
                   ("tb", "Điểm TB", 60), ("dat", "Đạt", 42), ("phai", "Phải thu", 85), ("da", "Đã thu", 85),
                   ("no", "Công nợ", 85)]
        self.tree_lop = self._tao_tree(trai, cot_lop)
        ttk.Label(trai, text="Doanh thu theo khóa học", foreground=BANG_MAU["navy"],
                  font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 0))
        cot_khoa = [("ma", "Khóa", 55), ("ten", "Tên khóa", 155), ("so_hv", "Lượt ĐK", 60),
                    ("phai", "Phải thu", 95), ("da", "Đã thu", 95), ("no", "Công nợ", 95)]
        self.tree_khoa = self._tao_tree(trai, cot_khoa)
        ttk.Button(trai, text="Xuất thống kê lớp CSV…", command=self._xuat).pack(anchor="w", pady=(8, 0))

        phai.configure(padding=(10, 0, 0, 0))
        phai.columnconfigure((0, 1), weight=1, uniform="cot_bieu_do")
        phai.rowconfigure((0, 1), weight=1, uniform="hang_bieu_do")

        self.bd_xep_loai = BieuDoCot(phai, "Kết quả học tập", width=260, height=230)
        self.bd_xep_loai.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=(0, 6))
        self.bd_doanh_thu = BieuDoCot(phai, "Doanh thu & Công nợ", width=260, height=230)
        self.bd_doanh_thu.grid(row=0, column=1, sticky="nsew", pady=(0, 6))
        self.bd_hoc_vien_hp = BieuDoCot(phai, "Học viên & Học phí", width=260, height=230)
        self.bd_hoc_vien_hp.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        self.bd_lop_hoc = BieuDoCot(phai, "Tình trạng lớp học", width=260, height=230)
        self.bd_lop_hoc.grid(row=1, column=1, sticky="nsew")
        self.trang_theo_thang = ThongKeTheoThang(self.notebook, app)
        self.notebook.add(self.trang_theo_thang, text="Thống kê theo tháng")

    def _can_chinh_paned(self, event=None):
        """Đặt tỷ lệ ban đầu 40/60; sau đó để người dùng tự kéo thanh chia."""
        if self._da_can_chinh_paned:
            return
        rong = self.paned_tong_quan.winfo_width()
        if rong > 500:
            try:
                self.paned_tong_quan.sashpos(0, int(rong * 0.40))
                self._da_can_chinh_paned = True
            except tk.TclError:
                pass

    @staticmethod
    def _tao_tree(cha, cot):
        t = ttk.Treeview(cha, columns=[c[0] for c in cot], show="headings", height=7)
        for ma_cot, tieu_de, rong in cot:
            t.heading(ma_cot, text=tieu_de)
            t.column(ma_cot, width=rong, anchor="w")
        t.pack(fill="both", expand=True)
        return t

    def _dong_lop(self):
        sv = self.app.service
        for ma in sorted(sv.lop_hoc):
            tk_ = sv.thong_ke_lop(ma)
            yield (tk_["ma"], tk_["ten"], f"{tk_['si_so']}/{tk_['toi_da']}", f"{tk_['ty_le_lap_day']:.0f}%",
                   "" if tk_["diem_tb"] is None else f"{tk_['diem_tb']:.2f}", tk_["so_dat"],
                   tk_["phai_thu"], tk_["da_thu"], tk_["cong_no"])

    def lam_moi(self):
        sv = self.app.service
        tq = sv.tong_quan()
        self.tong_quan.config(text=(
            f"{TEN_TRUNG_TAM}: {tq['hoc_vien']} học viên | {tq['giao_vien']} giáo viên | {tq['khoa_hoc']} khóa | "
            f"{tq['lop_hoc']} lớp | {tq['dang_ky']} lượt đăng ký | Đã thu {dinh_dang_tien(tq['da_thu'])} | "
            f"Công nợ {dinh_dang_tien(tq['cong_no'])}"))
        self.tree_lop.delete(*self.tree_lop.get_children())
        for d in self._dong_lop():
            hien_thi = d[:6] + tuple(dinh_dang_tien(x) for x in d[6:])
            self.tree_lop.insert("", "end", values=hien_thi)
        self.tree_khoa.delete(*self.tree_khoa.get_children())
        for d in sv.doanh_thu_theo_khoa().values():
            self.tree_khoa.insert("", "end", values=(
                d["ma"], d["ten"], d["so_hv"], dinh_dang_tien(d["phai_thu"]),
                dinh_dang_tien(d["da_thu"]), dinh_dang_tien(d["cong_no"])))

        # 1. Kết quả học tập (thống nhất xếp loại)
        phan_bo = sv.phan_bo_xep_loai(sv.dang_ky.values())
        nhan_xl = ["Xuất sắc", "Giỏi", "Khá", "Trung bình", "Yếu"]
        self.bd_xep_loai.dat_du_lieu(nhan_xl, [phan_bo[n] for n in nhan_xl])

        # 2. Doanh thu & Công nợ (Xanh dương / Vàng / Đỏ)
        phai_thu = sum(dk.phai_dong for dk in sv.dang_ky.values())
        da_thu = tq["da_thu"]
        cong_no = tq["cong_no"]
        self.bd_doanh_thu.dat_du_lieu(
            ["Đã thu", "Phải thu", "Còn nợ"],
            [da_thu, phai_thu, cong_no],
            mau_cot=[BANG_MAU["chinh"], BANG_MAU["vang"], BANG_MAU["do"]],
            chu_thich=CHU_THICH_3_MAU,
        )

        # 3. Học viên & Trạng thái học phí (Xanh dương / Vàng / Đỏ)
        hp_stats = sv.thong_ke_hoc_phi_tong()
        self.bd_hoc_vien_hp.dat_du_lieu(
            ["Đã đủ", "Đóng 1 phần", "Chưa đóng"],
            [hp_stats["du"], hp_stats["mot_phan"], hp_stats["no"]],
            mau_cot=[BANG_MAU["chinh"], BANG_MAU["vang"], BANG_MAU["do"]],
            chu_thich=CHU_THICH_3_MAU,
        )

        # 4. Lớp học theo tỷ lệ lấp đầy (Xanh dương / Vàng / Đỏ)
        lop_stats = sv.thong_ke_lop_tong()
        self.bd_lop_hoc.dat_du_lieu(
            ["Tốt ≥75%", "40-74%", "Ít <40%"],
            [lop_stats["tot"], lop_stats["trung_gian"], lop_stats["can_chu_y"]],
            mau_cot=[BANG_MAU["chinh"], BANG_MAU["vang"], BANG_MAU["do"]],
            chu_thich=CHU_THICH_3_MAU,
        )
        if hasattr(self, "trang_theo_thang"):
            self.trang_theo_thang.lam_moi()

    def _xuat(self):
        duong_dan = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="thong_ke_lop.csv",
                                                 filetypes=[("CSV", "*.csv")])
        if duong_dan:
            def tac_vu():
                dong = list(self._dong_lop())
                storage.xuat_csv(duong_dan, ["lop", "ten", "si_so", "lap_day", "diem_tb", "dat",
                                             "phai_thu", "da_thu", "cong_no"], dong)
                return f"Đã xuất {len(dong)} lớp"
            self.app.thuc_hien(tac_vu, luu=False)


class ThongKeTheoThang(ttk.Frame):
    """Báo cáo theo tháng: phân biệt thời điểm đăng ký, thời điểm thu và công nợ hiện tại."""

    @staticmethod
    def _thang_nam(ngay):
        if isinstance(ngay, date):
            return ngay.year, ngay.month
        return parse_date(ngay).year, parse_date(ngay).month

    @classmethod
    def tinh_du_lieu(cls, service, thang, nam):
        """Hàm nghiệp vụ thuần, dùng được cả trong kiểm thử không cần mở giao diện."""
        cohort = []
        tien_thu_thang = 0.0
        tien_thu_12_thang = {m: 0.0 for m in range(1, 13)}
        dang_ky_12_thang = {m: 0 for m in range(1, 13)}
        cong_no_12_thang = {m: 0.0 for m in range(1, 13)}
        dang_ky_theo_khoa = {}
        for dk in service.dang_ky.values():
            y_dk, m_dk = cls._thang_nam(dk.ngay_dk)
            if y_dk == nam:
                dang_ky_12_thang[m_dk] += 1
                cong_no_12_thang[m_dk] += dk.cong_no
            if y_dk == nam and m_dk == thang:
                cohort.append(dk)
                lop_dk = service.lop_hoc.get(dk.ma_lop)
                khoa_dk = service.khoa_hoc.get(lop_dk.ma_khoa) if lop_dk else None
                ten_khoa = getattr(khoa_dk, "ten", "Không rõ khóa học") if khoa_dk else "Không rõ khóa học"
                dang_ky_theo_khoa[ten_khoa] = dang_ky_theo_khoa.get(ten_khoa, 0) + 1
            for gd in dk.thanh_toan:
                try:
                    y_tt, m_tt = cls._thang_nam(gd["ngay"])
                except (ValueError, TypeError, KeyError):
                    continue
                if y_tt == nam:
                    tien_thu_12_thang[m_tt] += float(gd.get("so_tien", 0) or 0)
                if y_tt == nam and m_tt == thang:
                    tien_thu_thang += float(gd.get("so_tien", 0) or 0)

        phai_thu_dang_ky = sum(dk.phai_dong for dk in cohort)
        da_thu_cohort = sum(dk.da_dong for dk in cohort)
        no_cohort = sum(dk.cong_no for dk in cohort)
        tong_no_hien_tai = sum(dk.cong_no for dk in service.dang_ky.values())
        no_tu_thang_truoc = 0
        for dk in service.dang_ky.values():
            y_dk, m_dk = cls._thang_nam(dk.ngay_dk)
            if (y_dk, m_dk) < (nam, thang):
                no_tu_thang_truoc += dk.cong_no

        danh_sach_no = []
        for dk in service.dang_ky.values():
            if dk.cong_no <= 0:
                continue
            hv = service.hoc_vien.get(dk.ma_hv)
            lop = service.lop_hoc.get(dk.ma_lop)
            khoa = service.khoa_hoc.get(lop.ma_khoa) if lop else None
            danh_sach_no.append({
                "ma_dk": dk.ma,
                "ma_hv": dk.ma_hv,
                "ho_ten": getattr(hv, "ho_ten", "Không rõ") if hv else "Không rõ",
                "khoa": getattr(khoa, "ten", "") if khoa else "",
                "lop": getattr(lop, "ten", "") if lop else "",
                "ngay_dk": format_date(dk.ngay_dk),
                "phai_dong": dk.phai_dong,
                "da_dong": dk.da_dong,
                "con_no": dk.cong_no,
            })
        return {
            "luot_dang_ky": len(cohort),
            "phai_thu_dang_ky": phai_thu_dang_ky,
            "da_thu_cua_dang_ky": da_thu_cohort,
            "con_no_dang_ky": no_cohort,
            "tien_thu_thang": tien_thu_thang,
            "tong_no_hien_tai": tong_no_hien_tai,
            "no_tu_thang_truoc": no_tu_thang_truoc,
            "dang_ky_theo_thang": dang_ky_12_thang,
            "thu_theo_thang": tien_thu_12_thang,
            "cong_no_theo_thang": cong_no_12_thang,
            "dang_ky_theo_khoa": dang_ky_theo_khoa,
            "danh_sach_no": sorted(danh_sach_no, key=lambda x: x["con_no"], reverse=True),
        }

    def __init__(self, master, app):
        super().__init__(master, padding=10)
        self.app = app
        now = date.today()
        thanh_loc = ttk.Frame(self)
        thanh_loc.pack(fill="x", pady=(0, 8))
        ttk.Label(thanh_loc, text="Tháng:").pack(side="left")
        self.thang_var = tk.StringVar(value=f"{now.month:02d}")
        ttk.Combobox(thanh_loc, textvariable=self.thang_var, state="readonly",
                     width=7, values=[f"{m:02d}" for m in range(1, 13)]).pack(side="left", padx=(5, 12))
        ttk.Label(thanh_loc, text="Năm:").pack(side="left")
        self.nam_var = tk.StringVar(value=str(now.year))
        ttk.Combobox(thanh_loc, textvariable=self.nam_var, state="readonly",
                     width=9, values=[str(y) for y in range(now.year - 10, now.year + 2)]).pack(side="left", padx=5)
        ttk.Button(thanh_loc, text="Xem thống kê", command=self.lam_moi,
                   style="Primary.TButton").pack(side="left", padx=5)
        ttk.Button(thanh_loc, text="Xuất Excel", command=self.xuat_excel).pack(side="left", padx=5)

        self.the = ttk.Frame(self)
        self.the.pack(fill="x", pady=(0, 8))
        self.chi_so = {}
        for i, (key, label) in enumerate((
            ("luot_dang_ky", "Lượt đăng ký mới"),
            ("tien_thu_thang", "Tiền thực thu trong tháng"),
            ("phai_thu_dang_ky", "Học phí phải thu của đăng ký mới"),
            ("con_no_dang_ky", "Công nợ của đăng ký mới"),
            ("tong_no_hien_tai", "Tổng công nợ hiện tại"),
            ("no_tu_thang_truoc", "Nợ tồn từ tháng trước"),
        )):
            card = ttk.LabelFrame(self.the, text=label, padding=8)
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=4, pady=4)
            var = tk.StringVar(value="0")
            ttk.Label(card, textvariable=var, foreground=BANG_MAU["navy"],
                      font=("Segoe UI", 11, "bold")).pack(anchor="w")
            self.chi_so[key] = var
        for col in range(3):
            self.the.columnconfigure(col, weight=1)

        noi_dung = ttk.Panedwindow(self, orient=tk.VERTICAL)
        noi_dung.pack(fill="both", expand=True)
        vung_bieu_do = ttk.Frame(noi_dung)
        vung_bang = ttk.Frame(noi_dung)
        noi_dung.add(vung_bieu_do, weight=1)
        noi_dung.add(vung_bang, weight=2)
        vung_bieu_do.columnconfigure((0, 1), weight=1)
        vung_bieu_do.rowconfigure((0, 1), weight=1)
        self.bd_dang_ky = BieuDoCot(vung_bieu_do, "Lượt đăng ký theo tháng", height=170)
        self.bd_dang_ky.grid(row=0, column=0, sticky="nsew", padx=(0, 5), pady=(0, 5))
        self.bd_thu = BieuDoCot(vung_bieu_do, "Tiền thực thu theo tháng", height=170)
        self.bd_thu.grid(row=0, column=1, sticky="nsew", padx=(5, 0), pady=(0, 5))
        self.bd_no = BieuDoCot(vung_bieu_do, "Công nợ hiện tại theo tháng đăng ký", height=170)
        self.bd_no.grid(row=1, column=0, sticky="nsew", padx=(0, 5), pady=(5, 0))
        self.bd_khoa = BieuDoCot(vung_bieu_do, "Lượt đăng ký theo khóa học trong tháng", height=170)
        self.bd_khoa.grid(row=1, column=1, sticky="nsew", padx=(5, 0), pady=(5, 0))

        ttk.Label(vung_bang, text="Danh sách học viên còn công nợ",
                  foreground=BANG_MAU["navy"], font=("Segoe UI", 9, "bold")).pack(anchor="w")
        cols = ("ma_dk", "ma_hv", "ho_ten", "khoa", "lop", "ngay_dk",
                "phai_dong", "da_dong", "con_no")
        self.tree_no = ttk.Treeview(vung_bang, columns=cols, show="headings", height=8)
        heads = ("Mã ĐK", "Mã HV", "Họ tên", "Khóa học", "Lớp", "Ngày ĐK",
                 "Phải đóng", "Đã đóng", "Còn nợ")
        widths = (65, 65, 140, 120, 120, 85, 105, 105, 105)
        for col, head, width in zip(cols, heads, widths):
            self.tree_no.heading(col, text=head)
            self.tree_no.column(col, width=width, minwidth=55, anchor="w")
        sy = ttk.Scrollbar(vung_bang, orient="vertical", command=self.tree_no.yview)
        sx = ttk.Scrollbar(vung_bang, orient="horizontal", command=self.tree_no.xview)
        self.tree_no.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.tree_no.pack(side="top", fill="both", expand=True)
        sx.pack(side="bottom", fill="x")
        sy.pack(side="right", fill="y")
        self.lam_moi()

    def _lay_bao_cao(self):
        return self.tinh_du_lieu(self.app.service, int(self.thang_var.get()), int(self.nam_var.get()))

    def lam_moi(self):
        try:
            thang, nam = int(self.thang_var.get()), int(self.nam_var.get())
            d = self._lay_bao_cao()
        except Exception as exc:
            messagebox.showerror("Thống kê theo tháng", f"Không thể tính báo cáo: {exc}", parent=self)
            return
        self.chi_so["luot_dang_ky"].set(f"{d['luot_dang_ky']:,}".replace(",", "."))
        for key in ("tien_thu_thang", "phai_thu_dang_ky", "con_no_dang_ky",
                    "tong_no_hien_tai", "no_tu_thang_truoc"):
            self.chi_so[key].set(dinh_dang_tien(d[key]))
        self.bd_dang_ky.dat_du_lieu([f"T{i}" for i in range(1, 13)],
                                     [d["dang_ky_theo_thang"][i] for i in range(1, 13)])
        self.bd_thu.dat_du_lieu([f"T{i}" for i in range(1, 13)],
                                 [d["thu_theo_thang"][i] for i in range(1, 13)])
        self.bd_no.dat_du_lieu([f"T{i}" for i in range(1, 13)],
                               [d["cong_no_theo_thang"][i] for i in range(1, 13)])
        khoa = sorted(d["dang_ky_theo_khoa"].items(), key=lambda item: item[1], reverse=True)
        self.bd_khoa.dat_du_lieu([ten for ten, _ in khoa] or ["Chưa có"],
                                 [so for _, so in khoa] or [0])
        self.tree_no.delete(*self.tree_no.get_children())
        for row in d["danh_sach_no"]:
            self.tree_no.insert("", "end", values=(
                row["ma_dk"], row["ma_hv"], row["ho_ten"], row["khoa"], row["lop"],
                row["ngay_dk"], dinh_dang_tien(row["phai_dong"]),
                dinh_dang_tien(row["da_dong"]), dinh_dang_tien(row["con_no"])))

    def xuat_excel(self):
        duong_dan = filedialog.asksaveasfilename(
            parent=self, defaultextension=".xlsx",
            initialfile=f"BaoCao_Thang_{int(self.thang_var.get()):02d}_{self.nam_var.get()}.xlsx",
            filetypes=[("Excel", "*.xlsx"), ("CSV", "*.csv")])
        if not duong_dan:
            return
        try:
            d = self._lay_bao_cao()
            if duong_dan.lower().endswith(".csv"):
                import csv
                with open(duong_dan, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    writer.writerow(["Mã ĐK", "Mã HV", "Họ tên", "Khóa học", "Lớp",
                                     "Ngày đăng ký", "Phải đóng", "Đã đóng", "Còn nợ"])
                    for r in d["danh_sach_no"]:
                        writer.writerow([r["ma_dk"], r["ma_hv"], r["ho_ten"], r["khoa"], r["lop"],
                                         r["ngay_dk"], r["phai_dong"], r["da_dong"], r["con_no"]])
            else:
                from openpyxl import Workbook
                wb = Workbook()
                ws = wb.active
                ws.title = "Tong quan"
                ws.append(["Chỉ tiêu", "Giá trị"])
                ws.append(["Tháng", int(self.thang_var.get())])
                ws.append(["Năm", int(self.nam_var.get())])
                ws.append(["Lượt đăng ký mới", d["luot_dang_ky"]])
                ws.append(["Tiền thực thu trong tháng", d["tien_thu_thang"]])
                ws.append(["Học phí phải thu đăng ký mới", d["phai_thu_dang_ky"]])
                ws.append(["Công nợ đăng ký mới (hiện tại)", d["con_no_dang_ky"]])
                ws.append(["Tổng công nợ hiện tại", d["tong_no_hien_tai"]])
                ws.append(["Nợ từ các tháng trước (hiện tại)", d["no_tu_thang_truoc"]])
                wn = wb.create_sheet("Danh sach cong no")
                wn.append(["Mã ĐK", "Mã HV", "Họ tên", "Khóa học", "Lớp", "Ngày đăng ký",
                           "Phải đóng", "Đã đóng", "Còn nợ"])
                for r in d["danh_sach_no"]:
                    wn.append([r["ma_dk"], r["ma_hv"], r["ho_ten"], r["khoa"], r["lop"],
                               r["ngay_dk"], r["phai_dong"], r["da_dong"], r["con_no"]])
                for sheet in wb.worksheets:
                    sheet.freeze_panes = "A2"
                    sheet.auto_filter.ref = sheet.dimensions
                    for col in sheet.columns:
                        max_len = min(36, max(len(str(c.value or "")) for c in col) + 2)
                        sheet.column_dimensions[col[0].column_letter].width = max(12, max_len)
                wb.save(duong_dan)
            messagebox.showinfo("Xuất báo cáo", f"Đã xuất báo cáo:\n{duong_dan}", parent=self)
        except Exception as exc:
            messagebox.showerror("Xuất báo cáo", f"Không thể xuất file: {exc}", parent=self)


class TuVanTab(ttk.Frame):
    """Quản lý đăng ký kiểm tra trình độ đầu vào và học thử miễn phí."""

    def __init__(self, master, app):
        super().__init__(master, padding=8)
        self.app = app

        # 1. Danh sách đăng ký kiểm tra trình độ
        khung_kt = ttk.LabelFrame(self, text="  Danh sách đăng ký kiểm tra trình độ đầu vào  ", padding=10)
        khung_kt.pack(fill="both", expand=True, pady=(0, 8))
        cot_kt = [("ma", "Mã", 65), ("ho_ten", "Họ tên", 155), ("sdt", "SĐT", 95),
                  ("email", "Email", 150), ("trinh_do", "Trình độ hiện tại", 150),
                  ("nhu_cau", "Nhu cầu học tập", 135), ("ngay", "Ngày ĐK", 85), ("tt", "Trạng thái", 110)]
        self.tree_kt = self._tao_tree(khung_kt, cot_kt)
        bar_kt = ttk.Frame(khung_kt, style="Card.TFrame")
        bar_kt.pack(fill="x", pady=(8, 0))
        ttk.Button(bar_kt, text="✓  Đánh dấu Đã liên hệ", command=lambda: self._doi_tt_kt("Đã liên hệ"),
                   style="TButton").pack(side="left", padx=(0, 6))
        ttk.Button(bar_kt, text="＋  Xếp lớp học viên", command=self._xep_lop_tu_kiem_tra,
                   style="Primary.TButton").pack(side="left", padx=(0, 6))
        ttk.Label(bar_kt, text="Lưu ý: Chỉ xếp lớp khi Admin xác nhận.",
                  style="CardMuted.TLabel").pack(side="right")

        # 2. Danh sách đăng ký học thử miễn phí
        khung_ht = ttk.LabelFrame(self, text="  Danh sách đăng ký học thử miễn phí  ", padding=10)
        khung_ht.pack(fill="both", expand=True)
        cot_ht = [("ma", "Mã", 70), ("ho_ten", "Họ và tên", 220), ("sdt", "Số điện thoại", 140),
                  ("ngay", "Ngày đăng ký", 110), ("tt", "Trạng thái", 150)]
        self.tree_ht = self._tao_tree(khung_ht, cot_ht)
        bar_ht = ttk.Frame(khung_ht, style="Card.TFrame")
        bar_ht.pack(fill="x", pady=(8, 0))
        ttk.Button(bar_ht, text="✓  Đã liên hệ", command=lambda: self._doi_tt_ht("Đã liên hệ"),
                   style="TButton").pack(side="left", padx=(0, 6))
        ttk.Button(bar_ht, text="★  Đã học thử", command=lambda: self._doi_tt_ht("Đã học thử"),
                   style="Primary.TButton").pack(side="left")

    @staticmethod
    def _tao_tree(cha, cot):
        khung = ttk.Frame(cha, style="Card.TFrame")
        khung.pack(fill="both", expand=True)
        tree = ttk.Treeview(khung, columns=[c[0] for c in cot], show="headings", selectmode="browse", height=6)
        for mc, td, rong in cot:
            tree.heading(mc, text=td)
            tree.column(mc, width=rong, anchor="w")
        sb = ttk.Scrollbar(khung, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        return tree

    def lam_moi(self):
        sv = self.app.service
        self.tree_kt.delete(*self.tree_kt.get_children())
        for kt in sorted(sv.kiem_tra.values(), key=lambda x: x.ma, reverse=True):
            self.tree_kt.insert("", "end", iid=kt.ma, values=(
                kt.ma, kt.ho_ten, kt.sdt, kt.email, kt.trinh_do, kt.nhu_cau,
                format_date(kt.ngay_dk), kt.trang_thai
            ))
        self.tree_ht.delete(*self.tree_ht.get_children())
        for ht in sorted(sv.hoc_thu.values(), key=lambda x: x.ma, reverse=True):
            self.tree_ht.insert("", "end", iid=ht.ma, values=(
                ht.ma, ht.ho_ten, ht.sdt, format_date(ht.ngay_dk), ht.trang_thai
            ))

    def _doi_tt_kt(self, trang_thai):
        sel = self.tree_kt.selection()
        if not sel:
            messagebox.showinfo("Thông báo", "Hãy chọn một đăng ký kiểm tra trình độ trước.")
            return
        self.app.thuc_hien(lambda: (
            self.app.service.cap_nhat_trang_thai_kiem_tra(sel[0], trang_thai),
            f"Đã cập nhật {sel[0]} -> {trang_thai}"
        )[1])

    def _doi_tt_ht(self, trang_thai):
        sel = self.tree_ht.selection()
        if not sel:
            messagebox.showinfo("Thông báo", "Hãy chọn một đăng ký học thử trước.")
            return
        self.app.thuc_hien(lambda: (
            self.app.service.cap_nhat_trang_thai_hoc_thu(sel[0], trang_thai),
            f"Đã cập nhật {sel[0]} -> {trang_thai}"
        )[1])

    def _xep_lop_tu_kiem_tra(self):
        sel = self.tree_kt.selection()
        if not sel:
            messagebox.showinfo("Xếp lớp", "Hãy chọn một đăng ký kiểm tra trình độ trước.")
            return
        sv = self.app.service
        kt = sv.kiem_tra[sel[0]]
        ds_lop = [f"{nhan_doi_tuong(l)} ({sv.si_so(l.ma)}/{l.si_so_toi_da})"
                  for l in sorted(sv.lop_hoc.values(), key=lambda x: x.ma)
                  if sv.si_so(l.ma) < l.si_so_toi_da]
        if not ds_lop:
            messagebox.showwarning("Hết chỗ", "Hiện không có lớp học nào còn chỗ trống.")
            return

        cua_so = tk.Toplevel(self)
        cua_so.title(f"Xác nhận xếp lớp - {kt.ho_ten}")
        cua_so.geometry("430x220")
        cua_so.resizable(False, False)
        cua_so.configure(bg=BANG_MAU["nen"])
        cua_so.transient(self.winfo_toplevel())
        cua_so.grab_set()

        card = ttk.LabelFrame(cua_so, text=f"  {kt.ma} - {kt.ho_ten} ({kt.sdt})  ", padding=14)
        card.pack(fill="both", expand=True, padx=14, pady=14)
        card.columnconfigure(1, weight=1)
        lop_var = tk.StringVar(value=ds_lop[0])
        ttk.Label(card, text="Chọn lớp:", style="Card.TLabel").grid(row=0, column=0, sticky="w", pady=8)
        ttk.Combobox(card, textvariable=lop_var, values=ds_lop, state="readonly").grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=8)

        def xac_nhan():
            ma_lop = lay_ma(lop_var.get())

            def tac_vu():
                lop = sv.lay_lop(ma_lop)
                hv, _, dk, _ = sv.dang_ky_khoa_hoc_cong_khai(kt.ho_ten, kt.sdt, lop.ma_khoa, ma_lop=ma_lop, email=kt.email)
                sv.cap_nhat_trang_thai_kiem_tra(kt.ma, "Đã xếp lớp")
                cua_so.destroy()
                messagebox.showinfo("Thành công", f"Đã xếp {hv.ho_ten} vào lớp {lop.ten} (Mã ĐK: {dk.ma}).")
                return f"Đã xếp lớp {lop.ma} cho {kt.ma}"

            self.app.thuc_hien(tac_vu)

        btns = ttk.Frame(card, style="Card.TFrame")
        btns.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        btns.columnconfigure((0, 1), weight=1)
        ttk.Button(btns, text="Xác nhận xếp lớp", command=xac_nhan, style="Primary.TButton").grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(btns, text="Hủy", command=cua_so.destroy).grid(row=0, column=1, sticky="ew", padx=(4, 0))
