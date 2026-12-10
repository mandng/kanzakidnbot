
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


def format_gold(value):
    # API có thể trả giá vàng dưới dạng chuỗi
    digits = re.sub(r"[^\d-]", "", str(value))

    if not digits:
        return "Không rõ"

    return f"{int(digits):,}"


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
