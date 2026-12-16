import json
import os
import pandas as pd


PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "data", "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def doc_du_lieu(duong_dan):
    """Đọc dữ liệu từ file JSON đồ án."""

    try:
        with open(
            duong_dan,
            "r",
            encoding="utf-8"
        ) as file:
            data = json.load(file)

        print("Đọc dữ liệu thành công!")
        return data

    except FileNotFoundError:
        print("Không tìm thấy file JSON!")
        return None

    except json.JSONDecodeError:
        print("File JSON không đúng định dạng!")
        return None


def xuat_nhom_du_lieu(data):
    """Tách và xuất từng nhóm dữ liệu."""

    cac_nhom = [
        "hoc_vien",
        "giao_vien",
        "khoa_hoc",
        "lop_hoc",
        "dang_ky"
    ]

    for ten_nhom in cac_nhom:

        danh_sach = data.get(ten_nhom, [])

        if not isinstance(danh_sach, list):
            print("Dữ liệu không hợp lệ:", ten_nhom)
            continue

        ket_qua = []
        da_co_ma = set()

        for item in danh_sach:

            ma = item.get("ma")

            if ma and ma in da_co_ma:
                continue

            if ma:
                da_co_ma.add(ma)

            ket_qua.append(item)

        json_path = os.path.join(
            OUTPUT_DIR,
            f"{ten_nhom}.json"
        )

        with open(
            json_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                ket_qua,
                file,
                ensure_ascii=False,
                indent=4
            )

        csv_path = os.path.join(
            OUTPUT_DIR,
            f"{ten_nhom}.csv"
        )

        df = pd.DataFrame(ket_qua)

        df.to_csv(
            csv_path,
            index=False,
            encoding="utf-8-sig"
        )

        print(
            f"{ten_nhom}: {len(ket_qua)} bản ghi"
        )

    print("\nĐã hoàn thành xuất dữ liệu!")


def import_project_json(duong_dan):

    data = doc_du_lieu(duong_dan)

    if data is None:
        return

    xuat_nhom_du_lieu(data)


if __name__ == "__main__":

    duong_dan = input(
        "Nhập đường dẫn file trung_tam.json: "
    ).strip().strip('"')

    import_project_json(duong_dan)
