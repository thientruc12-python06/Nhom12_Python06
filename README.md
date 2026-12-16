# WiIELTS – Quản lý trung tâm ngoại ngữ

Ứng dụng desktop Python/Tkinter quản lý học viên, giáo viên, khóa học, lớp học, đăng ký, học phí, điểm số và thống kê.

## Cấu trúc dự án

- `main.py`: điểm chạy chương trình.
- `app/`: mã nguồn chính (giao diện, nghiệp vụ, mô hình, lưu trữ và tiện ích).
- `data/`: dữ liệu JSON/CSV của chương trình.
- `tools/`: công cụ thu thập, nhập và tạo dữ liệu mẫu; không cần chạy khi sử dụng ứng dụng thường ngày.
- `tests/`: kiểm thử tự động.
- `docs/`: báo cáo, trạng thái build và hướng dẫn cập nhật.
- `archive/`: bản sao lưu cũ, chỉ để tham khảo.

## Yêu cầu

- Python 3.8 trở lên.
- Tkinter.
- Cài thư viện phụ trợ (chỉ cần khi sử dụng công cụ thu thập dữ liệu): `pip install -r requirements.txt`.

## Chạy ứng dụng

Mở terminal tại thư mục `WiIELTS`, chạy:

```bash
python main.py
```

Dữ liệu mặc định nằm tại `data/trung_tam.json`. Có thể chỉ định file dữ liệu khác:

```bash
python main.py data/trung_tam.json
```

## Kiểm thử

```bash
python -m unittest discover -s tests -v
```

## Tài khoản Admin demo

- Email: `admin@trungtam.vn`
- Mật khẩu mặc định: `Admin@123` (nếu chưa được thay đổi trong dữ liệu).
