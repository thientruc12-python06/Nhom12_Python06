"""Lớp nghiệp vụ TrungTamService: CRUD, đăng ký, học phí, điểm, thống kê, chứng nhận.
Giao diện chỉ gọi lớp này, không tự xử lý nghiệp vụ (tách lớp giao diện / nghiệp vụ)."""
import html
import os
from datetime import date

from exceptions import (DuLieuKhongHopLeError, FileDuLieuError, KhongTimThayError,
                        LopDayError, RangBuocError, TrungMaError, TrungTamError)
from models import (DangKy, DangKyHocThu, DangKyKiemTra, GiaoVien, HocVien,
                    KhoaHoc, LopHoc, TaiKhoan)
from utils import (NHAN_XEP_LOAI, TEN_TRUNG_TAM, bam_mat_khau, chuan_hoa_ten,
                   chuyen_so, dinh_dang_tien, format_date, ghi_log,
                   kiem_tra_mat_khau, kiem_tra_sdt, kiem_tra_ten_dang_nhap,
                   ma_tiep_theo, parse_date, phan_loai_diem, tinh_trung_binh)


class TrungTamService:
    ADMIN_EMAIL = "admin@trungtam.vn"
    _ADMIN_PASSWORD_HASH = bam_mat_khau("Admin@123")

    def __init__(self):
        self.hoc_vien = {}
        self.giao_vien = {}
        self.khoa_hoc = {}
        self.lop_hoc = {}
        self.dang_ky = {}
        self.hoc_thu = {}
        self.kiem_tra = {}
        self.tai_khoan = {}
        self.admin_password_hash = self._ADMIN_PASSWORD_HASH

    # ------------------------------------------------------ tiện ích chung
    @staticmethod
    def _them(kho, doi_tuong, ten):
        if doi_tuong.ma in kho:
            raise TrungMaError(f"Mã {ten} '{doi_tuong.ma}' đã tồn tại.")
        kho[doi_tuong.ma] = doi_tuong

    @staticmethod
    def _lay(kho, ma, ten):
        try:
            return kho[ma]
        except KeyError:
            raise KhongTimThayError(f"Không tìm thấy {ten} có mã '{ma}'.") from None

    def _cap_nhat(self, kho, doi_tuong, ten):
        self._lay(kho, doi_tuong.ma, ten)
        kho[doi_tuong.ma] = doi_tuong

    # ---------------------------------------------------------- học viên
    def ma_hoc_vien_moi(self):
        return ma_tiep_theo(self.hoc_vien, "HV")

    def them_hoc_vien(self, hv):
        self._them(self.hoc_vien, hv, "học viên")

    def lay_hoc_vien(self, ma):
        return self._lay(self.hoc_vien, ma, "học viên")

    def cap_nhat_hoc_vien(self, hv):
        self._cap_nhat(self.hoc_vien, hv, "học viên")

    def xoa_hoc_vien(self, ma):
        self.lay_hoc_vien(ma)
        if any(dk.ma_hv == ma for dk in self.dang_ky.values()):
            raise RangBuocError("Học viên đã có đăng ký lớp, hãy hủy đăng ký trước khi xóa.")
        del self.hoc_vien[ma]

    # --------------------------------------------------------- giáo viên
    def ma_giao_vien_moi(self):
        return ma_tiep_theo(self.giao_vien, "GV")

    def them_giao_vien(self, gv):
        self._them(self.giao_vien, gv, "giáo viên")

    def lay_giao_vien(self, ma):
        return self._lay(self.giao_vien, ma, "giáo viên")

    def cap_nhat_giao_vien(self, gv):
        self._cap_nhat(self.giao_vien, gv, "giáo viên")

    def xoa_giao_vien(self, ma):
        self.lay_giao_vien(ma)
        if any(lop.ma_gv == ma for lop in self.lop_hoc.values()):
            raise RangBuocError("Giáo viên đang được phân công dạy lớp, không thể xóa.")
        del self.giao_vien[ma]

    # ---------------------------------------------------------- khóa học
    def ma_khoa_moi(self):
        return ma_tiep_theo(self.khoa_hoc, "KH")

    def them_khoa(self, khoa):
        self._them(self.khoa_hoc, khoa, "khóa học")

    def lay_khoa(self, ma):
        return self._lay(self.khoa_hoc, ma, "khóa học")

    def cap_nhat_khoa(self, khoa):
        """Thay thế khóa (có thể đổi loại khóa); học phí mới chỉ áp dụng cho đăng ký sau đó."""
        self._cap_nhat(self.khoa_hoc, khoa, "khóa học")

    def xoa_khoa(self, ma):
        self.lay_khoa(ma)
        if any(lop.ma_khoa == ma for lop in self.lop_hoc.values()):
            raise RangBuocError("Khóa học đã có lớp, hãy xóa các lớp trước.")
        del self.khoa_hoc[ma]

    # --------------------------------------------------------------- lớp
    def ma_lop_moi(self):
        return ma_tiep_theo(self.lop_hoc, "L")

    def _kiem_tra_tham_chieu_lop(self, lop):
        if not lop.ma_khoa:
            raise DuLieuKhongHopLeError("Phải chọn khóa học cho lớp.")
        if not lop.ma_gv:
            raise DuLieuKhongHopLeError("Phải chọn giáo viên phụ trách.")
        self.lay_khoa(lop.ma_khoa)
        self.lay_giao_vien(lop.ma_gv)

    def them_lop(self, lop):
        self._kiem_tra_tham_chieu_lop(lop)
        self._them(self.lop_hoc, lop, "lớp")

    def lay_lop(self, ma):
        return self._lay(self.lop_hoc, ma, "lớp")

    def cap_nhat_lop(self, lop):
        self._kiem_tra_tham_chieu_lop(lop)
        self.lay_lop(lop.ma)
        if lop.si_so_toi_da < self.si_so(lop.ma):
            raise RangBuocError(
                f"Sĩ số tối đa ({lop.si_so_toi_da}) nhỏ hơn số học viên hiện có ({self.si_so(lop.ma)}).")
        self.lop_hoc[lop.ma] = lop

    def xoa_lop(self, ma):
        self.lay_lop(ma)
        if self.si_so(ma) > 0:
            raise RangBuocError("Lớp đã có học viên đăng ký, không thể xóa.")
        del self.lop_hoc[ma]

    def dang_ky_cua_lop(self, ma_lop):
        return [dk for dk in self.dang_ky.values() if dk.ma_lop == ma_lop]

    def si_so(self, ma_lop):
        return len(self.dang_ky_cua_lop(ma_lop))

    # ----------------------------------------------------------- đăng ký
    def dang_ky_lop(self, ma_hv, ma_lop, giam_gia=0, ngay=None):
        """Đăng ký học viên vào lớp: kiểm tra tồn tại, trùng đăng ký và sĩ số."""
        self.lay_hoc_vien(ma_hv)
        lop = self.lay_lop(ma_lop)
        if any(dk.ma_hv == ma_hv and dk.ma_lop == ma_lop for dk in self.dang_ky.values()):
            raise TrungMaError("Học viên đã đăng ký lớp này rồi.")
        if self.si_so(ma_lop) >= lop.si_so_toi_da:
            raise LopDayError(f"Lớp {lop.ma} đã đủ sĩ số ({lop.si_so_toi_da}/{lop.si_so_toi_da}).")
        hoc_phi = self.lay_khoa(lop.ma_khoa).tinh_hoc_phi()
        dk = DangKy(ma_tiep_theo(self.dang_ky, "DK", 4), ma_hv, ma_lop,
                    ngay or date.today(), hoc_phi, giam_gia)
        self.dang_ky[dk.ma] = dk
        return dk

    def lay_dang_ky(self, ma_dk):
        return self._lay(self.dang_ky, ma_dk, "đăng ký")

    def huy_dang_ky(self, ma_dk):
        dk = self.lay_dang_ky(ma_dk)
        if dk.da_dong > 0:
            raise RangBuocError("Đăng ký đã có thanh toán học phí, không thể hủy.")
        if dk.diem_tong_ket is not None or dk.diem_gk is not None or dk.diem_ck is not None:
            raise RangBuocError("Đăng ký đã có điểm, không thể hủy.")
        del self.dang_ky[ma_dk]

    def dang_ky_cua_hoc_vien(self, ma_hv):
        return [dk for dk in self.dang_ky.values() if dk.ma_hv == ma_hv]

    def xep_loai_hoc_vien(self, ma_hv):
        """Trả về (điểm_tb, xếp_loại) thống nhất với thang điểm hiện hành."""
        diem = [dk.diem_tong_ket for dk in self.dang_ky_cua_hoc_vien(ma_hv) if dk.diem_tong_ket is not None]
        if not diem:
            return None, phan_loai_diem(None)
        tb = round(sum(diem) / len(diem), 2)
        return tb, phan_loai_diem(tb)

    def so_hoc_vien_khoa(self, ma_khoa):
        return sum(self.si_so(l.ma) for l in self.lop_hoc.values() if l.ma_khoa == ma_khoa)

    def lop_con_cho_cua_khoa(self, ma_khoa):
        return [
            l for l in sorted(self.lop_hoc.values(), key=lambda x: x.ma)
            if l.ma_khoa == ma_khoa and l.trang_thai != "Đã kết thúc" and self.si_so(l.ma) < l.si_so_toi_da
        ]

    @staticmethod
    def trang_thai_hoc_phi(dk):
        if dk.cong_no <= 0:
            return "du"
        if dk.da_dong > 0:
            return "mot_phan"
        return "no"

    def tim_hoc_vien_theo_sdt_hoac_email(self, sdt="", email=""):
        sdt_chuan = str(sdt or "").strip()
        email_chuan = str(email or "").strip().lower()
        for hv in self.hoc_vien.values():
            if sdt_chuan and hv.sdt == sdt_chuan:
                return hv
            if email_chuan and hv.email.lower() == email_chuan:
                return hv
        return None

    def dang_ky_khoa_hoc_cong_khai(self, ho_ten, sdt, ma_khoa, ma_lop=None, email=""):
        """Đăng ký khóa học từ trang chủ: tái sử dụng học viên nếu đã tồn tại, ghi nhận vào DangKy."""
        ten = chuan_hoa_ten(ho_ten)
        if len(ten) < 2:
            raise DuLieuKhongHopLeError("Vui lòng nhập họ và tên hợp lệ (ít nhất 2 ký tự).")
        sdt_str = str(sdt or "").strip()
        if not kiem_tra_sdt(sdt_str):
            raise DuLieuKhongHopLeError("Số điện thoại phải gồm đúng 10 chữ số.")
        khoa = self.lay_khoa(ma_khoa)
        lop_phu_hop = None
        if ma_lop:
            lop_phu_hop = self.lay_lop(ma_lop)
            if lop_phu_hop.ma_khoa != ma_khoa:
                raise RangBuocError("Lớp được chọn không thuộc khóa học này.")
        else:
            ds_mo = self.lop_con_cho_cua_khoa(ma_khoa)
            if not ds_mo:
                raise RangBuocError(
                    f"Khóa '{khoa.ten}' hiện chưa có lớp mở còn chỗ. "
                    "Vui lòng đăng ký kiểm tra trình độ để được tư vấn xếp lớp."
                )
            lop_phu_hop = ds_mo[0]

        hv = self.tim_hoc_vien_theo_sdt_hoac_email(sdt=sdt_str, email=email)
        la_hoc_vien_moi = False
        if hv is None:
            hv = HocVien(self.ma_hoc_vien_moi(), ten, "01/01/2000", sdt_str, email)
            self.them_hoc_vien(hv)
            la_hoc_vien_moi = True
        try:
            dk = self.dang_ky_lop(hv.ma, lop_phu_hop.ma)
        except TrungTamError:
            if la_hoc_vien_moi and hv.ma in self.hoc_vien and not self.dang_ky_cua_hoc_vien(hv.ma):
                del self.hoc_vien[hv.ma]
            raise
        return hv, lop_phu_hop, dk, la_hoc_vien_moi

    # --------------------------------------- học thử / kiểm tra / tài khoản
    def dang_ky_hoc_thu(self, ho_ten, sdt, ngay=None):
        ma = ma_tiep_theo(self.hoc_thu, "HT")
        ban_ghi = DangKyHocThu(ma, ho_ten, sdt, ngay or date.today())
        self.hoc_thu[ban_ghi.ma] = ban_ghi
        return ban_ghi

    def cap_nhat_trang_thai_hoc_thu(self, ma, trang_thai):
        ban_ghi = self._lay(self.hoc_thu, ma, "đăng ký học thử")
        ban_ghi.trang_thai = trang_thai
        return ban_ghi

    def dang_ky_kiem_tra(self, ho_ten, sdt, email="", trinh_do="Mất gốc / Mới bắt đầu",
                         nhu_cau="Luyện thi IELTS", ngay=None):
        ma = ma_tiep_theo(self.kiem_tra, "KT")
        ban_ghi = DangKyKiemTra(ma, ho_ten, sdt, email, trinh_do, nhu_cau, ngay or date.today())
        self.kiem_tra[ban_ghi.ma] = ban_ghi
        return ban_ghi

    def cap_nhat_trang_thai_kiem_tra(self, ma, trang_thai):
        ban_ghi = self._lay(self.kiem_tra, ma, "đăng ký kiểm tra trình độ")
        ban_ghi.trang_thai = trang_thai
        return ban_ghi

    def dang_ky_tai_khoan_hoc_vien(self, ho_ten, sdt, ten_dang_nhap, mat_khau, xac_nhan_mat_khau):
        """Tạo tài khoản học viên mới; luôn khóa vai trò là 'hoc_vien' và băm mật khẩu."""
        ten = chuan_hoa_ten(ho_ten)
        if len(ten) < 2:
            raise DuLieuKhongHopLeError("Họ và tên phải có ít nhất 2 ký tự.")
        sdt_str = str(sdt or "").strip()
        if not kiem_tra_sdt(sdt_str):
            raise DuLieuKhongHopLeError("Số điện thoại phải gồm đúng 10 chữ số.")
        tai_khoan = str(ten_dang_nhap or "").strip().lower()
        if not kiem_tra_ten_dang_nhap(tai_khoan):
            raise DuLieuKhongHopLeError(
                "Email hoặc tên đăng nhập không hợp lệ (ít nhất 4 ký tự liền hoặc đúng dạng email)."
            )
        if tai_khoan in (self.ADMIN_EMAIL, "admin"):
            raise TrungMaError("Tên đăng nhập này được hệ thống bảo lưu.")
        if tai_khoan in self.tai_khoan or any(
            tk.email and tk.email == tai_khoan for tk in self.tai_khoan.values()
        ):
            raise TrungMaError("Email hoặc tên đăng nhập đã tồn tại trong hệ thống.")
        if len(str(mat_khau or "")) < 6:
            raise DuLieuKhongHopLeError("Mật khẩu phải có ít nhất 6 ký tự.")
        if mat_khau != xac_nhan_mat_khau:
            raise DuLieuKhongHopLeError("Mật khẩu nhập lại không khớp.")

        email_tk = tai_khoan if "@" in tai_khoan else ""
        hv = self.tim_hoc_vien_theo_sdt_hoac_email(sdt=sdt_str, email=email_tk)
        if hv is None:
            hv = HocVien(self.ma_hoc_vien_moi(), ten, "01/01/2000", sdt_str, email_tk)
            self.them_hoc_vien(hv)

        tk = TaiKhoan(
            ten_dang_nhap=tai_khoan,
            ho_ten=hv.ho_ten,
            sdt=sdt_str,
            email=email_tk or hv.email,
            mat_khau_hash=bam_mat_khau(mat_khau),
            vai_tro="hoc_vien",
            ma_hv=hv.ma,
        )
        self.tai_khoan[tk.ten_dang_nhap] = tk
        return tk

    
    def xac_thuc_tai_khoan(self, ten_dang_nhap, mat_khau):
        """Xác thực tài khoản Admin hoặc Học viên."""
        ident = str(ten_dang_nhap or "").strip().lower()

        if not ident or not mat_khau:
            return None

        # Kiểm tra tài khoản Admin
        if ident in ("admin", self.ADMIN_EMAIL):
            mat_khau_hash = getattr(
                self, "admin_password_hash",
                self._ADMIN_PASSWORD_HASH
            )

            if kiem_tra_mat_khau(mat_khau, mat_khau_hash):
                return TaiKhoan(
                    ten_dang_nhap=self.ADMIN_EMAIL,
                    ho_ten="Quản trị viên WiIELTS",
                    email=self.ADMIN_EMAIL,
                    mat_khau_hash=mat_khau_hash,
                    vai_tro="admin",
                )
            return None

        # Kiểm tra tài khoản Học viên
        tk = self.tai_khoan.get(ident)

        if tk is None:
            for item in self.tai_khoan.values():
                if item.email and item.email.lower() == ident:
                    tk = item
                    break

        if tk is not None and kiem_tra_mat_khau(
            mat_khau, tk.mat_khau_hash
        ):
            return tk

        return None

        """Xác thực tài khoản Admin hoặc Học viên dựa trên dữ liệu thực tế."""

    def doi_mat_khau(self, ten_dang_nhap, mat_khau_cu, mat_khau_moi, xac_nhan):
        """Đổi mật khẩu cho Admin hoặc Học viên."""
        ident = str(ten_dang_nhap or "").strip().lower()

        if not ident or not mat_khau_cu or not mat_khau_moi or not xac_nhan:
            raise DuLieuKhongHopLeError("Vui lòng nhập đầy đủ thông tin.")

        if len(mat_khau_moi) < 6:
            raise DuLieuKhongHopLeError("Mật khẩu mới phải có ít nhất 6 ký tự.")

        if mat_khau_moi != xac_nhan:
            raise DuLieuKhongHopLeError("Mật khẩu xác nhận không khớp.")

        # Tìm tài khoản theo tên đăng nhập hoặc email
        tk = self.tai_khoan.get(ident)

        if tk is None:
            for item in self.tai_khoan.values():
                if item.email and item.email.lower() == ident:
                    tk = item
                    break

        # Đổi mật khẩu Admin
        if ident in (self.ADMIN_EMAIL, "admin") and tk is None:
            if not kiem_tra_mat_khau(mat_khau_cu, self.admin_password_hash):
                raise DuLieuKhongHopLeError("Mật khẩu hiện tại không chính xác.")

            self.admin_password_hash = bam_mat_khau(mat_khau_moi)
            return

        # Đổi mật khẩu học viên
        if tk is None:
            raise DuLieuKhongHopLeError("Không tìm thấy tài khoản.")

        if not kiem_tra_mat_khau(mat_khau_cu, tk.mat_khau_hash):
            raise DuLieuKhongHopLeError("Mật khẩu hiện tại không chính xác.")

        tk.mat_khau_hash = bam_mat_khau(mat_khau_moi)

        ident = str(ten_dang_nhap or "").strip().lower()
        if not ident or not mat_khau:
            return None
        tk = self.tai_khoan.get(ident)
        if tk is None:
            for item in self.tai_khoan.values():
                if item.email and item.email.lower() == ident:
                    tk = item
                    break
        if tk is not None:
            return tk if kiem_tra_mat_khau(mat_khau, tk.mat_khau_hash) else None
        if ident in (self.ADMIN_EMAIL, "admin") and kiem_tra_mat_khau(mat_khau, self.admin_password_hash):
            return TaiKhoan(
                ten_dang_nhap=self.ADMIN_EMAIL,
                ho_ten="Quản trị viên WiIELTS",
                email=self.ADMIN_EMAIL,
                mat_khau_hash=self._ADMIN_PASSWORD_HASH,
                vai_tro="admin",
            )
        return None

    def thong_ke_hoc_phi_tong(self):
        dem = {"du": 0, "mot_phan": 0, "no": 0}
        for dk in self.dang_ky.values():
            dem[self.trang_thai_hoc_phi(dk)] += 1
        return dem

    def thong_ke_lop_tong(self):
        """Thống kê số lớp theo mức độ lấp đầy sĩ số."""
        cao = trung_binh = thap = 0
        for lop in self.lop_hoc.values():
            ty_le = (self.si_so(lop.ma) / lop.si_so_toi_da * 100) if lop.si_so_toi_da else 0
            if ty_le >= 75:
                cao += 1
            elif ty_le >= 40:
                trung_binh += 1
            else:
                thap += 1
        return {"tot": cao, "trung_gian": trung_binh, "can_chu_y": thap}

    # --------------------------------------------------- học phí và điểm
    def thu_hoc_phi(self, ma_dk, so_tien, ngay=None):
        self.lay_dang_ky(ma_dk).nop_tien(so_tien, ngay)

    def nhap_diem(self, ma_dk, diem_gk, diem_ck):
        self.lay_dang_ky(ma_dk).nhap_diem(diem_gk, diem_ck)

    # ---------------------------------------------------------- thống kê
    @staticmethod
    def phan_bo_xep_loai(ds_dang_ky):
        dem = {nhan: 0 for nhan in NHAN_XEP_LOAI}
        for dk in ds_dang_ky:
            dem[dk.xep_loai] += 1
        return dem

    def thong_ke_lop(self, ma_lop):
        lop = self.lay_lop(ma_lop)
        ds = self.dang_ky_cua_lop(ma_lop)
        diem = [dk.diem_tong_ket for dk in ds if dk.diem_tong_ket is not None]
        return {
            "ma": lop.ma, "ten": lop.ten, "si_so": len(ds), "toi_da": lop.si_so_toi_da,
            "ty_le_lap_day": len(ds) / lop.si_so_toi_da * 100,
            "diem_tb": tinh_trung_binh(*diem),
            "so_dat": sum(1 for d in diem if d >= 5),
            "phai_thu": sum(dk.phai_dong for dk in ds),
            "da_thu": sum(dk.da_dong for dk in ds),
            "cong_no": sum(dk.cong_no for dk in ds),
            "phan_bo": self.phan_bo_xep_loai(ds),
        }

    def doanh_thu_theo_khoa(self):
        ket_qua = {ma: {"ma": ma, "ten": k.ten, "so_hv": 0, "phai_thu": 0, "da_thu": 0, "cong_no": 0}
                   for ma, k in self.khoa_hoc.items()}
        for dk in self.dang_ky.values():
            lop = self.lop_hoc.get(dk.ma_lop)
            if lop is None or lop.ma_khoa not in ket_qua:
                continue
            dong = ket_qua[lop.ma_khoa]
            dong["so_hv"] += 1
            dong["phai_thu"] += dk.phai_dong
            dong["da_thu"] += dk.da_dong
            dong["cong_no"] += dk.cong_no
        return ket_qua

    def danh_sach_cong_no(self):
        """Danh sách đăng ký còn nợ học phí, nợ nhiều xếp trước."""
        ds = [dk for dk in self.dang_ky.values() if dk.cong_no > 0]
        return sorted(ds, key=lambda dk: dk.cong_no, reverse=True)

    def tong_quan(self):
        return {
            "hoc_vien": len(self.hoc_vien), "giao_vien": len(self.giao_vien),
            "khoa_hoc": len(self.khoa_hoc), "lop_hoc": len(self.lop_hoc),
            "dang_ky": len(self.dang_ky),
            "da_thu": sum(dk.da_dong for dk in self.dang_ky.values()),
            "cong_no": sum(dk.cong_no for dk in self.dang_ky.values()),
        }

    # -------------------------------------------------------- chứng nhận
    def xuat_chung_nhan(self, ma_dk, thu_muc="chung_nhan"):
        """Xuất chứng nhận hoàn thành khóa học dạng HTML (mở bằng trình duyệt để in)."""
        dk = self.lay_dang_ky(ma_dk)
        if dk.diem_tong_ket is None:
            raise RangBuocError("Học viên chưa có đủ điểm giữa kỳ và cuối kỳ.")
        if dk.diem_tong_ket < 5:
            raise RangBuocError(f"Điểm tổng kết {dk.diem_tong_ket} < 5, chưa đủ điều kiện cấp chứng nhận.")
        if dk.cong_no > 0:
            raise RangBuocError(f"Học viên còn nợ học phí {dinh_dang_tien(dk.cong_no)}.")
        hv = self.lay_hoc_vien(dk.ma_hv)
        lop = self.lay_lop(dk.ma_lop)
        khoa = self.lay_khoa(lop.ma_khoa)
        gv = self.lay_giao_vien(lop.ma_gv)
        e = html.escape
        noi_dung = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><title>Chứng nhận {e(dk.ma)}</title>
<style>
body{{font-family:Georgia,serif;background:#f4f1ea;margin:0;padding:30px}}
.khung{{max-width:760px;margin:auto;background:#fff;border:10px double #8a6d3b;padding:50px;text-align:center}}
h1{{color:#8a6d3b;letter-spacing:3px}} .ten{{font-size:34px;margin:18px 0;color:#222}}
.phu{{color:#555;margin:6px 0}} .ky{{display:flex;justify-content:space-between;margin-top:60px}}
</style></head><body><div class="khung">
<div class="phu">{e(TEN_TRUNG_TAM)}</div>
<h1>CHỨNG NHẬN HOÀN THÀNH KHÓA HỌC</h1>
<p class="phu">Chứng nhận học viên</p>
<div class="ten">{e(hv.ho_ten)}</div>
<p class="phu">Mã học viên: {e(hv.ma)} &nbsp;|&nbsp; Ngày sinh: {format_date(hv.ngay_sinh)}</p>
<p>đã hoàn thành khóa <b>{e(khoa.ten)}</b> ({e(khoa.LOAI)}) – lớp <b>{e(lop.ten)}</b></p>
<p>Điểm tổng kết: <b>{dk.diem_tong_ket:.2f}</b> – Xếp loại: <b>{e(dk.xep_loai)}</b></p>
<div class="ky"><div>Giáo viên phụ trách<br><br><br><b>{e(gv.ho_ten)}</b></div>
<div>TP. Hồ Chí Minh, ngày {date.today():%d/%m/%Y}<br>Giám đốc trung tâm<br><br><br></div></div>
<p class="phu">Số chứng nhận: CN-{e(dk.ma)}</p>
</div></body></html>"""
        try:
            os.makedirs(thu_muc, exist_ok=True)
            duong_dan = os.path.join(thu_muc, f"ChungNhan_{dk.ma}.html")
            with open(duong_dan, "w", encoding="utf-8") as f:
                f.write(noi_dung)
        except OSError as loi:
            raise FileDuLieuError(f"Không ghi được file chứng nhận: {loi}") from loi
        return duong_dan

    # --------------------------------------------------- lưu / nạp dữ liệu
    def to_dict(self):
        return {
            "hoc_vien": [x.to_dict() for x in self.hoc_vien.values()],
            "giao_vien": [x.to_dict() for x in self.giao_vien.values()],
            "khoa_hoc": [x.to_dict() for x in self.khoa_hoc.values()],
            "lop_hoc": [x.to_dict() for x in self.lop_hoc.values()],
            "dang_ky": [x.to_dict() for x in self.dang_ky.values()],
            "hoc_thu": [x.to_dict() for x in self.hoc_thu.values()],
            "kiem_tra": [x.to_dict() for x in self.kiem_tra.values()],
            "tai_khoan": [x.to_dict() for x in self.tai_khoan.values()],
            "admin_password_hash": self.admin_password_hash,
        }

    def nap_tu_dict(self, du_lieu):
        """Nạp dữ liệu; bản ghi lỗi bị bỏ qua và được ghi vào danh sách cảnh báo + error.log."""
        canh_bao = []
        self.admin_password_hash = du_lieu.get("admin_password_hash", self._ADMIN_PASSWORD_HASH)

        def nap(ten_muc, kho, tao, kiem_tra=None):
            for i, d in enumerate(du_lieu.get(ten_muc, []), start=1):
                try:
                    doi_tuong = tao(d)
                    if kiem_tra:
                        kiem_tra(doi_tuong)
                    self._them(kho, doi_tuong, ten_muc)
                except (TrungTamError, KeyError, TypeError, AttributeError) as loi:
                    thong_bao = f"Bỏ qua bản ghi {ten_muc} #{i}: {loi}"
                    canh_bao.append(thong_bao)
                    ghi_log("NAP_DU_LIEU", thong_bao)

        nap("hoc_vien", self.hoc_vien, HocVien.tu_dict)
        nap("giao_vien", self.giao_vien, GiaoVien.tu_dict)
        nap("khoa_hoc", self.khoa_hoc, KhoaHoc.tu_dict)
        nap("lop_hoc", self.lop_hoc, LopHoc.tu_dict, self._kiem_tra_tham_chieu_lop)
        nap("dang_ky", self.dang_ky, DangKy.tu_dict, self._kiem_tra_tham_chieu_dang_ky)
        nap("hoc_thu", self.hoc_thu, DangKyHocThu.tu_dict)
        nap("kiem_tra", self.kiem_tra, DangKyKiemTra.tu_dict)
        nap("tai_khoan", self.tai_khoan, TaiKhoan.tu_dict)
        return canh_bao

    def _kiem_tra_tham_chieu_dang_ky(self, dk):
        self.lay_hoc_vien(dk.ma_hv)
        self.lay_lop(dk.ma_lop)
