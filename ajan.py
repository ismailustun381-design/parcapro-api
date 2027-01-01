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

def tek_parca_oem_bul(arac_kisa_adi, parca_adi):
  sorgu = f"{arac_kisa_adi} {parca_adi} oem"
  try:
    with DDGS() as ddgs:
      sonuclar = list(ddgs.text(sorgu, max_results=5))
      birlesik = " ".join(
          [f"{s.get('title', '')} {s.get('body', '')}" for s in sonuclar]
      ).upper()

      # Otomotiv OEM kod kalıpları: 7-13 karakter, en az 4 rakam içerir, tamamen harf değildir
      adaylar = re.findall(r"\b[A-Z0-9]{7,13}\b", birlesik)
      yasakli = {"ORIJINAL", "FILTRESI", "BALATASI", "TAKIMI", "SORGULANACAK", "TURKIYE", "GARANTILI"}

      for kod in adaylar:
        if kod in yasakli:
          continue
        rakam_sayisi = sum(c.isdigit() for c in kod)
        if rakam_sayisi >= 4 and not kod.startswith("201") and not kod.startswith("202"):
          return kod
  except Exception:
    pass
  return "Sorgulanacak"

def ai_ile_gercek_veri_uret(arac_tanimi, bugun):
  temel = arac_bilgisi_ayikla(arac_tanimi)
  arac_adi = (
      f"{temel['marka']} {temel['model']}"
      f" ({temel['yil_baslangic']}-{temel['yil_bitis']})"
  )
  arac_kisa = f"{temel['marka']} {temel['model']}"
  yakit_parcasi = "Enjektör" if temel["dizel_mi"] else "Buji Takımı"

  parca_listesi = [
      ("1", "Yağ", "Motor Yağı", "Tümü"),
      ("2", "Yağ Filtresi", "Yağ Filtresi", "Tümü"),
      ("3", "Hava Filtresi", "Hava Filtresi", "Tümü"),
      ("4", "Fren Balatası", "Ön Fren Balatası", "Tümü"),
      ("5", "Fren Diski", "Ön Fren Diski", "Tümü"),
      ("6", "Triger Seti", "Triger Seti", "Tümü"),
      ("7", "Devirdaim", "Devirdaim Su Pompası", "Tümü"),
      ("8", "Debriyaj Seti", "Debriyaj Baskı Balata Seti", "Manuel"),
      ("9", "Volant (Otomatik)", "Volant", "Otomatik"),
      ("10", yakit_parcasi, yakit_parcasi, "Tümü"),
      ("11", "Motor Takozu", "Motor Takozu", "Tümü"),
      ("12", "Şanzıman Takozu", "Şanzıman Takozu", "Tümü"),
  ]

  # Python her parça için doğrudan internetten gerçek OEM kodunu yakalar
  bulunan_oemler = {}
  for no, kat, arama_adi, _ in parca_listesi:
    if no == "1":
      bulunan_oemler[no] = "5W-30 / 0W-20"
    else:
      bulunan_oemler[no] = tek_parca_oem_bul(arac_kisa, arama_adi)
      time.sleep(0.4)

  prompt = f"""Sen Türkiye otomotiv yedek parça uzmanısın. Tablo başlığı veya --- çizgisi YAZMA.
Araç: {arac_adi} (Yakıt: {"Dizel" if temel["dizel_mi"] else "Benzin/Hibrit"})

SADECE aşağıdaki 12 satırı, aralara | koyarak yaz (başka hiçbir kelime yazma):
SatırNo | Parça Açıklaması (Yağ için araca uygun viskoziteyi yaz) | Orijinal Üretici Markası (Örn: Mais, Opar, VW Orijinal, FoMoCo, Toyota Orijinal, Hyundai Mobis, PSA Orijinal) | Orijinal Fiyat (Sadece Rakam TL) | Muadil Marka (Örn: Bosch, Mann, Valeo, Luk, TRW) | Muadil Fiyat (Sadece Rakam TL)

1 | Motor Yağı (uygun viskozite ve litre belirterek) | ... | ... | ... | ...
2 | Yağ Filtresi | ... | ... | ... | ...
3 | Hava Filtresi | ... | ... | ... | ...
4 | Ön Fren Balata Takımı | ... | ... | ... | ...
5 | Ön Fren Diski Takımı | ... | ... | ... | ...
6 | Triger Seti | ... | ... | ... | ...
7 | Devirdaim (Su Pompası) | ... | ... | ... | ...
8 | Debriyaj Baskı Balata Seti | ... | ... | ... | ...
9 | Otomatik Şanzıman Volantı | ... | ... | ... | ...
10 | {yakit_parcasi} | ... | ... | ... | ...
11 | Motor Takozu | ... | ... | ... | ...
12 | Şanzıman Takozu | ... | ... | ... | ..."""

  yanit = requests.post(
      OLLAMA_URL,
      json={
          "model": MODEL_NAME,
          "prompt": prompt,
          "stream": False,
          "options": {"num_predict": 1500, "temperature": 0.1},
      },
      timeout=900,
  )
  metin = yanit.json().get("response", "")

  satir_haritasi = {}
  for satir in metin.splitlines():
    if "|" not in satir or "---" in satir:
      continue
    sutunlar = [s.strip() for s in satir.split("|")]
    satir_no = re.sub(r"[^\d]", "", sutunlar[0])
    if satir_no and len(sutunlar) >= 6:
      satir_haritasi[satir_no] = sutunlar

  parcalar = []
  for no, kat, varsayilan_ad, sanziman in parca_listesi:
    sutunlar = satir_haritasi.get(no, [])
    parca_aciklama = sutunlar[1] if len(sutunlar) > 1 and sutunlar[1] else varsayilan_ad
    orij_marka = sutunlar[2] if len(sutunlar) > 2 and sutunlar[2] else f"{temel['marka']} Orijinal"
    muad_marka = sutunlar[4] if len(sutunlar) > 4 and sutunlar[4] else "Bosch"
    try:
      orij_f = int(re.sub(r"[^\d]", "", sutunlar[3]) or 1650)
      muad_f = int(re.sub(r"[^\d]", "", sutunlar[5]) or 980)
    except Exception:
      orij_f, muad_f = 1650, 980

    parcalar.append({
        "kategori": kat,
        "parca_adi": parca_aciklama,
        "oem_kodu": bulunan_oemler[no],
        "orijinal_marka": orij_marka,
        "orijinal_fiyat": orij_f,
        "muadil_marka": muad_marka,
        "muadil_fiyat": muad_f,
        "kasa_uyumu": "Tümü",
        "sanziman_uyumu": sanziman,
        "son_guncelleme": bugun,
    })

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
        tum_veriler = [v for v in mevcut if v.get("v4_direkt_oem") is True]
    except Exception:
      tum_veriler = []

  islenen_etiketler = {v.get("kaynak_satir") for v in tum_veriler}

  print(
      f"[{bugun}] Direkt Parça OEM Yakalayıcı Ajan (v4) başladı... Toplam"
      f" {len(araclar)} araç."
  )
  for arac in araclar:
    if arac in islenen_etiketler:
      continue
    print(f"-> Tekil OEM kodları çekiliyor: {arac}")
    try:
      arac_verisi = ai_ile_gercek_veri_uret(arac, bugun)
      arac_verisi["kaynak_satir"] = arac
      arac_verisi["v4_direkt_oem"] = True
      tum_veriler.append(arac_verisi)
      with open(CIKTI_DOSYA, "w", encoding="utf-8") as f:
        json.dump(tum_veriler, f, ensure_ascii=False, indent=2)
      githuba_gonder(f"v4 Direkt OEM: {arac[:25]}")
      bulunan_sayisi = sum(1 for p in arac_verisi["parcalar"] if p["oem_kodu"] != "Sorgulanacak")
      print(
          f"   [OK] ({bulunan_sayisi}/12 gerçek OEM bulundu) Yüklendi: {arac}"
      )
    except Exception as e:
      print(f"   [ATLANDI] ({arac}): {e}")

  print("Tüm araçlar güncellendi!")

main()