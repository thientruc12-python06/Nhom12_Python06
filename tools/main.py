from scraper import chay_thu_thap


def main():
    print("=" * 55)
    print("CÔNG CỤ THU THẬP DỮ LIỆU TRUNG TÂM VUS")
    print("=" * 55)

    url = input(
        "\nNhập URL website (Enter để sử dụng VUS): "
    ).strip()

    if not url:
        url = "https://vus.edu.vn/"

    if not url.startswith(("http://", "https://")):
        print("URL không hợp lệ!")
        return

    chay_thu_thap(url)


if __name__ == "__main__":
    main()
