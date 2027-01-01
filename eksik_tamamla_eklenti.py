import json
import os
import re
import subprocess
import time
from datetime import datetime
from ddgs import DDGS

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")

GELISMIS_PARCA_SOZLUGU = {
    "Yağ Filtresi": ["yağ filtresi oem", "oil filter oem"],
    "Hava Filtresi": ["hava filtresi oem", "air filter oem"],
    "Fren Balatası": ["ön fren balatası oem", "front brake pads oem"],
    "Fren Diski": ["ön fren diski oem", "front brake disc oem"],
    "Triger Seti": ["triger seti oem", "timing belt kit oem"],
    "Devirdaim": ["devirdaim su pompası oem", "water pump oem"],
    "Debriyaj Seti": ["debriyaj baskı balata seti oem", "clutch kit oem", "debriyaj seti parça kodu"],
    "Volant (Otomatik)": ["volant dişlisi oem", "dual mass flywheel oem", "volant parça kodu"],
    "Buji Takımı": ["ateşleme bujisi oem", "spark plug oem"],
    "Enjektör": ["yakıt enjektörü oem", "fuel injector oem"],
    "Motor Takozu": ["motor takozu oem", "engine mount oem", "motor kulağı oem"],
    "Şanzıman Takozu": ["şanzıman takozu oem", "gearbox mount oem", "şanzıman kulağı oem"],
}

def tek_eksik_ara(marka, model, yil_bas, kategori):
  sorgular = GELISMIS_PARCA_SOZLUGU.get(kategori, [f"{kategori} oem"])
  yasakli = {
      "ORIJINAL", "FILTRESI", "BALATASI", "TAKIMI", "SORGULANACAK",
      "TURKIYE", "GARANTILI", "DEBRIYAJ", "AUTODOC", "ORIGINAL",
      "REPLACEMENT", "GENUINE", "WARRANTY", "QUALITY", "HYUNDAI"
  }

  for terim in sorgular:
    sorgu = f"{marka} {model} {yil_bas} {terim}"
    try:
      with DDGS() as ddgs:
        sonuclar = list(ddgs.text(sorgu, max_results=6))
        birlesik = " ".join([f"{s.get('title', '')} {s.get('body', '')}" for s in sonuclar])
        adaylar = re.findall(r"\b[A-Z0-9\-]{7,14}\b", birlesik.upper())
        for ham in adaylar:
          kod = ham.replace("-", "")
          if len(kod) < 7 or len(kod) > 13 or kod in yasakli:
            continue
          if sum(c.isdigit() for c in kod) >= 4 and not kod.startswith(("201", "202")):
            return kod
    except Exception:
      time.sleep(2)
    time.sleep(0.9)

  return "Sorgulanacak"

def kalan_eksikleri_tamamla(dosya_yolu="veriler.json"):
  if not os.path.exists(dosya_yolu):
    return

  with open(dosya_yolu, "r", encoding="utf-8") as f:
    veriler = json.load(f)

  bugun = datetime.now().strftime("%Y-%m-%d")
  kurtarilan = 0

  print("-> [Eklenti 1] Kalan son 'Sorgulanacak' satırları taranıyor...")
  for arac in veriler:
    eksikler = [p for p in arac.get("parcalar", []) if p.get("oem_kodu") == "Sorgulanacak"]
    if not eksikler:
      continue

    arac_degisti = False
    for p in eksikler:
      yeni_kod = tek_eksik_ara(arac["marka"], arac["model"], arac["yil_baslangic"], p["kategori"])
      if yeni_kod != "Sorgulanacak":
        p["oem_kodu"] = yeni_kod
        p["son_guncelleme"] = bugun
        arac_degisti = True
        kurtarilan += 1
        print(f"   [+] {arac['marka']} {arac['model']} | {p['kategori']} -> {yeni_kod}")

    if arac_degisti:
      with open(dosya_yolu, "w", encoding="utf-8") as f:
        json.dump(veriler, f, ensure_ascii=False, indent=2)

  if kurtarilan > 0:
    subprocess.run(["git", "add", "."], check=False)
    subprocess.run(["git", "commit", "-m", f"Eklenti: {kurtarilan} eksik OEM tamamlandi"], check=False)
    subprocess.run(["git", "push", "origin", "main"], check=False)

  print(f"   [OK] Eksik tamamlama eklentisi bitti. Toplam {kurtarilan} parça daha dolduruldu.")

