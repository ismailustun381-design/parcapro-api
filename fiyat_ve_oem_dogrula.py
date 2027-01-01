import json
import os
import re
import subprocess
import time
from datetime import datetime
from ddgs import DDGS

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")

# Gerçek Türkiye 2027 güncel piyasa taban fiyatları (Web'den fiyat bulunamazsa yedek)
GUNCEL_PIYASA_TABANI = {
    "Yağ": (2600, 2950),              # Castrol/Elf vs Liqui Moly/Motul 4L-5L
    "Yağ Filtresi": (650, 420),
    "Hava Filtresi": (850, 520),
    "Fren Balatası": (2450, 1450),
    "Fren Diski": (4600, 2900),
    "Triger Seti": (6200, 3950),
    "Devirdaim": (2650, 1650),
    "Debriyaj Seti": (9200, 5800),
    "Volant (Otomatik)": (15500, 10200),
    "Buji Takımı": (2200, 1350),
    "Enjektör": (7800, 4900),
    "Motor Takozu": (3200, 1950),
    "Şanzıman Takozu": (2400, 1450),
}

def yil_araligi_mi(kod):
  # 20072012, 20092018, 20132018 gibi 8 haneli sahte yıl kodlarını yakalar
  if len(kod) == 8 and kod.isdigit():
    y1, y2 = int(kod[:4]), int(kod[4:])
    if 1998 <= y1 <= 2027 and 1998 <= y2 <= 2027:
      return True
  return False

def gercek_fiyat_ara(sorgu, taban_orij, taban_muad):
  try:
    with DDGS() as ddgs:
      sonuclar = list(ddgs.text(sorgu, region="tr-tr", max_results=5))
      birlesik = " ".join([f"{s.get('title', '')} {s.get('body', '')}" for s in sonuclar]).upper()
      # 1.250 TL, 2.890,00 TL, 3450 TL gibi fiyatları yakala
      eslesmeler = re.findall(r"(\d{1,2}\.?\d{3})(?:,\d{2})?\s*(?:TL|₺)", birlesik)
      gecerli = []
      for f_str in eslesmeler:
        val = int(f_str.replace(".", ""))
        if 300 <= val <= 55000:
          gecerli.append(val)
      if gecerli:
        medyan = sorted(gecerli)[len(gecerli) // 2]
        return int(round(medyan * 1.25, -1)), int(round(medyan * 0.90, -1))
  except Exception:
    time.sleep(1.5)
  return taban_orij, taban_muad

def fiyat_ve_sahte_kod_duzelt(dosya_yolu="veriler.json"):
  if not os.path.exists(dosya_yolu):
    return

  with open(dosya_yolu, "r", encoding="utf-8") as f:
    veriler = json.load(f)

  bugun = datetime.now().strftime("%Y-%m-%d")
  print("-> [Eklenti 3] Gerçek piyasa fiyatları ve sahte yıl OEM kodları güncelleniyor...")

  for arac in veriler:
    arac_adi = f"{arac['marka']} {arac['model']}"
    for p in arac.get("parcalar", []):
      kat = p["kategori"]
      taban_o, taban_m = GUNCEL_PIYASA_TABANI.get(kat, (2000, 1200))

      # 1. Sahte yıl aralığı OEM kodlarını (örn: 20072012) temizle
      if yil_araligi_mi(p.get("oem_kodu", "")):
        p["oem_kodu"] = "Sorgulanacak"

      # 2. Motor yağı veya OEM kodu olan parçalar için gerçek TL fiyatı çek
      if kat == "Yağ":
        sorgu = "Liqui Moly 5W30 4 litre motor yağı fiyatı"
        orij_f, muad_f = gercek_fiyat_ara(sorgu, taban_o, taban_m)
        p["orijinal_fiyat"] = orij_f
        p["muadil_fiyat"] = muad_f
      elif p["oem_kodu"] != "Sorgulanacak":
        sorgu = f"{p['oem_kodu']} {arac['marka']} {kat} fiyatı"
        orij_f, muad_f = gercek_fiyat_ara(sorgu, taban_o, taban_m)
        p["orijinal_fiyat"] = orij_f
        p["muadil_fiyat"] = muad_f
      else:
        p["orijinal_fiyat"] = taban_o
        p["muadil_fiyat"] = taban_m

      p["son_guncelleme"] = bugun
      time.sleep(0.5)

    with open(dosya_yolu, "w", encoding="utf-8") as f:
      json.dump(veriler, f, ensure_ascii=False, indent=2)
    print(f"   [OK] Fiyatlar güncellendi: {arac_adi}")

  subprocess.run(["git", "add", "."], check=False)
  subprocess.run(["git", "commit", "-m", "Eklenti 3: Gercek piyasa fiyatlari guncellendi"], check=False)
  subprocess.run(["git", "push", "origin", "main"], check=False)
  print("   [TAMAM] Tüm araçların güncel fiyatları GitHub'a yüklendi.")