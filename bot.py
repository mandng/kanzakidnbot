import os, requests
from datetime import datetime, timezone, timedelta

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
UA = {"User-Agent": "Mozilla/5.0"}


def crypto_and_gold():
    r = requests.get(
        "https://api.coingecko.com/api/v3/simple/price",
        params={"ids": "bitcoin,ethereum,pax-gold", "vs_currencies": "usd",
                "include_24hr_change": "true"},
        headers=UA, timeout=20)
    r.raise_for_status()
    return r.json()


def line(name, d):
    ch = d.get("usd_24h_change") or 0
    arrow = "🟢" if ch >= 0 else "🔴"
    return f"{name}: ${d['usd']:,.0f} {arrow} {ch:+.2f}%/24h"


def sjc():
    try:
        k = requests.get("https://vapi.vnappmob.com/api/request_api_key",
                         params={"scope": "gold"}, headers=UA, timeout=20).json()["results"]
        h = {"Authorization": f"Bearer {k}", **UA}
        for path in ("/api/v2/gold/sjc", "/api/gold/sjc"):
            r = requests.get("https://vapi.vnappmob.com" + path, headers=h, timeout=20)
            if r.ok:
                d = r.json()["results"][0]
                return f"SJC (1 lượng): mua {d['buy_1l']:,.0f} – bán {d['sell_1l']:,.0f} đ"
    except Exception as e:
        print("SJC error:", e)
    return "SJC: chưa lấy được hôm nay (nguồn lỗi)"


def main():
    now = datetime.now(timezone(timedelta(hours=7))).strftime("%d/%m/%Y %H:%M")
    parts = [f"☀️ Bản tin sáng {now}", ""]
    try:
        d = crypto_and_gold()
        parts += ["🥇 " + line("Vàng TG (XAU/USD ≈ PAXG)", d["pax-gold"]),
                  "₿ " + line("BTC", d["bitcoin"]),
                  "Ξ " + line("ETH", d["ethereum"])]
    except Exception as e:
        print("price error:", e)
        parts.append("Không lấy được giá quốc tế hôm nay.")
    parts.append("🇻🇳 " + sjc())
    requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                  json={"chat_id": CHAT_ID, "text": "\n".join(parts)}, timeout=20).raise_for_status()


if __name__ == "__main__":
    main()