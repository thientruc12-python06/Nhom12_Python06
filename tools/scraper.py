import requests
from bs4 import BeautifulSoup
import json
import os
import re
from urllib.parse import urljoin, urlparse

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "data", "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    )
}


def lay_noi_dung_website(url):
    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20
        )
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        return response.text

    except requests.RequestException as e:
        print("Lỗi kết nối:", e)
        return None


def lam_sach(text):
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def xuat_json(data, filename):
    path = os.path.join(OUTPUT_DIR, filename)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("Đã xuất:", path)


def thu_thap_khoa_hoc(url, soup):
    danh_sach = []
    da_co = set()

    # Tìm các tiêu đề có chứa tên chương trình
    tu_khoa = [
        "happy kids",
        "superkids",
        "young leaders",
        "pre-ielts",
        "ielts",
        "italk",
        "giao tiếp",
        "người mất gốc",
        "mẫu giáo",
        "tiểu học",
        "trung học"
    ]

    for heading in soup.find_all(["h1", "h2", "h3", "h4"]):
        ten = lam_sach(heading.get_text(" ", strip=True))
        ten_lower = ten.lower()

        if not ten:
            continue

        if not any(tu in ten_lower for tu in tu_khoa):
            continue

        if ten_lower in da_co:
            continue

        da_co.add(ten_lower)

        parent = heading.parent
        mo_ta = ""

        # Tìm phần mô tả gần tiêu đề
        for _ in range(3):
            if parent is None:
                break

            p = parent.find("p")

            if p:
                mo_ta = lam_sach(p.get_text(" ", strip=True))
                if mo_ta:
                    break

            parent = parent.parent

        link = heading.find("a")

        if link and link.get("href"):
            duong_dan = urljoin(url, link["href"])
        else:
            duong_dan = url

        danh_sach.append({
            "ma": f"VUS_KH{len(danh_sach) + 1:03d}",
            "ten": ten,
            "loai": "Khóa học tiếng Anh",
            "doi_tuong": "",
            "thoi_luong": "",
            "hoc_phi_tham_khao": "",
            "mo_ta": mo_ta,
            "url": duong_dan,
            "nguon": urlparse(url).netloc
        })

    return danh_sach


def thu_thap_giao_vien(url, soup):
    danh_sach = []
    da_co = set()

    # Tìm ảnh có alt chứa tên giáo viên
    for img in soup.find_all("img"):
        alt = lam_sach(img.get("alt", ""))

        if not alt:
            continue

        ten = re.sub(
            r"^(thầy|cô|giáo viên)\s+",
            "",
            alt,
            flags=re.IGNORECASE
        ).strip()

        if not re.search(
            r"(thầy|cô)",
            alt,
            flags=re.IGNORECASE
        ):
            continue

        if ten.lower() in da_co:
            continue

        da_co.add(ten.lower())

        # Tìm số năm kinh nghiệm trong phần nội dung gần ảnh
        parent = img.parent
        noi_dung = ""

        for _ in range(4):
            if parent is None:
                break

            noi_dung = lam_sach(
                parent.get_text(" ", strip=True)
            )

            if re.search(r"\d+\s*năm", noi_dung, re.IGNORECASE):
                break

            parent = parent.parent

        kinh_nghiem = ""

        ket_qua = re.search(
            r"\+?\s*(\d+)\s*năm",
            noi_dung,
            re.IGNORECASE
        )

        if ket_qua:
            kinh_nghiem = ket_qua.group(1) + " năm"

        danh_sach.append({
            "ma": f"VUS_GV{len(danh_sach) + 1:03d}",
            "ho_ten": ten,
            "kinh_nghiem": kinh_nghiem,
            "nguon": url
        })

    return danh_sach


def chay_thu_thap(url):
    print("\nĐang kết nối website VUS...")

    html = lay_noi_dung_website(url)

    if html is None:
        return

    soup = BeautifulSoup(html, "html.parser")

    khoa_hoc = thu_thap_khoa_hoc(url, soup)
    giao_vien = thu_thap_giao_vien(url, soup)

    print("\n===== KHÓA HỌC =====")
    print("Số khóa học tìm thấy:", len(khoa_hoc))

    for item in khoa_hoc:
        print("-", item["ten"])

    print("\n===== GIÁO VIÊN =====")
    print("Số hồ sơ tìm thấy:", len(giao_vien))

    for item in giao_vien:
        print("-", item["ho_ten"], item["kinh_nghiem"])

    xuat_json(khoa_hoc, "khoa_hoc_vus.json")
    xuat_json(giao_vien, "giao_vien_vus.json")

    print("\nĐã hoàn thành thu thập dữ liệu!")
