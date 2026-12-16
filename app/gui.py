"""Giao diện chính của hệ thống quản lý trung tâm ngoại ngữ WiIELTS."""
import os
import tkinter as tk
from tkinter import messagebox, ttk

import storage
from exceptions import TrungTamError
from models import TRINH_DO_DAU_VAO
from theme import BANG_MAU
from utils import TEN_TRUNG_TAM, dinh_dang_tien, format_date, ghi_log

from chuc_nang import (
    DangKyTab,
    DiemTab,
    GiaoVienTab,
    HocVienTab,
    KhoaHocTab,
    LopHocTab,
    TAG_XEP_LOAI,
    ThongKeTab,
    TuVanTab,
    cau_hinh_tag_hoc_phi,
    cau_hinh_tag_xep_loai,
    nhan_trang_thai_hoc_phi,
)
from widgets import GradeBadge


class TrangDangNhap(ttk.Frame):
    """Màn hình đăng nhập WiIELTS theo phong cách ứng dụng desktop."""

    MAU_XANH = "#1E3A8A"
    MAU_XANH_PHU = "#0D9488"
    MAU_NEN = "#F2F7FC"
    MAU_VIEN = "#CBD5E1"

    
    def __init__(self, master, app):
        super().__init__(master, padding=10)
        self.app = app
        self.so_lan_sai = 0
        self.bi_khoa = False
        self.hien_mat_khau = tk.BooleanVar(value=False)

        self.MAU_XANH = "#203F89"
        self.MAU_XANH_PHU = "#0D9488"
        self.MAU_NEN = "#F5F7FB"
        self.MAU_VIEN = "#D5DCE8"

        self.configure(style="TFrame")

        # Khung đăng nhập chính
        khung = tk.Frame(
            self, bg="white", width=720, height=680,
            highlightbackground=self.MAU_VIEN,
            highlightthickness=1
        )
        khung.place(relx=0.5, rely=0.5, anchor="center")
        khung.pack_propagate(False)

        # PHẦN ĐẦU MÀU XANH
        dau = tk.Frame(khung, bg=self.MAU_XANH, height=150)
        dau.pack(fill="x")
        dau.pack_propagate(False)

        tk.Label(
            dau, text="WiIELTS",
            bg=self.MAU_XANH, fg="white",
            font=("Segoe UI", 25, "bold")
        ).pack(pady=(30, 5))

        tk.Label(
            dau,
            text="HỆ THỐNG QUẢN LÝ TRUNG TÂM NGOẠI NGỮ",
            bg=self.MAU_XANH, fg="#DCE7F7",
            font=("Segoe UI", 11)
        ).pack()

        # PHẦN NHẬP THÔNG TIN
        than = tk.Frame(khung, bg="white", padx=42, pady=28)
        than.pack(fill="both", expand=True)

        tk.Label(
            than, text="ĐĂNG NHẬP HỆ THỐNG",
            bg="white", fg=self.MAU_XANH,
            font=("Segoe UI", 19, "bold")
        ).pack(pady=(0, 30))

        # TÀI KHOẢN
        dong_tk = tk.Frame(than, bg="white")
        dong_tk.pack(fill="x", pady=(0, 22))

        tk.Label(
            dong_tk, text="Email / Tên đăng nhập:",
            bg="white", fg="#222222",
            font=("Segoe UI", 11, "bold"),
            width=22, anchor="w"
        ).pack(side="left")

        self.email = tk.Entry(
            dong_tk, font=("Segoe UI", 12),
            relief="solid", bd=1
        )
        self.email.pack(side="left", fill="x", expand=True, ipady=6)

        # MẬT KHẨU
        dong_mk = tk.Frame(than, bg="white")
        dong_mk.pack(fill="x", pady=(0, 8))

        tk.Label(
            dong_mk, text="Mật khẩu:",
            bg="white", fg="#222222",
            font=("Segoe UI", 11, "bold"),
            width=22, anchor="w"
        ).pack(side="left")

        self.mat_khau = tk.Entry(
            dong_mk, font=("Segoe UI", 12),
            show="*", relief="solid", bd=1
        )
        self.mat_khau.pack(side="left", fill="x", expand=True, ipady=6)

        # HIỆN MẬT KHẨU
        tk.Checkbutton(
            than, text="Hiện mật khẩu",
            variable=self.hien_mat_khau,
            command=self._doi_hien_mat_khau,
            bg="white", font=("Segoe UI", 9),
            activebackground="white",
            cursor="hand2", bd=0
        ).pack(anchor="e", pady=(0, 8))

        # THÔNG BÁO ĐĂNG NHẬP
        self.thong_bao = tk.Label(
            than, text="Bạn còn 5 lần đăng nhập.",
            bg="white", fg=self.MAU_XANH,
            font=("Segoe UI", 9)
        )
        self.thong_bao.pack(anchor="center", pady=(0, 15))

        # HAI NÚT ĐĂNG NHẬP VÀ ĐĂNG KÝ
        dong_nut = tk.Frame(than, bg="white")
        dong_nut.pack(anchor="center", pady=(0, 15))

        self.nut_dang_nhap = tk.Button(
            dong_nut, text="ĐĂNG NHẬP",
            command=self.dang_nhap,
            bg=self.MAU_XANH, fg="white",
            activebackground="#294FA3",
            activeforeground="white",
            relief="flat", bd=0,
            font=("Segoe UI", 11, "bold"),
            cursor="hand2", width=19, pady=12
        )
        self.nut_dang_nhap.pack(side="left", padx=7)

        tk.Button(
            dong_nut, text="ĐĂNG KÝ",
            command=app.hien_dang_ky_tai_khoan,
            bg=self.MAU_XANH_PHU, fg="white",
            activebackground="#0F766E",
            activeforeground="white",
            relief="flat", bd=0,
            font=("Segoe UI", 11, "bold"),
            cursor="hand2", width=19, pady=12
        ).pack(side="left", padx=7)

        # TRỢ GIÚP
        tk.Button(
            than,
            text="Cần trợ giúp? Hướng dẫn sử dụng",
            command=app.hien_tro_giup,
            bg="white", fg=self.MAU_XANH,
            activebackground="#EAF0FA",
            relief="flat", bd=0,
            font=("Segoe UI", 10),
            cursor="hand2"
        ).pack(pady=(3, 12))

        tk.Button(
            than,
            text="ĐỔI MẬT KHẨU",
            command=app.hien_doi_mat_khau,
            bg="white",
            fg=self.MAU_XANH,
            activebackground="#E6F2FF",
            relief="flat",
            bd=0,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            pady=8
        ).pack(fill="x", pady=(3, 0))

        # ĐƯỜNG PHÂN CÁCH
        tk.Frame(
            than, bg="#E0E5ED", height=1
        ).pack(fill="x", pady=(5, 15))

        tk.Label(
            than,
            text="WiIELTS - HỆ THỐNG QUẢN LÝ TRUNG TÂM NGOẠI NGỮ",
            bg="white", fg="#8491A5",
            font=("Segoe UI", 9)
        ).pack()

        self.email.bind(
            "<Return>",
            lambda _e: self.mat_khau.focus_set()
        )
        self.mat_khau.bind(
            "<Return>",
            lambda _e: self.dang_nhap()
        )


    def _doi_hien_mat_khau(self):
        self.mat_khau.config(show="" if self.hien_mat_khau.get() else "*")

    def dang_nhap(self):
        if self.bi_khoa:
            messagebox.showerror(
                "Tài khoản bị khóa",
                "Bạn đã nhập sai 5 lần. Chức năng đăng nhập đã bị khóa."
            )
            return

        ident = self.email.get().strip().lower()
        mat_khau = self.mat_khau.get()
        if not ident or not mat_khau:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập email/tên đăng nhập và mật khẩu.")
            return

        tk_hop_le = self.app.xac_thuc_tai_khoan(ident, mat_khau)
        if tk_hop_le is not None:
            self.so_lan_sai = 0
            self.thong_bao.config(text="Đăng nhập thành công.", fg="#15803D")
            self.mat_khau.delete(0, tk.END)
            vai_tro = "Quản trị viên" if tk_hop_le.vai_tro == "admin" else "Học viên"
            messagebox.showinfo(
                "Đăng nhập thành công",
                f"Xin chào {tk_hop_le.ho_ten if hasattr(tk_hop_le, 'ho_ten') else tk_hop_le.ten_dang_nhap}!\n"
                f"Bạn đã đăng nhập với quyền {vai_tro}.",
                parent=self
            )
            if tk_hop_le.vai_tro == "admin":
                self.app.hien_quan_tri()
            else:
                self.app.hien_cong_hoc_vien()
            return

        self.so_lan_sai += 1
        so_lan_con = 5 - self.so_lan_sai
        self.mat_khau.delete(0, tk.END)
        self.mat_khau.focus_set()
        if self.so_lan_sai >= 5:
            self.bi_khoa = True
            self.nut_dang_nhap.config(state="disabled", bg="#94A3B8")
            self.thong_bao.config(text="Đã khóa đăng nhập sau 5 lần sai.", fg="#DC2626")
            messagebox.showerror("Đăng nhập bị khóa", "Bạn đã nhập sai 5 lần. Chức năng đăng nhập đã bị khóa.")
        else:
            self.thong_bao.config(text=f"Thông tin không chính xác. Bạn còn {so_lan_con} lần.", fg="#DC2626")
            messagebox.showerror(
                "Đăng nhập thất bại",
                f"Email/tên đăng nhập hoặc mật khẩu không chính xác.\nBạn còn {so_lan_con} lần thử."
            )


class TrangDangKyTaiKhoan(ttk.Frame):
    """Màn hình đăng ký tài khoản mới (mặc định vai trò học viên, băm mật khẩu)."""

    def __init__(self, master, app):
        super().__init__(master, padding=(24, 35, 24, 24))
        self.app = app
        self.hien_mat_khau = tk.BooleanVar(value=False)

        khung = ttk.LabelFrame(self,text="  WiIELTS  •  ĐĂNG KÝ TÀI KHOẢN  ",padding=(28, 35, 28, 28))
        khung.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(
            khung, text="TẠO TÀI KHOẢN HỌC VIÊN", font=("Segoe UI", 18, "bold"),
            background=BANG_MAU["trang"], foreground=BANG_MAU["navy"],
            anchor="center", justify="center"
        ).pack(fill="x", pady=(0, 4))

        ttk.Label(
            khung, text="Tài khoản đăng ký mới có quyền Học viên để tra cứu lớp, điểm và học phí",
            style="CardMuted.TLabel", font=("Segoe UI", 9), anchor="center", justify="center"
        ).pack(fill="x", pady=(0, 14))

        self.ho_ten = tk.StringVar()
        self.sdt = tk.StringVar()
        self.ten_dn = tk.StringVar()
        self.mat_khau = tk.StringVar()
        self.nhap_lai = tk.StringVar()

        for nhan, bien, an in (
            ("Họ và tên", self.ho_ten, False),
            ("Số điện thoại (10 số)", self.sdt, False),
            ("Email hoặc tên đăng nhập", self.ten_dn, False),
            ("Mật khẩu (tối thiểu 6 ký tự)", self.mat_khau, True),
            ("Nhập lại mật khẩu", self.nhap_lai, True),
        ):
            ttk.Label(khung, text=nhan, style="Card.TLabel").pack(anchor="w")
            e = ttk.Entry(khung, textvariable=bien, width=44, show="*" if an else "")
            e.pack(fill="x", pady=(3, 9))
            if an:
                if bien is self.mat_khau:
                    self.o_mk = e
                else:
                    self.o_nl = e

        ttk.Checkbutton(
            khung, text="Hiện mật khẩu", variable=self.hien_mat_khau,
            command=self._doi_hien_mk, style="Card.TCheckbutton"
        ).pack(anchor="w", pady=(0, 12))

        ttk.Button(khung, text="Tạo tài khoản", command=self.tao_tai_khoan,
                   style="Primary.TButton").pack(fill="x")
        ttk.Button(khung, text="Đã có tài khoản? Đăng nhập",
                   command=app.hien_dang_nhap, style="Navy.TButton").pack(fill="x", pady=(8, 0))
        ttk.Button(khung, text="← Quay lại đăng nhập",
                   command=app.hien_dang_nhap).pack(fill="x", pady=(8, 0))

    def _doi_hien_mk(self):
        che = "" if self.hien_mat_khau.get() else "*"
        self.o_mk.config(show=che)
        self.o_nl.config(show=che)

    def xoa_form(self):
        for var in (self.ho_ten, self.sdt, self.ten_dn, self.mat_khau, self.nhap_lai):
            var.set("")

    def tao_tai_khoan(self):
        try:
            tk_moi = self.app.service.dang_ky_tai_khoan_hoc_vien(
                self.ho_ten.get(), self.sdt.get(), self.ten_dn.get(),
                self.mat_khau.get(), self.nhap_lai.get()
            )
            storage.luu_service(self.app.service, self.app.duong_dan)
            self.app.lam_moi_tat_ca()
            ten_dn = tk_moi.ten_dang_nhap
            self.xoa_form()
            messagebox.showinfo(
                "Tạo tài khoản thành công",
                f"Đã tạo tài khoản học viên '{ten_dn}' (Mã HV: {tk_moi.ma_hv}).\n"
                "Bạn có thể đăng nhập ngay bây giờ."
            )
            self.app.hien_dang_nhap(mac_dinh=ten_dn)
        except TrungTamError as loi:
            messagebox.showerror("Không thể tạo tài khoản", str(loi))


class TrangHocVien(ttk.Frame):
    """Cổng thông tin dành riêng cho Học viên (chỉ xem dữ liệu của chính mình)."""

    def __init__(self, master, app):
        super().__init__(master, padding=0)
        self.app = app
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(self, style="Sidebar.TFrame", padding=(10, 14))
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.configure(width=245)
        sidebar.grid_propagate(False)
        ttk.Label(sidebar, text="▣  WiIELTS", style="Sidebar.TLabel", font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=10, pady=(8, 3))
        ttk.Label(sidebar, text="CỔNG HỌC VIÊN", style="SidebarSub.TLabel").pack(anchor="w", padx=12, pady=(0, 8))
        self.lbl_ten_hv = ttk.Label(sidebar, text="", style="SidebarSub.TLabel", font=("Segoe UI", 9, "bold"))
        self.lbl_ten_hv.pack(anchor="w", padx=12, pady=(0, 18))

        self.noi_dung = ttk.Frame(self, padding=18)
        self.noi_dung.grid(row=0, column=1, sticky="nsew")

        self.khung_cac_muc = {}
        self.nut_menu = {}
        for ten in ("Thông tin cá nhân", "Khóa học & Lớp học", "Bảng điểm & Xếp loại", "Học phí & Công nợ"):
            f = ttk.Frame(self.noi_dung)
            self.khung_cac_muc[ten] = f
            btn = ttk.Button(sidebar, text=ten, style="Sidebar.TButton", command=lambda t=ten: self.mo_muc(t))
            btn.pack(fill="x", pady=3)
            self.nut_menu[ten] = btn

        ttk.Separator(sidebar).pack(fill="x", pady=12)
        ttk.Button(sidebar, text="Cần trợ giúp", style="Sidebar.TButton",
                   command=app.hien_tro_giup).pack(fill="x", pady=3)
        ttk.Button(sidebar, text="Đăng xuất", style="Sidebar.TButton",
                   command=app.dang_xuat).pack(fill="x", pady=3)

        self._tao_cac_muc()
        self.muc_hien_tai = None

    def _tao_cac_muc(self):
        # 1. Thông tin cá nhân
        f1 = self.khung_cac_muc["Thông tin cá nhân"]
        ttk.Label(f1, text="Thông tin cá nhân", style="Section.TLabel").pack(anchor="w", pady=(0, 12))
        self.card_ca_nhan = ttk.LabelFrame(f1, text="  Hồ sơ học viên  ", padding=20)
        self.card_ca_nhan.pack(fill="x")
        self.tt_vars = {}
        for i, (khoa, nhan) in enumerate((
            ("ma", "Mã học viên:"), ("ho_ten", "Họ và tên:"), ("ngay_sinh", "Ngày sinh:"),
            ("sdt", "Số điện thoại:"), ("email", "Email:"), ("ten_dn", "Tên đăng nhập:"),
            ("vai_tro", "Phân quyền:"), ("xep_loai", "Xếp loại chung:")
        )):
            ttk.Label(self.card_ca_nhan, text=nhan, style="CardMuted.TLabel").grid(row=i, column=0, sticky="w", pady=5)
            v = tk.StringVar()
            self.tt_vars[khoa] = v
            ttk.Label(self.card_ca_nhan, textvariable=v, style="Card.TLabel",
                      font=("Segoe UI", 10, "bold")).grid(row=i, column=1, sticky="w", padx=(18, 0), pady=5)

        # 2. Khóa học & Lớp học
        f2 = self.khung_cac_muc["Khóa học & Lớp học"]
        ttk.Label(f2, text="Khóa học & Lớp học đã đăng ký", style="Section.TLabel").pack(anchor="w", pady=(0, 12))
        cot2 = [("ma_dk", "Mã ĐK", 70), ("khoa", "Khóa học", 180), ("lop", "Lớp học", 160),
                ("gv", "Giáo viên", 140), ("phong", "Phòng", 80), ("lich", "Lịch học", 175), ("khai_giang", "Khai giảng", 95)]
        self.tree_lop = self._tao_tree(f2, cot2)

        # 3. Bảng điểm & Xếp loại
        f3 = self.khung_cac_muc["Bảng điểm & Xếp loại"]
        ttk.Label(f3, text="Bảng điểm & Xếp loại của tôi", style="Section.TLabel").pack(anchor="w", pady=(0, 10))
        top3 = ttk.Frame(f3)
        top3.pack(fill="x", pady=(0, 10))
        ttk.Label(top3, text="Xếp loại tổng hợp:").pack(side="left", padx=(0, 10))
        self.badge_hv = GradeBadge(top3, bg=BANG_MAU["nen"])
        self.badge_hv.pack(side="left")
        cot3 = [("ma_dk", "Mã ĐK", 75), ("lop", "Lớp học", 200), ("gk", "Giữa kỳ (40%)", 105),
                ("ck", "Cuối kỳ (60%)", 105), ("tk", "Tổng kết", 95), ("xl", "Xếp loại", 120)]
        self.tree_diem = self._tao_tree(f3, cot3)
        cau_hinh_tag_xep_loai(self.tree_diem)

        # 4. Học phí & Công nợ
        f4 = self.khung_cac_muc["Học phí & Công nợ"]
        ttk.Label(f4, text="Học phí & Công nợ cá nhân", style="Section.TLabel").pack(anchor="w", pady=(0, 10))
        self.lbl_tong_hp = ttk.Label(f4, text="", font=("Segoe UI", 10, "bold"), foreground=BANG_MAU["navy"])
        self.lbl_tong_hp.pack(anchor="w", pady=(0, 10))
        cot4 = [("ma_dk", "Mã ĐK", 70), ("lop", "Lớp học", 185), ("hoc_phi", "Học phí gốc", 105),
                ("giam", "Giảm", 60), ("phai", "Phải đóng", 105), ("da", "Đã đóng", 105),
                ("no", "Còn nợ", 105), ("tt", "Trạng thái", 150)]
        self.tree_hp = self._tao_tree(f4, cot4)
        cau_hinh_tag_hoc_phi(self.tree_hp)

    @staticmethod
    def _tao_tree(cha, cot):
        khung = ttk.Frame(cha)
        khung.pack(fill="both", expand=True)
        tree = ttk.Treeview(khung, columns=[c[0] for c in cot], show="headings", selectmode="browse")
        for mc, td, rong in cot:
            tree.heading(mc, text=td)
            tree.column(mc, width=rong, anchor="w")
        sb = ttk.Scrollbar(khung, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        return tree

    def mo_muc(self, ten):
        if self.muc_hien_tai is not None:
            self.muc_hien_tai.pack_forget()
        self.lam_moi()
        f = self.khung_cac_muc[ten]
        f.pack(fill="both", expand=True)
        self.muc_hien_tai = f
        for muc, nut in self.nut_menu.items():
            nut.configure(style="SidebarActive.TButton" if muc == ten else "Sidebar.TButton")

    def lam_moi(self):
        tk_ht = self.app.tai_khoan_hien_tai
        if tk_ht is None or tk_ht.vai_tro != "hoc_vien":
            return
        sv = self.app.service
        hv = sv.hoc_vien.get(tk_ht.ma_hv)
        self.lbl_ten_hv.config(text=f"{tk_ht.ho_ten} ({tk_ht.ma_hv or 'HV'})")

        tb, xl = sv.xep_loai_hoc_vien(tk_ht.ma_hv) if hv else (None, "Chưa có điểm")
        self.badge_hv.dat_xep_loai(xl, tb)
        if hv:
            self.tt_vars["ma"].set(hv.ma)
            self.tt_vars["ho_ten"].set(hv.ho_ten)
            self.tt_vars["ngay_sinh"].set(format_date(hv.ngay_sinh))
            self.tt_vars["sdt"].set(hv.sdt)
            self.tt_vars["email"].set(hv.email or tk_ht.email or "(chưa cập nhật)")
        else:
            self.tt_vars["ma"].set(tk_ht.ma_hv or "(chưa liên kết)")
            self.tt_vars["ho_ten"].set(tk_ht.ho_ten)
            self.tt_vars["ngay_sinh"].set("")
            self.tt_vars["sdt"].set(tk_ht.sdt)
            self.tt_vars["email"].set(tk_ht.email)
        self.tt_vars["ten_dn"].set(tk_ht.ten_dang_nhap)
        self.tt_vars["vai_tro"].set("Học viên (Chỉ xem thông tin cá nhân)")
        self.tt_vars["xep_loai"].set(f"{xl} ({tb:.2f})" if tb is not None else xl)

        ds_dk = sorted(sv.dang_ky_cua_hoc_vien(tk_ht.ma_hv), key=lambda x: x.ma) if hv else []
        self.tree_lop.delete(*self.tree_lop.get_children())
        self.tree_diem.delete(*self.tree_diem.get_children())
        self.tree_hp.delete(*self.tree_hp.get_children())

        tong_phai = tong_da = tong_no = 0
        for dk in ds_dk:
            lop = sv.lop_hoc.get(dk.ma_lop)
            khoa = sv.khoa_hoc.get(lop.ma_khoa) if lop else None
            gv = sv.giao_vien.get(lop.ma_gv) if lop else None
            self.tree_lop.insert("", "end", values=(
                dk.ma, khoa.ten if khoa else "?", lop.ten if lop else dk.ma_lop,
                gv.ho_ten if gv else "?", (lop.phong_hoc or "Chưa xếp") if lop else "",
                lop.lich_hoc if lop else "", format_date(lop.ngay_khai_giang) if lop else ""
            ))
            tk_ = dk.diem_tong_ket
            xl_dk = dk.xep_loai
            self.tree_diem.insert("", "end", tags=(TAG_XEP_LOAI.get(xl_dk, "xl_chua"),), values=(
                dk.ma, lop.ten if lop else dk.ma_lop,
                "" if dk.diem_gk is None else dk.diem_gk,
                "" if dk.diem_ck is None else dk.diem_ck,
                "" if tk_ is None else f"{tk_:.2f}", xl_dk
            ))
            tt = sv.trang_thai_hoc_phi(dk)
            self.tree_hp.insert("", "end", tags=(tt,), values=(
                dk.ma, lop.ten if lop else dk.ma_lop,
                dinh_dang_tien(dk.hoc_phi), f"{dk.giam_gia:g}%",
                dinh_dang_tien(dk.phai_dong), dinh_dang_tien(dk.da_dong),
                dinh_dang_tien(dk.cong_no), nhan_trang_thai_hoc_phi(tt)
            ))
            tong_phai += dk.phai_dong
            tong_da += dk.da_dong
            tong_no += dk.cong_no

        self.lbl_tong_hp.config(
            text=(f"Tổng phải đóng: {dinh_dang_tien(tong_phai)}   |   "
                  f"Đã đóng: {dinh_dang_tien(tong_da)}   |   "
                  f"Còn nợ: {dinh_dang_tien(tong_no)}"),
            foreground=BANG_MAU["do"] if tong_no > 0 else BANG_MAU["thanh_cong"]
        )


class TrangTongQuan(ttk.Frame):
    """Dashboard tóm tắt số liệu trung tâm."""
    def __init__(self, master, app):
        super().__init__(master, padding=22)
        self.app = app
        ttk.Label(self, text="Tổng quan hệ thống", style="Section.TLabel").pack(anchor="w", pady=(0, 5))
        ttk.Label(self, text="Theo dõi hoạt động và dữ liệu trung tâm.", style="Muted.TLabel").pack(anchor="w", pady=(0, 18))
        self.cards = ttk.Frame(self)
        self.cards.pack(fill="x")
        self.lbl_chao = ttk.Label(self, text="Chào mừng đến với hệ thống quản lý trung tâm ngoại ngữ.", style="Muted.TLabel")
        self.lbl_chao.pack(anchor="w", pady=20)
        self.lam_moi()

    def lam_moi(self):
        for w in self.cards.winfo_children():
            w.destroy()
        sv = self.app.service
        so_lieu = [("Học viên", len(sv.hoc_vien)), ("Giảng viên", len(sv.giao_vien)),
                   ("Khóa học", len(sv.khoa_hoc)), ("Lớp học", len(sv.lop_hoc)),
                   ("Lượt đăng ký", len(sv.dang_ky))]
        for i, (nhan, so) in enumerate(so_lieu):
            self.cards.columnconfigure(i, weight=1)
            box = ttk.LabelFrame(self.cards, text="  " + nhan + "  ", padding=22)
            box.grid(row=0, column=i, sticky="nsew", padx=7, pady=4)
            ttk.Label(box, text=str(so), style="Metric.TLabel").pack()


class UngDung(tk.Tk):
    """Ứng dụng WiIELTS: đăng nhập, đăng ký tài khoản, cổng học viên và bảng điều khiển Admin."""
    ADMIN_EMAIL = "admin@trungtam.vn"
    ADMIN_PASSWORD = "Admin@123"

    def __init__(self, duong_dan_du_lieu):
        super().__init__()
        self.title("WiIELTS - Hệ thống quản lý trung tâm ngoại ngữ")
        self.geometry("1440x900")
        self.minsize(1100, 700)
        self.configure(bg=BANG_MAU["nen"])
        self.duong_dan = duong_dan_du_lieu
        self.thu_muc_du_lieu = os.path.dirname(os.path.abspath(duong_dan_du_lieu))
        self.service, canh_bao = storage.nap_service(duong_dan_du_lieu)
        self.tai_khoan_hien_tai = None
        self.trang_thai = tk.StringVar(value=f"Dữ liệu: {duong_dan_du_lieu}")
        self._cau_hinh_style()
        self.vung_chinh = ttk.Frame(self)
        self.vung_chinh.pack(fill="both", expand=True)
        self.trang_dang_nhap = TrangDangNhap(self.vung_chinh, self)
        self.trang_dang_ky_tk = TrangDangKyTaiKhoan(self.vung_chinh, self)
        self.trang_hoc_vien = None
        self.trang_quan_tri = None
        # Mở thẳng màn hình đăng nhập thay vì trang giới thiệu dạng website.
        self.trang_dang_nhap.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.thoat)
        if canh_bao:
            self.after(300, lambda: messagebox.showwarning(
                "Cảnh báo khi nạp dữ liệu", "\n".join(canh_bao[:15]) + "\n\nChi tiết xem file error.log."))

    def _cau_hinh_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        nen = BANG_MAU["nen"]
        trang = BANG_MAU["trang"]
        navy = BANG_MAU["navy"]
        chinh = BANG_MAU["chinh"]
        hover = BANG_MAU["hover"]
        xanh_nhat = BANG_MAU["xanh_nhat"]
        chu_chinh = BANG_MAU["chu_chinh"]
        chu_phu = BANG_MAU["chu_phu"]
        vien = BANG_MAU["vien"]
        do = BANG_MAU["do"]
        do_hover = BANG_MAU["do_hover"]

        self.option_add("*TCombobox*Listbox.background", trang)
        self.option_add("*TCombobox*Listbox.foreground", chu_chinh)
        self.option_add("*TCombobox*Listbox.selectBackground", chinh)
        self.option_add("*TCombobox*Listbox.selectForeground", trang)

        style.configure("TFrame", background=nen)
        style.configure("Card.TFrame", background=trang)
        style.configure("TLabel", background=nen, foreground=chu_chinh, font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=trang, foreground=chu_chinh, font=("Segoe UI", 10))
        style.configure("CardMuted.TLabel", background=trang, foreground=chu_phu, font=("Segoe UI", 10))

        style.configure(
            "TButton", font=("Segoe UI", 9, "bold"), padding=(11, 8),
            background=trang, foreground=chinh, bordercolor=vien, focuscolor=xanh_nhat
        )
        style.map(
            "TButton",
            background=[("disabled", nen), ("pressed", hover), ("active", xanh_nhat)],
            foreground=[("disabled", chu_phu), ("pressed", trang), ("active", navy)]
        )
        style.configure(
            "Primary.TButton", font=("Segoe UI", 9, "bold"), padding=(11, 8),
            background=chinh, foreground=trang, bordercolor=chinh, focuscolor=xanh_nhat
        )
        style.map(
            "Primary.TButton",
            background=[("disabled", vien), ("pressed", navy), ("active", hover)],
            foreground=[("disabled", chu_phu), ("pressed", trang), ("active", trang)]
        )
        style.configure(
            "Navy.TButton", font=("Segoe UI", 9, "bold"), padding=(11, 8),
            background=xanh_nhat, foreground=navy, bordercolor=vien, focuscolor=chinh
        )
        style.map(
            "Navy.TButton",
            background=[("disabled", nen), ("pressed", navy), ("active", hover)],
            foreground=[("disabled", chu_phu), ("pressed", trang), ("active", trang)]
        )
        style.configure(
            "Danger.TButton", font=("Segoe UI", 9, "bold"), padding=(11, 8),
            background=do, foreground=trang, bordercolor=do, focuscolor=xanh_nhat
        )
        style.map(
            "Danger.TButton",
            background=[("disabled", vien), ("pressed", do_hover), ("active", do_hover)],
            foreground=[("disabled", chu_phu), ("active", trang)]
        )

        style.configure(
            "TEntry", fieldbackground=trang, foreground=chu_chinh,
            bordercolor=vien, lightcolor=vien, darkcolor=vien, padding=4, insertcolor=navy
        )
        style.map(
            "TEntry",
            bordercolor=[("focus", chinh)],
            fieldbackground=[("readonly", nen)],
            foreground=[("readonly", chu_phu)]
        )
        style.configure(
            "TCombobox", fieldbackground=trang, background=xanh_nhat,
            foreground=chu_chinh, bordercolor=vien, arrowcolor=navy, padding=4
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", trang)],
            foreground=[("readonly", chu_chinh)],
            bordercolor=[("focus", chinh)],
            background=[("active", chinh)],
            arrowcolor=[("active", trang)]
        )
        style.configure(
            "TCheckbutton", background=nen, foreground=chu_chinh,
            indicatorbackground=trang, indicatorcolor=chinh, focuscolor=xanh_nhat
        )
        style.map(
            "TCheckbutton",
            background=[("active", nen)],
            indicatorbackground=[("selected", chinh), ("active", xanh_nhat)]
        )
        style.configure(
            "Card.TCheckbutton", background=trang, foreground=chu_chinh,
            indicatorbackground=trang, indicatorcolor=chinh, focuscolor=xanh_nhat
        )
        style.map(
            "Card.TCheckbutton",
            background=[("active", trang)],
            indicatorbackground=[("selected", chinh), ("active", xanh_nhat)]
        )

        style.configure("TLabelframe", background=trang, bordercolor=vien, relief="solid")
        style.configure("TLabelframe.Label", background=trang, foreground=navy, font=("Segoe UI", 10, "bold"))
        style.configure(
            "Treeview", rowheight=34, font=("Segoe UI", 9),
            background=trang, fieldbackground=trang, foreground=chu_chinh,
            bordercolor=vien, borderwidth=0
        )
        style.configure(
            "Treeview.Heading", font=("Segoe UI", 9, "bold"),
            background=xanh_nhat, foreground=navy, padding=9, relief="flat", bordercolor=vien
        )
        style.map("Treeview.Heading", background=[("active", chinh)], foreground=[("active", trang)])
        style.map("Treeview", background=[("selected", xanh_nhat)], foreground=[("selected", navy)])

        style.configure(
            "Vertical.TScrollbar", background=xanh_nhat, troughcolor=nen,
            bordercolor=nen, arrowcolor=navy
        )
        style.map(
            "Vertical.TScrollbar",
            background=[("active", chinh), ("pressed", hover)],
            arrowcolor=[("active", trang)]
        )
        style.configure("TSeparator", background=hover)

        style.configure("Hero.TLabel", font=("Segoe UI", 20, "bold"), foreground=chinh)
        style.configure("Section.TLabel", font=("Segoe UI", 16, "bold"), foreground=navy)
        style.configure("Banner.TFrame", background=navy)
        style.configure("BannerTitle.TLabel", background=navy, foreground=trang, font=("Segoe UI", 21, "bold"))
        style.configure("BannerText.TLabel", background=navy, foreground=xanh_nhat, font=("Segoe UI", 10))
        style.configure("Price.TLabel", foreground=chinh, font=("Segoe UI", 12, "bold"))
        style.configure("Muted.TLabel", foreground=chu_phu)
        style.configure("Metric.TLabel", background=trang, foreground=chinh, font=("Segoe UI", 25, "bold"))
        style.configure("Sidebar.TFrame", background=navy)
        style.configure("Sidebar.TLabel", background=navy, foreground=trang, font=("Segoe UI", 11, "bold"))
        style.configure("SidebarSub.TLabel", background=navy, foreground=xanh_nhat, font=("Segoe UI", 8))
        style.configure(
            "Sidebar.TButton", background=navy, foreground=trang, anchor="w",
            padding=(14, 11), font=("Segoe UI", 9, "bold"), borderwidth=0, focuscolor=navy
        )
        style.map(
            "Sidebar.TButton",
            background=[("active", hover), ("pressed", chinh)],
            foreground=[("active", trang)]
        )
        style.configure(
            "SidebarActive.TButton", background=chinh, foreground=trang, anchor="w",
            padding=(14, 11), font=("Segoe UI", 9, "bold"), borderwidth=0, focuscolor=chinh
        )
        style.map(
            "SidebarActive.TButton",
            background=[("active", hover), ("pressed", navy)],
            foreground=[("active", trang)]
        )
        style.configure("Status.TLabel", background=xanh_nhat, foreground=navy, padding=(12, 6), font=("Segoe UI", 9))

    def xac_thuc_tai_khoan(self, ten_dang_nhap, mat_khau):
        tk_hop_le = self.service.xac_thuc_tai_khoan(ten_dang_nhap, mat_khau)
        if tk_hop_le is not None:
            self.tai_khoan_hien_tai = tk_hop_le
        return tk_hop_le

    def xac_thuc_admin(self, email, mat_khau):
        tk_hop_le = self.xac_thuc_tai_khoan(email, mat_khau)
        return tk_hop_le is not None and tk_hop_le.vai_tro == "admin"

    def _hien(self, trang):
        for w in self.vung_chinh.winfo_children():
            w.pack_forget()
        trang.pack(fill="both", expand=True)

    def hien_dang_nhap(self, mac_dinh=None):
        self._hien(self.trang_dang_nhap)
        if mac_dinh is not None:
            self.trang_dang_nhap.email.delete(0, tk.END)
            self.trang_dang_nhap.email.insert(0, mac_dinh)
            self.trang_dang_nhap.mat_khau.focus_set()
        else:
            self.trang_dang_nhap.email.focus_set()

    def hien_dang_ky_tai_khoan(self):
        self.trang_dang_ky_tk.xoa_form()
        self._hien(self.trang_dang_ky_tk)

    def hien_tro_giup(self):
        """Hiển thị hướng dẫn ngắn theo từng vai trò sử dụng."""
        cua_so = tk.Toplevel(self)
        cua_so.title("WiIELTS - Cần trợ giúp")
        cua_so.geometry("680x560")
        cua_so.minsize(580, 440)
        cua_so.configure(bg=BANG_MAU["nen"])
        cua_so.transient(self)

        khung = ttk.Frame(cua_so, padding=20)
        khung.pack(fill="both", expand=True)
        ttk.Label(khung, text="HƯỚNG DẪN SỬ DỤNG WiIELTS",
                  style="Section.TLabel").pack(anchor="w", pady=(0, 12))

        noi_dung = (
            "1. ĐĂNG NHẬP\n"
            "• Nhập email/tên đăng nhập và mật khẩu đã được cấp.\n"
            "• Chọn ‘Hiện mật khẩu’ nếu cần kiểm tra nội dung đã nhập.\n"
            "• Tài khoản bị khóa đăng nhập sau 5 lần nhập sai.\n\n"
            "2. DÀNH CHO QUẢN TRỊ VIÊN (ADMIN)\n"
            "• Chọn các mục ở thanh bên trái để quản lý học viên, giảng viên, khóa học và lớp học.\n"
            "• Sử dụng ‘Thêm’, ‘Sửa’, ‘Xóa’ và ô tìm kiếm trong từng mục.\n"
            "• Mục ‘Đăng ký & Học phí’ dùng để theo dõi đăng ký, khoản đã đóng và công nợ.\n"
            "• ‘Bảng điểm’ dùng để cập nhật điểm; ‘Thống kê’ xem số liệu tổng hợp.\n\n"
            "3. DÀNH CHO HỌC VIÊN\n"
            "• Chọn ‘Thông tin cá nhân’ để xem hồ sơ.\n"
            "• Chọn ‘Khóa học & Lớp học’ để xem lớp đang tham gia.\n"
            "• Chọn ‘Bảng điểm & Xếp loại’ để tra cứu kết quả học tập.\n"
            "• Chọn ‘Học phí & Công nợ’ để xem tình trạng học phí.\n\n"
            "4. ĐĂNG XUẤT VÀ THOÁT\n"
            "• Chọn ‘Đăng xuất’ để quay lại màn hình đăng nhập.\n"
            "• Đóng cửa sổ ứng dụng và xác nhận ‘Có’ để lưu dữ liệu và thoát.\n\n"
            "Lưu ý: Không chia sẻ tài khoản và mật khẩu cho người khác. Nếu gặp lỗi, hãy liên hệ quản trị viên."
        )
        text = tk.Text(khung, wrap="word", font=("Segoe UI", 10),
                       bg="white", fg=BANG_MAU["chu_chinh"],
                       relief="solid", bd=1, padx=14, pady=12,
                       spacing1=3, spacing3=5)
        text.pack(fill="both", expand=True)
        text.insert("1.0", noi_dung)
        text.config(state="disabled")
        ttk.Button(khung, text="Đóng", command=cua_so.destroy,
                   style="Primary.TButton").pack(anchor="e", pady=(12, 0))

        
    def hien_doi_mat_khau(self):
        cua_so = tk.Toplevel(self)
        cua_so.title("WiIELTS - Đổi mật khẩu")
        cua_so.geometry("430x520")
        cua_so.minsize(430, 520)
        cua_so.resizable(False, False)
        cua_so.transient(self)
        cua_so.grab_set()

        khung = ttk.Frame(cua_so, padding=25)
        khung.pack(fill="both", expand=True)

        ttk.Label(
            khung,
            text="ĐỔI MẬT KHẨU",
            font=("Segoe UI", 17, "bold"),
            foreground="#1E3A8A"
        ).pack(pady=(0, 18))

        ten_dn = tk.StringVar(value=self.trang_dang_nhap.email.get().strip())
        mk_cu = tk.StringVar()
        mk_moi = tk.StringVar()
        xac_nhan = tk.StringVar()

        def tao_o_nhap(nhan, bien):
            ttk.Label(khung, text=nhan).pack(anchor="w", pady=(7, 3))
            ttk.Entry(
                khung, textvariable=bien,
                show="*", font=("Segoe UI", 10)
            ).pack(fill="x", ipady=5)

        tao_o_nhap("Email / Tên đăng nhập", ten_dn)
        tao_o_nhap("Mật khẩu hiện tại", mk_cu)
        tao_o_nhap("Mật khẩu mới", mk_moi)
        tao_o_nhap("Xác nhận mật khẩu mới", xac_nhan)

        def xu_ly_doi():
            try:
                self.service.doi_mat_khau(
                    ten_dn.get(),
                    mk_cu.get(),
                    mk_moi.get(),
                    xac_nhan.get()
                )

                storage.luu_service(self.service, self.duong_dan)

                messagebox.showinfo(
                    "Thành công",
                    "Đổi mật khẩu thành công!",
                    parent=cua_so
                )
                cua_so.destroy()

            except TrungTamError as loi:
                messagebox.showerror(
                    "Không thể đổi mật khẩu",
                    str(loi),
                    parent=cua_so
                )

        ttk.Button(
            khung,
            text="XÁC NHẬN ĐỔI MẬT KHẨU",
            command=xu_ly_doi,
            style="Primary.TButton"
        ).pack(fill="x", pady=(20, 5))

        ttk.Button(
            khung,
            text="HỦY",
            command=cua_so.destroy
        ).pack(fill="x")


    def dang_xuat(self):
        if not messagebox.askyesno("Xác nhận đăng xuất", "Bạn có chắc chắn muốn đăng xuất không?", parent=self):
            return
        self.tai_khoan_hien_tai = None
        self.hien_dang_nhap()
        messagebox.showinfo("Đã đăng xuất", "Bạn đã đăng xuất khỏi WiIELTS.", parent=self)

    def hien_cong_hoc_vien(self):
        if self.tai_khoan_hien_tai is None or self.tai_khoan_hien_tai.vai_tro != "hoc_vien":
            messagebox.showerror("Không có quyền", "Vui lòng đăng nhập bằng tài khoản học viên.")
            self.hien_dang_nhap()
            return
        if self.trang_hoc_vien is None:
            self.trang_hoc_vien = TrangHocVien(self.vung_chinh, self)
        self._hien(self.trang_hoc_vien)
        self.trang_hoc_vien.mo_muc("Thông tin cá nhân")

    def hien_quan_tri(self):
        if self.tai_khoan_hien_tai is None or self.tai_khoan_hien_tai.vai_tro != "admin":
            messagebox.showerror("Không có quyền truy cập", "Chỉ tài khoản Admin mới được truy cập khu vực quản trị.")
            self.hien_dang_nhap()
            return
        if self.trang_quan_tri is None:
            self.trang_quan_tri = ttk.Frame(self.vung_chinh)
            self.trang_quan_tri.pack(fill="both", expand=True)
            self._tao_khu_quan_tri()
        self._hien(self.trang_quan_tri)
        self.mo_trang("Tổng quan")

    def _tao_khu_quan_tri(self):
        self.trang_quan_tri.columnconfigure(1, weight=1)
        self.trang_quan_tri.rowconfigure(0, weight=1)
        sidebar = ttk.Frame(self.trang_quan_tri, style="Sidebar.TFrame", padding=(10, 14))
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.configure(width=245)
        sidebar.grid_propagate(False)
        ttk.Label(sidebar, text="▣  WiIELTS", style="Sidebar.TLabel", font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=10, pady=(8, 3))
        ttk.Label(sidebar, text="QUẢN TRỊ TRUNG TÂM", style="SidebarSub.TLabel").pack(anchor="w", padx=12, pady=(0, 22))
        self.vung_noi_dung = ttk.Frame(self.trang_quan_tri, padding=18)
        self.vung_noi_dung.grid(row=0, column=1, sticky="nsew")
        self.trang_tong_quan = TrangTongQuan(self.vung_noi_dung, self)
        self.tabs = []
        for ten, lop in (
            ("Học viên", HocVienTab),
            ("Giảng viên", GiaoVienTab),
            ("Khóa học", KhoaHocTab),
            ("Lớp học", LopHocTab),
            ("Đăng ký & Học phí", DangKyTab),
            ("Bảng điểm", DiemTab),
            ("Thống kê", ThongKeTab),
            ("Tư vấn & Kiểm tra", TuVanTab),
        ):
            tab = lop(self.vung_noi_dung, self)
            self.tabs.append((ten, tab))
        self.trang_hien_tai = None
        self.nut_dieu_huong = {}
        danh_sach = ["Tổng quan"] + [ten for ten, _ in self.tabs]
        for ten in danh_sach:
            nut = ttk.Button(sidebar, text=ten, style="Sidebar.TButton",
                             command=lambda t=ten: self.mo_trang(t))
            nut.pack(fill="x", pady=3)
            self.nut_dieu_huong[ten] = nut
        ttk.Separator(sidebar).pack(fill="x", pady=12)
        ttk.Button(sidebar, text="Cần trợ giúp", style="Sidebar.TButton",
                   command=self.hien_tro_giup).pack(fill="x", pady=3)
        ttk.Button(sidebar, text="Đăng xuất", style="Sidebar.TButton",
                   command=self.dang_xuat).pack(fill="x", pady=3)
        ttk.Label(self.trang_quan_tri, textvariable=self.trang_thai, style="Status.TLabel",
                  anchor="w").grid(row=1, column=0, columnspan=2, sticky="ew")
        self.trang_tong_quan.pack(fill="both", expand=True)
        for _, tab in self.tabs:
            tab.pack_forget()

    def mo_trang(self, ten):
        if self.trang_quan_tri is None:
            return
        if self.trang_hien_tai is not None:
            self.trang_hien_tai.pack_forget()
        if ten == "Tổng quan":
            trang = self.trang_tong_quan
            trang.lam_moi()
        else:
            trang = dict(self.tabs)[ten]
            trang.lam_moi()
        trang.pack(fill="both", expand=True)
        self.trang_hien_tai = trang
        for muc, nut in self.nut_dieu_huong.items():
            nut.configure(style="SidebarActive.TButton" if muc == ten else "Sidebar.TButton")

    def lam_moi_tat_ca(self):
        if self.trang_quan_tri is not None:
            self.trang_tong_quan.lam_moi()
            for _, tab in self.tabs:
                tab.lam_moi()
        if self.trang_hoc_vien is not None and self.tai_khoan_hien_tai and self.tai_khoan_hien_tai.vai_tro == "hoc_vien":
            self.trang_hoc_vien.lam_moi()

    def thuc_hien(self, tac_vu, luu=True):
        try:
            thong_bao = tac_vu()
            if luu:
                storage.luu_service(self.service, self.duong_dan)
            self.lam_moi_tat_ca()
            self.trang_thai.set(thong_bao)
        except TrungTamError as loi:
            self.trang_thai.set(f"Lỗi: {loi}")
            messagebox.showerror("Không thực hiện được", str(loi))
        except Exception as loi:  # noqa: BLE001
            ghi_log("LOI_KHONG_XAC_DINH", f"{type(loi).__name__}: {loi}")
            messagebox.showerror("Lỗi không xác định", f"{type(loi).__name__}: {loi}\n(Đã ghi vào error.log)")

    def thoat(self):
        if not messagebox.askyesno(
            "Xác nhận thoát",
            "Bạn có chắc chắn muốn thoát ứng dụng WiIELTS không?\n\nDữ liệu sẽ được lưu trước khi đóng.",
            parent=self
        ):
            return
        try:
            storage.luu_service(self.service, self.duong_dan)
        except TrungTamError as loi:
            if not messagebox.askyesno("Lỗi lưu dữ liệu", f"{loi}\n\nVẫn thoát?", parent=self):
                return
        messagebox.showinfo("WiIELTS", "Ứng dụng đã đóng. Cảm ơn bạn đã sử dụng!", parent=self)
        self.destroy()
