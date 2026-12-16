BANG_MAU = {
    # Bảng màu chính đồng bộ
    "navy": "#123B70",          # Xanh navy
    "chinh": "#2675C9",         # Xanh dương chính
    "hover": "#174F91",         # Xanh dương đậm khi hover
    "xanh_nhat": "#DCEEFF",     # Xanh nhạt
    "nen": "#F2F7FC",           # Nền xanh trắng
    "trang": "#FFFFFF",         # Trắng
    "chu_chinh": "#1E293B",     # Chữ chính
    "chu_phu": "#64748B",       # Chữ phụ

    # Màu ngữ nghĩa trạng thái & biểu đồ
    "do": "#DC2626",            # Đỏ cảnh báo / còn nợ / yếu
    "do_hover": "#B91C1C",      # Đỏ đậm khi hover
    "vang": "#F59E0B",          # Vàng / khá / trung gian
    "cam": "#EA580C",           # Cam / thanh toán một phần / trung bình
    "thanh_cong": "#16A34A",    # Xanh thành công / đã thanh toán đủ
    "xanh_la_dam": "#15803D",   # Xanh lá đậm / xuất sắc

    # Sắc độ phụ trợ cho viền & thẻ
    "vien": "#CFE2F7",          # Viền mảnh cho thẻ, ô nhập, bảng
    "card_1": "#DCEEFF",        # Nền banner thẻ 1
    "card_2": "#EBF4FF",        # Nền banner thẻ 2
    "card_3": "#D0E5FC",        # Nền banner thẻ 3
    "chu_nhat": "#DCEEFF",      # Chữ phụ trên nền xanh navy
}


def gan_hover(widget, bg_thuong, bg_hover, fg_thuong=None, fg_hover=None):
    """Gắn hiệu ứng đổi màu khi rê chuột vào/ra cho widget Tkinter."""
    def khi_vao(_event):
        cau_hinh = {"background": bg_hover}
        if fg_hover is not None:
            cau_hinh["foreground"] = fg_hover
        widget.configure(**cau_hinh)

    def khi_ra(_event):
        cau_hinh = {"background": bg_thuong}
        if fg_thuong is not None:
            cau_hinh["foreground"] = fg_thuong
        widget.configure(**cau_hinh)

    widget.bind("<Enter>", khi_vao, add="+")
    widget.bind("<Leave>", khi_ra, add="+")
