import copy
import json
import os
import subprocess

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")

# Türkiye'deki araçların tüm alternatif kasa/gövde şasi (VDS) varyasyonları
TUM_SASI_VARYASYONLARI = {
    "renault clio 5": ("VF1", ["BJA", "RJA", "XJA"]),
    "renault clio v": ("VF1", ["BJA", "RJA", "XJA"]),
    "renault clio 4": ("VF1", ["BH", "KH", "5R", "X98"]),
    "renault clio iv": ("VF1", ["BH", "KH", "5R", "X98"]),
    "renault clio 3": ("VF1", ["BR0", "CR0", "KR0"]),
    "renault clio iii": ("VF1", ["BR0", "CR0", "KR0"]),
    "renault megane 4": ("VF1", ["B9A", "RFA", "K9A", "L9A"]),
    "renault megane iv": ("VF1", ["B9A", "RFA", "K9A", "L9A"]),
    "renault megane 3": ("VF1", ["BZ0", "KZ0", "DZ0", "EZ0"]),
    "renault megane iii": ("VF1", ["BZ0", "KZ0", "DZ0", "EZ0"]),
    "renault megane 2": ("VF1", ["BM0", "CM0", "LM0", "KM0", "EM0"]),
    "renault megane ii": ("VF1", ["BM0", "CM0", "LM0", "KM0", "EM0"]),
    "renault symbol": ("VF1", ["L8", "LU", "LB"]),
    "renault taliant": ("VF1", ["RJI", "LJI"]),
    "renault fluence": ("VF1", ["LZ", "L30"]),
    "renault kadjar": ("VF1", ["RFE", "HFE"]),
    "renault austral": ("VF1", ["RHN"]),
    "renault scenic": ("VF1", ["JM0", "JZ0"]),
    "renault kangoo": ("VF1", ["KW0", "FW0"]),
    "renault laguna": ("VF1", ["BG0", "BT0", "KT0"]),
    "dacia duster": ("UU1", ["HJD", "HSD", "DJF"]),
    "dacia sandero": ("UU1", ["B8", "5S", "DJF"]),
    "dacia lodgy": ("UU1", ["JS", "J92"]),
    "dacia logan": ("UU1", ["LS0", "L8"]),
    "dacia dokker": ("UU1", ["FE0", "KE0"]),
    "fiat egea": ("ZFA", ["356", "357"]),
    "fiat linea": ("ZFA", ["323", "110"]),
    "fiat fiorino": ("ZFA", ["225"]),
    "fiat doblo": ("ZFA", ["263", "152"]),
    "fiat punto": ("ZFA", ["199", "188"]),
    "fiat bravo": ("ZFA", ["198"]),
    "fiat palio": ("ZFA", ["178"]),
    "fiat albea": ("ZFA", ["178"]),
    "volkswagen passat": ("WVW", ["3G2", "3G5", "3C2", "3C5"]),
    "volkswagen golf": ("WVW", ["AU1", "5G1", "CD1", "1K1"]),
    "volkswagen polo": ("WVW", ["AW1", "6R1", "6C1"]),
    "volkswagen jetta": ("WVW", ["162", "1K2"]),
    "volkswagen tiguan": ("WVG", ["AD1", "5N"]),
    "volkswagen caddy": ("WV1", ["2KN", "SAA", "2KA"]),
    "volkswagen transporter": ("WV1", ["7E0", "SGH", "7H0"]),
    "skoda octavia": ("TMB", ["5E3", "5E5", "NX3"]),
    "skoda superb": ("TMB", ["3V3", "3V5"]),
    "seat leon": ("VSS", ["5F1", "5F5", "KL1"]),
    "audi a3": ("WAU", ["8V1", "8VA", "8Y"]),
    "audi a4": ("WAU", ["B8", "B9", "8K", "8W"]),
    "ford focus": ("WF0", ["WXX", "AXX", "BXX", "C519"]),
    "ford fiesta": ("WF0", ["JXX", "DXX", "CE1"]),
    "ford courier": ("WF0", ["B460", "XXG"]),
    "ford mondeo": ("WF0", ["BA7", "B4Y"]),
    "toyota corolla": ("NMT", ["E210", "BE3", "EA1", "ZRE", "ZWE"]),
    "toyota c-hr": ("NMT", ["KY1", "ZYX"]),
    "honda civic": ("NLA", ["FC", "FE", "FK", "FB"]),
    "honda city": ("NLA", ["GN2", "GM"]),
    "honda jazz": ("JHM", ["GR", "GK"]),
    "honda cr-v": ("JHM", ["RW", "RT"]),
    "hyundai i20": ("NLH", ["GB", "BC3", "PB"]),
    "hyundai accent": ("NLH", ["RB", "MC"]),
    "hyundai tucson": ("TMA", ["J3", "TL", "NX4"]),
    "kia sportage": ("U5Y", ["QLE", "QL"]),
    "opel astra": ("W0L", ["B16", "P10", "J", "K"]),
    "opel insignia": ("W0L", ["G09", "Z18"]),
    "opel mokka": ("W0L", ["J13"]),
    "opel corsa": ("W0V", ["X15", "F", "E", "D"]),
    "peugeot 208": ("VF3", ["UB", "UP", "CA"]),
    "peugeot 308": ("VF3", ["LC", "LR", "FP"]),
    "peugeot 301": ("VF3", ["DD"]),
    "peugeot 3008": ("VF3", ["M4", "MC", "MR"]),
    "peugeot 2008": ("VF3", ["U", "CU"]),
    "peugeot partner": ("VF3", ["B9"]),
    "citroen c-elysee": ("VF7", ["DD"]),
    "citroen berlingo": ("VF7", ["B9"]),
    "citroen c4": ("VF7", ["NC", "LC"]),
}

def tum_sasi_varyasyonlarini_yukle(dosya_yolu="veriler.json"):
  if not os.path.exists(dosya_yolu):
    return

  with open(dosya_yolu, "r", encoding="utf-8") as f:
    veriler = json.load(f)

  # Zaten varyasyon olarak eklenmiş kayıtları temizleyip güncel listeyi oluştur
  ana_araclar = [v for v in veriler if not v.get("sasi_varyasyon_kopyasi")]
  yeni_liste = []
  eklenen_sayisi = 0

  print("-> [Eklenti 5] Tüm modeller için alternatif şasi (VIN) kodları üretiliyor...")

  for arac in ana_araclar:
    yeni_liste.append(arac)
    tam_ad = f"{arac.get('marka', '')} {arac.get('model', '')}".lower()
    mevcut_kasa = arac.get("vin_kasa_kodu", "").upper()

    for anahtar, (wmi, kodlar) in TUM_SASI_VARYASYONLARI.items():
      if anahtar in tam_ad:
        arac["vin_wmi"] = wmi
        arac["vin_vds_listesi"] = kodlar
        for kasa_kodu in kodlar:
          if kasa_kodu.upper() == mevcut_kasa:
            continue
          kopya = copy.deepcopy(arac)
          kopya["id"] = f"{arac['id']}-{kasa_kodu.lower()}"
          kopya["vin_wmi"] = wmi
          kopya["vin_kasa_kodu"] = kasa_kodu
          kopya["sasi_varyasyon_kopyasi"] = True
          yeni_liste.append(kopya)
          eklenen_sayisi += 1
        break

  with open(dosya_yolu, "w", encoding="utf-8") as f:
    json.dump(yeni_liste, f, ensure_ascii=False, indent=2)

  subprocess.run(["git", "add", "."], check=False)
  subprocess.run(["git", "commit", "-m", f"Eklenti 5: +{eklenen_sayisi} alternatif sasi (VIN) varyasyonu"], check=False)
  subprocess.run(["git", "push", "origin", "main"], check=False)
  print(f"   [TAMAM] 90 ana araç + {eklenen_sayisi} alternatif şasi kodu (Toplam {len(yeni_liste)} eşleşme) GitHub'a yüklendi!")