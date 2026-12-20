"""Скачивает значения питомцев с amvgg.com (все варианты) и пишет data.json.
Значения сохраняются во Frost, сайт сам переводит их в Ride Pot (1 RP = 0.014 Frost)."""
import re, json, time, requests
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup

B = "https://amvgg.com"
H = {"User-Agent": "Mozilla/5.0"}
VARS = ["", "F", "R", "FR", "N", "NF", "NR", "NFR", "M", "MF", "MR", "MFR"]

def page(url):
    for _ in range(3):
        try:
            r = requests.get(url, headers=H, timeout=25)
            if r.status_code == 200:
                return BeautifulSoup(r.text, "html.parser")
        except requests.RequestException:
            pass
        time.sleep(1.5)
    return None

def one(name):
    out, rarity = {}, "Other"
    for v in VARS:
        url = f"{B}/pet/{name.replace(' ', '_')}" + (f"?variant={v.lower()}" if v else "")
        soup = page(url)
        if not soup:
            continue
        t = re.sub(r"\s+", " ", soup.get_text(" "))
        m = re.search(r"is an? (Common|Uncommon|Rare|Ultra-Rare|Legendary) pet", t)
        if m:
            rarity = m.group(1)
        h1 = soup.find("h1")
        label = h1.get_text(" ", strip=True)[: -len(name)].strip().upper() if h1 else None
        val = re.search(r"Value ([\d.,]+)", t)
        # берём вариант только если заголовок страницы подтверждает нужный вариант
        if val and (label == v or (v == "" and label in ("", None))):
            out[v or "Regular"] = float(val.group(1).replace(",", ""))
        time.sleep(0.05)
    return {"name": name, "rarity": rarity, "variants": out}

html = page(f"{B}/values/pets")
text = re.sub(r"\s+", " ", html.get_text(" ")).split("Ride Pot", 1)[-1]
rx = r"(.+?) Value ([\d.,]+) Demand [★☆ ]+F R N M (?:\d+|an?) \w+ ago"
names = [m.group(1).strip() for m in re.finditer(rx, text)]
print(len(names), "питомцев в списке")

with ThreadPoolExecutor(6) as ex:
    pets = list(ex.map(one, names))
pets = [p for p in pets if p["variants"]]
json.dump({"updated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "pets": pets},
          open("data.json", "w", encoding="utf-8"), ensure_ascii=False)
print(len(pets), "питомцев записано")
