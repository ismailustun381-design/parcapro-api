import json
import os
import re
import subprocess
import time
from datetime import datetime
from ddgs import DDGS
import requests

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"
HEDEF_DOSYA = "hedef_araclar.txt"
CIKTI_DOSYA = "veriler.json"


def hedef_araclari_oku():
  with open(HEDEF_DOSYA, "r", encoding="utf-8") as f:
    return [satir.strip() for satir in f if satir.strip()]


def arac_bilgisi_ayikla(satir):
  marka = satir.split()[0]
  model = satir.split("(")[0].replace(marka, "", 1).strip()
  yillar = re.search(r"\((\d{4})-(\d{4})\)", satir)
  yil_bas = int(yillar.group(1)) if yillar else 2015
  yil_bit = int(yillar.group(2)) if yillar else 2025
  wmi = re.search(r"WMI:\s*([A-Z0-9]+)", satir)
  kasa = re.search(r"Kasa:\s*([A-Z0-9]+)", satir)
  arac_id = re.sub(r"[^a-z0-9]+", "-", f"{marka}-{model}".lower()).strip("-")

  dizel_mi = any(
      k in satir.lower()
      for k in ["dci", "tdi", "tdci", "multijet", "cdti", "crdi", "hdi", "bluehdi", "ecoblue"]
  )
  return {
      "id": arac_id,
      "marka": marka,
      "model": model,
      "yil_baslangic": yil_bas,
      "yil_bitis": yil_bit,
      "vin_wmi": wmi.group(1) if wmi else "VF1",
      "vin_kasa_kodu": kasa.group(1) if kasa else "GEN",
      "dizel_mi": dizel_mi,
  }


def webde_ara_ve_oem_bul(sorgu):
  try:
    with DDGS() as ddgs:
      sonuclar = list(ddgs.text(sorgu, region="tr-tr", max_results=4))
      metin = "\n".join(
          [f"- {s.get('title', '')}: {s.get('body', '')}" for s in sonuclar]
      )
      # Otomotiv OEM kodlarını (en az 1 rakam içeren 8-13 haneli alfanümerik kodlar) yakala
      aday_kodlar = re.findall(r"\b(?=[A-Z0-9\-]*\d)[A-Z0-9\-]{8,13}\b", metin.upper())
      temiz_kodlar = [k for k in aday_kodlar if not k.isdigit() or len(k) in (8, 9, 10)]
      benzersiz_kodlar = list(dict.fromkeys(temiz_kodlar))[:4]
      kod_ipucu = f" [Bulunan Olası OEM Kodları: {', '.join(benzersiz_kodlar)}]" if benzersiz_kodlar else ""
      return metin[:450] + kod_ipucu
  except Exception:
    return ""


def ai_ile_gercek_veri_uret(arac_tanimi, bugun):
  temel = arac_bilgisi_ayikla(arac_tanimi)
  arac_adi = (
      f"{temel['marka']} {temel['model']}"
      f" ({temel['yil_baslangic']}-{temel['yil_bitis']})"
  )
  yakit_parcasi = "Enjektör" if temel["dizel_mi"] else "Buji Takımı"

  # 3b modelinin boğulmaması için parça gruplarına özel odaklanmış aramalar
  arama_bakim = webde_ara_ve_oem_bul(f"{arac_adi} yağ filtresi hava filtresi OEM kodu")
  time.sleep(0.5)
  arama_fren = webde_ara_ve_oem_bul(f"{arac_adi} ön fren balatası ön fren diski OEM kodu")
  time.sleep(0.5)
  arama_motor = webde_ara_ve_oem_bul(f"{arac_adi} triger seti devirdaim {yakit_parcasi} OEM kodu")
  time.sleep(0.5)
  arama_aktarma = webde_ara_ve_oem_bul(f"{arac_adi} debriyaj seti motor takozu şanzıman takozu OEM kodu")
  time.sleep(0.5)

  prompt = f"""Sen Türkiye otomotiv yedek parça kataloğu uzmanısın. Tablo başlığı veya --- çizgisi YAZMA.
Araç: {arac_adi} (Yakıt: {"Dizel" if temel["dizel_mi"] else "Benzin/Hibrit"})

Web Arama Sonuçları ve Bulunan OEM İpuçları:
[Bakım]: {arama_bakim}
[Fren]: {arama_fren}
[Motor]: {arama_motor}
[Aktarma]: {arama_aktarma}

Kurallar:
1. "Gerçek OEM Kodu" sütununa yukarıdaki arama sonuçlarında geçen gerçek OEM kodunu yaz (Örn: 152085758R, 7701071133, 410608481R). Asla "OEM-8841" veya "..." yazma. Bulamazsan "Sorgulanacak" yaz.
2. SADECE aşağıdaki 12 satırı aralarına | koyarak yaz:
SatırNo | Parça Açıklaması | Gerçek OEM Kodu | Orijinal Üretici | Orijinal Fiyat | Muadil Marka | Muadil Fiyat | Şanzıman Uyumu

1 | Motor Yağı (araca uygun viskozite 5W-30 / 0W-20 / 5W-40 belirterek) | ... | ... | ... | ... | ... | Tümü
2 | Yağ Filtresi | ... | ... | ... | ... | ... | Tümü
3 | Hava Filtresi | ... | ... | ... | ... | ... | Tümü
4 | Ön Fren Balata Takımı | ... | ... | ... | ... | ... | Tümü
5 | Ön Fren Diski Takımı | ... | ... | ... | ... | ... | Tümü
6 | Triger Seti | ... | ... | ... | ... | ... | Tümü
7 | Devirdaim (Su Pompası) | ... | ... | ... | ... | ... | Tümü
8 | Debriyaj Baskı Balata Seti | ... | ... | ... | ... | ... | Manuel
9 | Otomatik Şanzıman Volantı | ... | ... | ... | ... | ... | Otomatik
10 | {yakit_parcasi} | ... | ... | ... | ... | ... | Tümü
11 | Motor Takozu | ... | ... | ... | ... | ... | Tümü
12 | Şanzıman Takozu | ... | ... | ... | ... | ... | Tümü"""

  sabit_kategoriler = {
      "1": ("Yağ", "Tümü"),
      "2": ("Yağ Filtresi", "Tümü"),
      "3": ("Hava Filtresi", "Tümü"),
      "4": ("Fren Balatası", "Tümü"),
      "5": ("Fren Diski", "Tümü"),
      "6": ("Triger Seti", "Tümü"),
      "7": ("Devirdaim", "Tümü"),
      "8": ("Debriyaj Seti", "Manuel"),
      "9": ("Volant (Otomatik)", "Otomatik"),
      "10": (yakit_parcasi, "Tümü"),
      "11": ("Motor Takozu", "Tümü"),
      "12": ("Şanzıman Takozu", "Tümü"),
  }

  yanit = requests.post(
      OLLAMA_URL,
      json={
          "model": MODEL_NAME,
          "prompt": prompt,
          "stream": False,
          "options": {"num_predict": 2200, "temperature": 0.1},
      },
      timeout=900,
  )
  metin = yanit.json().get("response", "")
  parcalar = []
  for satir in metin.splitlines():
    if "|" not in satir or "---" in satir:
      continue
    sutunlar = [s.strip() for s in satir.split("|")]
    satir_no = re.sub(r"[^\d]", "", sutunlar[0])
    if satir_no in sabit_kategoriler and len(sutunlar) >= 7:
      kategori_adi, varsayilan_sanziman = sabit_kategoriler[satir_no]
      try:
        orij_f = int(re.sub(r"[^\d]", "", sutunlar[4]) or 1500)
        muad_f = int(re.sub(r"[^\d]", "", sutunlar[6]) or 950)
      except Exception:
        orij_f, muad_f = 1500, 950

      ham_oem = re.sub(r"[^A-Za-z0-9\-]", "", sutunlar[2]).upper()
      if len(ham_oem) < 5 or ham_oem in ["OEM8841", "OEM-8841", "YOK", "BILINMIYOR", "SORGULANACAK"]:
        oem = "Sorgulanacak"
      else:
        oem = ham_oem

      orij_marka = sutunlar[3] if sutunlar[3] else f"{temel['marka']} Orijinal"
      muad_marka = sutunlar[5] if sutunlar[5] else "Bosch"
      sanziman = (
          sutunlar[7]
          if (len(sutunlar) > 7 and sutunlar[7] in ["Tümü", "Manuel", "Otomatik"])
          else varsayilan_sanziman
      )

      parcalar.append({
          "kategori": kategori_adi,
          "parca_adi": sutunlar[1],
          "oem_kodu": oem,
          "orijinal_marka": orij_marka,
          "orijinal_fiyat": orij_f,
          "muadil_marka": muad_marka,
          "muadil_fiyat": muad_f,
          "kasa_uyumu": "Tümü",
          "sanziman_uyumu": sanziman,
          "son_guncelleme": bugun,
      })

  if len(parcalar) < 5:
    raise ValueError("Eksik satır üretildi")

  del temel["dizel_mi"]
  temel["parcalar"] = parcalar
  return temel


def githuba_gonder(mesaj):
  subprocess.run(["git", "add", "."], check=False)
  subprocess.run(["git", "commit", "-m", mesaj], check=False)
  subprocess.run(["git", "push", "origin", "main"], check=False)


def main():
  bugun = datetime.now().strftime("%Y-%m-%d")
  araclar = hedef_araclari_oku()

  tum_veriler = []
  if os.path.exists(CIKTI_DOSYA):
    try:
      with open(CIKTI_DOSYA, "r", encoding="utf-8") as f:
        mevcut = json.load(f)
        tum_veriler = [v for v in mevcut if v.get("v3_oem_guclu") is True]
    except Exception:
      tum_veriler = []

  islenen_etiketler = {v.get("kaynak_satir") for v in tum_veriler}

  print(
      f"[{bugun}] Güçlü OEM Aramalı AI Ajanı (v3) başladı... Toplam"
      f" {len(araclar)} araç."
  )
  for arac in araclar:
    if arac in islenen_etiketler:
      continue
    print(f"-> Parça grupları webde taranıyor: {arac}")
    try:
      arac_verisi = ai_ile_gercek_veri_uret(arac, bugun)
      arac_verisi["kaynak_satir"] = arac
      arac_verisi["v3_oem_guclu"] = True
      tum_veriler.append(arac_verisi)
      with open(CIKTI_DOSYA, "w", encoding="utf-8") as f:
        json.dump(tum_veriler, f, ensure_ascii=False, indent=2)
      githuba_gonder(f"v3 Gercek OEM & Marka: {arac[:25]}")
      print(
          f"   [OK] ({len(arac_verisi['parcalar'])} parça) Yüklendi: {arac}"
      )
    except Exception as e:
      print(f"   [ATLANDI] ({arac}): {e}")

  print("Tüm araçlar güçlü OEM verileriyle güncellendi!")


main()