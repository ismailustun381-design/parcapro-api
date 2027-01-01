from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import os
import re
import subprocess
from ddgs import DDGS

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")


def siteden_en_ucuz_cek(sorgu, taban_referans):
  alt_sinir = max(200, int(taban_referans * 0.40))
  ust_sinir = int(taban_referans * 2.8)
  try:
    with DDGS(timeout=6) as ddgs:
      sonuclar = list(ddgs.text(sorgu, region="tr-tr", max_results=4))
      birlesik = " ".join(
          [f"{s.get('title', '')} {s.get('body', '')}" for s in sonuclar]
      ).upper()
      eslesmeler = re.findall(
          r"(\d{1,2}\.?\d{3})(?:,\d{2})?\s*(?:TL|₺)", birlesik
      )
      gecerli = [
          int(f.replace(".", ""))
          for f in eslesmeler
          if alt_sinir <= int(f.replace(".", "")) <= ust_sinir
      ]
      if gecerli:
        return min(gecerli)
  except Exception:
    pass
  return None


def tek_parca_fiyat_guncelle(args):
  p, arac_marka, arac_adi, bugun = args
  kat = p["kategori"]
  oem = p.get("oem_kodu", "")

  orij_ham = p.get("orijinal_marka", arac_marka).split("/")[0].strip()
  orij_marka_temiz = orij_ham.replace("Orijinal", "").strip() or arac_marka
  muad_marka_temiz = p.get("muadil_marka", "").split("/")[0].strip()

  if kat == "Yağ":
    orij_sorgu = f'"{orij_marka_temiz}" 5W-30 4 litre motor yağı'
    muad_sorgu = f'"{muad_marka_temiz}" 5W-30 4 litre motor yağı'
  elif oem and oem != "Sorgulanacak":
    orij_sorgu = f'{oem} "{orij_marka_temiz}"'
    muad_sorgu = f'{oem} "{muad_marka_temiz}"'
  else:
    orij_sorgu = f'{arac_adi} {kat} "{orij_marka_temiz}"'
    muad_sorgu = f'{arac_adi} {kat} "{muad_marka_temiz}"'

  # Akakçe ve Cimri'den en ucuz gerçek marka fiyatını çek
  orij_adaylar = [
      siteden_en_ucuz_cek(f"site:akakce.com {orij_sorgu}", p["orijinal_fiyat"]),
      siteden_en_ucuz_cek(f"site:cimri.com {orij_sorgu}", p["orijinal_fiyat"]),
  ]
  orij_gecerli = [f for f in orij_adaylar if f is not None]
  if orij_gecerli:
    p["orijinal_fiyat"] = min(orij_gecerli)

  muad_adaylar = [
      siteden_en_ucuz_cek(f"site:akakce.com {muad_sorgu}", p["muadil_fiyat"]),
      siteden_en_ucuz_cek(f"site:cimri.com {muad_sorgu}", p["muadil_fiyat"]),
  ]
  muad_gecerli = [f for f in muad_adaylar if f is not None]
  if muad_gecerli:
    p["muadil_fiyat"] = min(muad_gecerli)

  p["son_guncelleme"] = bugun
  return p


def akakce_cimri_guncelle(dosya_yolu="veriler.json"):
  if not os.path.exists(dosya_yolu):
    return

  with open(dosya_yolu, "r", encoding="utf-8") as f:
    veriler = json.load(f)

  bugun = datetime.now().strftime("%Y-%m-%d")
  print(
      "-> [Eklenti 4 - Turbo] Paralel Akakçe vs Cimri fiyat taraması"
      " başladı..."
  )

  for idx, arac in enumerate(veriler, 1):
    if (
        arac.get("marka_bazli_piyasa_fiyat") is True
        or arac.get("sasi_varyasyon_kopyasi") is True
    ):
      continue 

    arac_adi = f"{arac['marka']} {arac['model']}"
    gorevler = [
        (p, arac["marka"], arac_adi, bugun) for p in arac.get("parcalar", [])
    ]

    # 12 parçayı aynı anda paralel olarak tarar
    with ThreadPoolExecutor(max_workers=2) as havuz:
      arac["parcalar"] = list(havuz.map(tek_parca_fiyat_guncelle, gorevler))

    arac["marka_bazli_piyasa_fiyat"] = True
    with open(dosya_yolu, "w", encoding="utf-8") as f:
      json.dump(veriler, f, ensure_ascii=False, indent=2)

    print(f"   [OK] ({idx}/{len(veriler)}) Fiyatlar güncellendi: {arac_adi}")

    # Git push işlemini her araçta değil, her 10 araçta bir yaparak ekstra hız kazandır
    if idx % 10 == 0 or idx == len(veriler):
      subprocess.run(["git", "add", "."], check=False)
      subprocess.run(
          ["git", "commit", "-m", f"Turbo Akakce/Cimri Fiyat ({idx}/90)"],
          check=False,
      )
      subprocess.run(["git", "push", "origin", "main"], check=False)
      print(f"   [GITHUB] {idx}. araca kadar olan tüm veriler GitHub'a yüklendi!")

  print("   [TAMAM] Tüm araçlar için Akakçe ve Cimri fiyatları güncellendi!")