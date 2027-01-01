import json
import os
import subprocess

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")

GERCEK_VIN_HARITASI = {
    "renault megane 2": ("VF1", ["BM0", "CM0", "LM0", "KM0", "EM0"]),
    "renault megane ii": ("VF1", ["BM0", "CM0", "LM0", "KM0", "EM0"]),
    "renault megane 3": ("VF1", ["BZ0", "KZ0", "DZ0", "EZ0"]),
    "renault megane iii": ("VF1", ["BZ0", "KZ0", "DZ0", "EZ0"]),
    "renault megane 4": ("VF1", ["RFA", "B9A", "K9A", "L9A"]),
    "renault megane iv": ("VF1", ["RFA", "B9A", "K9A", "L9A"]),
    "renault clio 4": ("VF1", ["BH", "KH", "5R", "X98"]),
    "renault clio iv": ("VF1", ["BH", "KH", "5R", "X98"]),
    "renault clio 5": ("VF1", ["RJA", "BJA", "XJA"]),
    "renault clio v": ("VF1", ["RJA", "BJA", "XJA"]),
    "renault symbol": ("VF1", ["L8", "LU", "LB"]),
    "renault taliant": ("VF1", ["RJI", "LJI"]),
    "renault fluence": ("VF1", ["LZ", "L30"]),
    "renault kadjar": ("VF1", ["RFE", "HFE"]),
    "renault austral": ("VF1", ["RHN"]),
    "dacia duster": ("UU1", ["HJD", "HSD", "DJF"]),
    "dacia lodgy": ("UU1", ["JS", "J92"]),
    "dacia sandero": ("UU1", ["B8", "5S", "DJF"]),
    "fiat egea": ("ZFA", ["356"]),
    "fiat linea": ("ZFA", ["323", "110"]),
    "fiat fiorino": ("ZFA", ["225"]),
    "fiat doblo": ("ZFA", ["263", "152"]),
    "volkswagen passat": ("WVW", ["3G2", "3G5", "3C2", "3C5"]),
    "volkswagen golf": ("WVW", ["AU1", "5G1", "CD1", "1K1"]),
    "volkswagen polo": ("WVW", ["AW1", "6R1", "6C1"]),
    "volkswagen tiguan": ("WVG", ["AD1", "5N"]),
    "ford focus": ("WF0", ["WXX", "AXX", "BXX", "C519"]),
    "ford fiesta": ("WF0", ["JXX", "DXX", "CE1"]),
    "ford courier": ("WF0", ["B460", "XXG"]),
    "toyota corolla": ("NMT", ["EA1", "BE3", "ZRE", "ZWE", "E210"]),
    "toyota c-hr": ("NMT", ["KY1", "ZYX"]),
    "honda civic": ("NLA", ["FC", "FE", "FK", "FB"]),
    "honda city": ("NLA", ["GN2", "GM"]),
    "honda jazz": ("JHM", ["GR", "GK"]),
    "honda cr-v": ("JHM", ["RW", "RT"]),
    "hyundai i20": ("NLH", ["GB", "BC3", "PB"]),
    "hyundai tucson": ("TMA", ["J3", "TL", "NX4"]),
    "opel astra": ("W0L", ["B16", "P10", "J", "K"]),
    "opel corsa": ("W0V", ["X15", "F", "E", "D"]),
    "peugeot 208": ("VF3", ["UB", "UP", "CA"]),
    "peugeot 308": ("VF3", ["LC", "LR", "FP"]),
    "peugeot 3008": ("VF3", ["M4", "MC", "MR"]),
    "peugeot 2008": ("VF3", ["U", "CU"]),
    "citroen c-elysee": ("VF7", ["DD"]),
}
"renault clio 3": ("VF1", ["BR0", "CR0", "KR0"]),
    "renault clio iii": ("VF1", ["BR0", "CR0", "KR0"]),
    "renault scenic": ("VF1", ["JM0", "JZ0"]),
    "renault kangoo": ("VF1", ["KW0", "FW0"]),
    "volkswagen jetta": ("WVW", ["162", "1K2"]),
    "volkswagen caddy": ("WV1", ["2KN", "SAA", "2KA"]),
    "volkswagen transporter": ("WV1", ["7E0", "SGH", "7H0"]),
    "skoda octavia": ("TMB", ["5E3", "5E5", "NX3"]),
    "skoda superb": ("TMB", ["3V3", "3V5"]),
    "seat leon": ("VSS", ["5F1", "5F5", "KL1"]),
    "audi a3": ("WAU", ["8V1", "8VA", "8Y"]),
    "audi a4": ("WAU", ["B8", "B9", "8K", "8W"]),
    "peugeot 301": ("VF3", ["DD"]),
    "peugeot partner": ("VF3", ["B9"]),
    "citroen berlingo": ("VF7", ["B9"]),
    "hyundai accent": ("NLH", ["RB", "MC"]),
    "kia sportage": ("U5Y", ["QLE", "QL"]),
}


VIN_YIL_KODLARI = {
    "A": 2010, "B": 2011, "C": 2012, "D": 2013, "E": 2014,
    "F": 2015, "G": 2016, "H": 2017, "J": 2018, "K": 2019,
    "L": 2020, "M": 2021, "N": 2022, "P": 2023, "R": 2024, "S": 2025
}

def verileri_vin_ile_zenginlestir(dosya_yolu="veriler.json"):
  if not os.path.exists(dosya_yolu):
    return

  with open(dosya_yolu, "r", encoding="utf-8") as f:
    veriler = json.load(f)

  guncellenen = 0
  for arac in veriler:
    tam_ad = f"{arac.get('marka', '')} {arac.get('model', '')}".lower()
    mevcut_wmi = arac.get("vin_wmi", "VF1")
    mevcut_kasa = arac.get("vin_kasa_kodu", "GEN")

    bulunan_wmi = mevcut_wmi
    vds_listesi = [mevcut_kasa] if mevcut_kasa and mevcut_kasa != "GEN" else []

    for anahtar, (wmi, kodlar) in GERCEK_VIN_HARITASI.items():
      if anahtar in tam_ad:
        bulunan_wmi = wmi
        for k in kodlar:
          if k not in vds_listesi:
            vds_listesi.append(k)
        break

    arac["vin_wmi"] = bulunan_wmi
    arac["vin_vds_listesi"] = vds_listesi
    arac["vin_yil_haritasi"] = VIN_YIL_KODLARI
    guncellenen += 1

  with open(dosya_yolu, "w", encoding="utf-8") as f:
    json.dump(veriler, f, ensure_ascii=False, indent=2)

  subprocess.run(["git", "add", "."], check=False)
  subprocess.run(["git", "commit", "-m", "Eklenti 2: VIN sasi kodlari eklendi"], check=False)
  subprocess.run(["git", "push", "origin", "main"], check=False)
  print(f"   [OK] [Eklenti 2] {guncellenen} aracın şasi (WMI + VDS kasa) verisi güncellendi ve GitHub'a yüklendi.")