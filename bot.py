import os
import re
import requests
from datetime import datetime, timezone, timedelta

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()

UA = {"User-Agent": "Mozilla/5.0"}


def crypto_and_gold():
    r = requests.get(
        "https://api.coingecko.com/api/v3/simple/price",
        params={
            "ids": "bitcoin,ethereum,pax-gold",
            "vs_currencies": "usd",
            "include_24hr_change": "true"
        },
        headers=UA,
        timeout=20
    )
    r.raise_for_status()
    return r.json()


def line(name, d):
    price = float(d["usd"])
    ch = float(d.get("usd_24h_change") or 0)
    arrow = "🟢" if ch >= 0 else "🔴"

    return f"{name}: ${price:,.0f} {arrow} {ch:+.2f}%/24h"


def _parse_number(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)

    s = str(value).strip()
    if not s:
        return None

    # Giữ số, dấu chấm, dấu phẩy, dấu trừ
    s = re.sub(r"[^\d.,-]", "", s)
    if not s or s in ("-", ".", ","):
        return None

    # Nếu có cả dấu chấm và dấu phẩy: xác định dấu thập phân nằm ở cuối
    if "." in s and "," in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        # Nếu phần sau dấu phẩy có đúng 3 chữ số (vd: 132,500) -> dấu phân cách nghìn
        if len(parts) == 2 and len(parts[1]) == 3:
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    elif "." in s:
        parts = s.split(".")
        # Nếu phần sau dấu chấm có đúng 3 chữ số (vd: 132.500) -> dấu phân cách nghìn
        if len(parts) == 2 and len(parts[1]) == 3:
            s = s.replace(".", "")

    try:
        return float(s)
    except ValueError:
        return None


def format_gold(value):
    num = _parse_number(value)
    if num is None or num <= 0:
        return "Không rõ"

    # Chuẩn hóa về đơn vị VNĐ (1 lượng)
    if num < 1_000:
        # Ví dụ: 132.5 (triệu đồng) -> 132,500,000
        vnd = num * 1_000_000
    elif num < 1_000_000:
        # Ví dụ: 132500 (nghìn đồng) -> 132,500,000
        vnd = num * 1_000
    elif num > 1_000_000_000:
        # Ví dụ: 1,325,000,000 (dư 1 số 0) -> 132,500,000
        vnd = num / 10
    else:
        vnd = num

    return f"{round(vnd):,}"


def sjc():
    try:
        response = requests.get(
            "https://vapi.vnappmob.com/api/request_api_key",
            params={"scope": "gold"},
            headers=UA,
            timeout=20
        )
        response.raise_for_status()

        k = response.json()["results"]
        h = {"Authorization": f"Bearer {k}", **UA}

        for path in ("/api/v2/gold/sjc", "/api/gold/sjc"):
            r = requests.get(
                "https://vapi.vnappmob.com" + path,
                headers=h,
                timeout=20
            )

            if r.ok:
                data = r.json()["results"][0]

                buy = format_gold(data["buy_1l"])
                sell = format_gold(data["sell_1l"])

                return f"SJC (1 lượng): mua {buy} – bán {sell} đ"

        print("SJC error: Không tìm thấy dữ liệu SJC")

    except Exception as e:
        print("SJC error:", repr(e))

    return "SJC: chưa lấy được hôm nay (nguồn lỗi)"


def main():
    now = datetime.now(
        timezone(timedelta(hours=7))
    ).strftime("%d/%m/%Y %H:%M")

    parts = [f"☀️ Bản tin sáng {now}", ""]

    try:
        d = crypto_and_gold()

        parts += [
            "🥇 " + line("Vàng TG (XAU/USD ≈ PAXG)", d["pax-gold"]),
            "₿ " + line("BTC", d["bitcoin"]),
            "Ξ " + line("ETH", d["ethereum"])
        ]

    except Exception as e:
        print("Price error:", repr(e))
        parts.append("Không lấy được giá quốc tế hôm nay.")

    parts.append("🇻🇳 " + sjc())
    parts.append("")
    parts.append("chúc thí chủ ngày mới zui zẻ")

    message = "\n".join(parts)

    response = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={
            "chat_id": CHAT_ID,
            "text": message
        },
        timeout=20
    )

    if not response.ok:
        print("TELEGRAM ERROR:", response.status_code)
        print("TELEGRAM RESPONSE:", response.text)
        response.raise_for_status()

    print("Telegram sent successfully!")
    print(message)


if __name__ == "__main__":
    main()
