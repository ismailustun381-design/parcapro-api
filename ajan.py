import json
import os
import re
import subprocess
import time
from datetime import datetime
from ddgs import DDGS

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")

CIKTI_DOSYA = "veriler.json"

MOTOR_KODU_HARITASI = [
    ("1.5 dci", "K9K"),
    ("1.3 tce", "H5H"),
    ("1.2 tce", "H5F"),
    ("0.9 tce", "H4B"),
    ("1.0 tce", "H4D"),
    ("1.6 dci", "R9M"),
    ("1.3 multijet", "199A3000"),
    ("1.6 multijet", "955A3000"),
    ("1.4 fire", "350A1000"),
    ("1.6 tdi", "CLHA CXXB"),
    ("2.0 tdi", "CRLB DFGA"),
    ("1.4 tsi", "CZCA"),
    ("1.5 tsi", "DADA"),
    ("1.0 tsi", "CHZJ"),
    ("1.5 tdci", "XWDA"),
    ("1.5 ecoblue", "ZTGA"),
    ("1.6 tdci", "T1DB"),
    ("1.0 ecoboost", "M1DA"),
    ("1.6 cdti", "B16DTH"),
    ("1.3 cdti", "A13DTE"),
    ("1.2 puretech", "HN05"),
    ("1.5 bluehdi", "YH01"),
    ("1.6 hdi", "9H06"),
    ("1.6 crdi", "D4FB"),
    ("1.4 mpi", "G4LC"),
    ("1.8 hybrid", "2ZR-FXE"),
    ("1.6 valvematic", "1ZR-FAE"),
    ("1.5 vtec", "L15B7"),
    ("1.6 i-dtec", "N16A1"),
]

GLOBAL_PARCA_SOZLUGU = {
    "Yağ Filtresi": ("yağ filtresi", "oil filter"),
    "Hava Filtresi": ("hava filtresi", "air filter"),
    "Fren Balatası": ("ön fren balatası", "front brake pads"),
    "Fren Diski": ("ön fren diski", "front brake disc"),
    "Triger Seti": ("triger seti", "timing belt kit"),
    "Devirdaim": ("devirdaim su pompası", "water pump"),
    "Debriyaj Seti": ("debriyaj seti", "clutch kit"),
    "Volant (Otomatik)": ("volant dişlisi", "flywheel"),
    "Buji Takımı": ("ateşleme bujisi", "spark plug"),
    "Enjektör": ("yakıt enjektörü", "fuel injector"),
    "Motor Takozu": ("motor takozu", "engine mount"),
    "Şanzıman Takozu": ("şanzıman takozu", "gearbox mount"),
}

def motor_kodu_bul(arac_tam_ad):
  dusuk = arac_tam_ad.lower()
  for anahtar, kod in MOTOR_KODU_HARITASI:
    if anahtar in dusuk:
      return kod
  return ""

def gelismis_oem_ara(marka, model, kasa_kodu, motor_kodu, kategori):
  tr_terim, en_terim = GLOBAL_PARCA_SOZLUGU.get(
      kategori, (kategori.lower(), kategori.lower())
  )
  arac_kisa = f"{marka} {model}"
  kasa_ek = kasa_kodu if kasa_kodu and kasa_kodu != "GEN" else ""

  sorgu_listesi = [
      (f"{arac_kisa} {motor_kodu} {tr_terim} oem", "tr-tr"),
      (f"{arac_kisa} {kasa_ek} {en_terim} oem", "wt-wt"),
      (f"{marka} {motor_kodu} {en_terim} part number", "wt-wt"),
  ]

  yasakli = {
      "ORIJINAL", "FILTRESI", "BALATASI", "TAKIMI", "SORGULANACAK",
      "TURKIYE", "GARANTILI", "ATESLEME", "MOTORU", "AUTODOC",
      "ORIGINAL", "REPLACEMENT", "GENUINE", "WARRANTY", "QUALITY"
  }

  for sorgu, bolge in sorgu_listesi:
    try:
      with DDGS() as ddgs:
        sonuclar = list(ddgs.text(sorgu.strip(), region=bolge, max_results=6))
        birlesik = " ".join(
            [f"{s.get('title', '')} {s.get('body', '')}" for s in sonuclar]
        )
        adaylar = re.findall(r"\b[A-Z0-9\-]{7,14}\b", birlesik.upper())
        for ham in adaylar:
          kod = ham.replace("-", "")
          if len(kod) < 7 or len(kod) > 13 or kod in yasakli:
            continue
          rakam = sum(c.isdigit() for c in kod)
          if rakam >= 4 and not kod.startswith("201") and not kod.startswith("202"):
            return kod
    except Exception:
      time.sleep(2)
    time.sleep(0.8)

  return "Sorgulanacak"

def githuba_gonder(mesaj):
  subprocess.run(["git", "add", "."], check=False)
  subprocess.run(["git", "commit", "-m", mesaj], check=False)
  subprocess.run(["git", "push", "origin", "main"], check=False)

def main():
  if not os.path.exists(CIKTI_DOSYA):
    print("veriler.json bulunamadı!")
    return

  with open(CIKTI_DOSYA, "r", encoding="utf-8") as f:
    veriler = json.load(f)

  bugun = datetime.now().strftime("%Y-%m-%d")
  toplam_kurtarilan = 0

  print(f"[{bugun}] Motor Kodlu & Global Katalog OEM Onarım Ajanı başladı...")

  for arac in veriler:
    arac_tam = f"{arac.get('marka', '')} {arac.get('model', '')} {arac.get('kaynak_satir', '')}"
    motor_kodu = motor_kodu_bul(arac_tam)
    kasa = arac.get("vin_kasa_kodu", "")
    eksik_parcalar = [
        p for p in arac.get("parcalar", []) if p.get("oem_kodu") == "Sorgulanacak"
    ]

    if not eksik_parcalar:
      continue

    print(
        f"-> Onarılıyor: {arac['marka']} {arac['model']} (Motor Kodu:"
        f" {motor_kodu or 'Genel'}) - {len(eksik_parcalar)} eksik parça"
    )
    arac_guncellendi = False

    for parca in eksik_parcalar:
      yeni_oem = gelismis_oem_ara(
          arac["marka"], arac["model"], kasa, motor_kodu, parca["kategori"]
      )
      if yeni_oem != "Sorgulanacak":
        parca["oem_kodu"] = yeni_oem
        parca["son_guncelleme"] = bugun
        arac_guncellendi = True
        toplam_kurtarilan += 1
        print(f"   [+] {parca['kategori']} -> {yeni_oem}")

    if arac_guncellendi:
      with open(CIKTI_DOSYA, "w", encoding="utf-8") as f:
        json.dump(veriler, f, ensure_ascii=False, indent=2)
      githuba_gonder(f"OEM Onarim ({motor_kodu}): {arac['marka']} {arac['model']}")

  print(f"İşlem tamamlandı! Toplam {toplam_kurtarilan} eksik OEM kodu daha bulundu.")

main()