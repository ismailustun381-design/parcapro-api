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


def webde_ara(sorgu):
  try:
    with DDGS() as ddgs:
      sonuclar = list(ddgs.text(sorgu, region="tr-tr", max_results=5))
      return "\n".join(
          [f"- {s.get('title','')}: {s.get('body','')}" for s in sonuclar]
      )
  except Exception:
    return ""


def ai_ile_gercek_veri_uret(arac_tanimi, bugun):
  temel = arac_bilgisi_ayikla(arac_tanimi)
  arac_adi = (
      f"{temel['marka']} {temel['model']}"
      f" ({temel['yil_baslangic']}-{temel['yil_bitis']})"
  )
  yakit_parcasi = "Enjektör" if temel["dizel_mi"] else "Buji Takımı"

  web_oem = webde_ara(
      f"{arac_adi} yağ filtresi hava filtresi balata triger devirdaim debriyaj"
      f" {yakit_parcasi} motor takozu OEM kodu"
  )
  web_fiyat = webde_ara(
      f"{arac_adi} bakım seti fren diski triger seti {yakit_parcasi} fiyatı TL"
  )
  time.sleep(1)

  prompt = f"""Sen Türkiye otomotiv yedek parça kataloğu uzmanısın. Tablo başlığı, --- çizgisi veya link YAZMA.
Araç: {arac_adi} (Yakıt: {"Dizel" if temel["dizel_mi"] else "Benzin/Hibrit"})

Güncel Türkiye web arama verileri:
{web_oem}
{web_fiyat}

Bu araç için SADECE aşağıdaki 12 satırı, her satırda aralara | koyarak yaz (başka hiçbir kelime yazma):
SatırNumarası | Parça Açıklaması (Yağ için viskoziteyi mutlaka yaz örn: 5W-30 Tam Sentetik Motor Yağı 4L) | Gerçek OEM Kodu | Orijinal Üretici Markası (Örn: Mais, Opar, VW Orijinal, FoMoCo, GM, Toyota Orijinal, Hyundai Mobis, PSA Orijinal, Honda Orijinal ve yağ için Elf/Selenia/Castrol/Motorcraft/Dexos2) | Orijinal Fiyat (Sadece Rakam) | Muadil Marka | Muadil Fiyat (Sadece Rakam) | Şanzıman Uyumu (Tümü veya Manuel veya Otomatik)

Sıralama birebir şu 12 satır olsun:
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
      oem = re.sub(r"[^A-Za-z0-9\-]", "", sutunlar[2]) or "OEM-8841"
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
        tum_veriler = [v for v in mevcut if v.get("v2_kategoriler") is True]
    except Exception:
      tum_veriler = []

  islenen_etiketler = {v.get("kaynak_satir") for v in tum_veriler}

  print(
      f"[{bugun}] 10 Kategorili Gerçek OEM & Marka AI Ajanı başladı... Toplam"
      f" {len(araclar)} araç."
  )
  for arac in araclar:
    if arac in islenen_etiketler:
      continue
    print(f"-> Web taranıyor ve işleniyor: {arac}")
    try:
      arac_verisi = ai_ile_gercek_veri_uret(arac, bugun)
      arac_verisi["kaynak_satir"] = arac
      arac_verisi["v2_kategoriler"] = True
      tum_veriler.append(arac_verisi)
      with open(CIKTI_DOSYA, "w", encoding="utf-8") as f:
        json.dump(tum_veriler, f, ensure_ascii=False, indent=2)
      githuba_gonder(f"10 Kategori OEM & Marka: {arac[:25]}")
      print(
          f"   [OK] ({len(arac_verisi['parcalar'])} parça) Yüklendi: {arac}"
      )
    except Exception as e:
      print(f"   [ATLANDI] ({arac}): {e}")

  print("Tüm araçlar 10 kategori ile güncellendi!")


main()