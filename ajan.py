import json
import os
import re
import subprocess
from datetime import datetime
import requests

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"
HEDEF_DOSYA = "hedef_araclar.txt"
CIKTI_DOSYA = "veriler.json"

def hedef_araclari_oku():
  with open(HEDEF_DOSYA, "r", encoding="utf-8") as f:
    return [satir.strip() for satir in f if satir.strip()]

def mevcut_verileri_oku():
  if os.path.exists(CIKTI_DOSYA):
    try:
      with open(CIKTI_DOSYA, "r", encoding="utf-8") as f:
        return json.load(f)
    except Exception:
      return []
  return []

def arac_bilgisi_ayikla(satir):
  marka = satir.split()[0]
  model = satir.split("(")[0].replace(marka, "", 1).strip()
  yillar = re.search(r"\((\d{4})-(\d{4})\)", satir)
  yil_bas = int(yillar.group(1)) if yillar else 2015
  yil_bit = int(yillar.group(2)) if yillar else 2025
  wmi = re.search(r"WMI:\s*([A-Z0-9]+)", satir)
  kasa = re.search(r"Kasa:\s*([A-Z0-9]+)", satir)
  arac_id = re.sub(r"[^a-z0-9]+", "-", f"{marka}-{model}".lower()).strip("-")
  return {
      "id": arac_id,
      "marka": marka,
      "model": model,
      "yil_baslangic": yil_bas,
      "yil_bitis": yil_bit,
      "vin_wmi": wmi.group(1) if wmi else "VF1",
      "vin_kasa_kodu": kasa.group(1) if kasa else "GEN",
  }

def ai_ile_veri_uret(arac_tanimi, bugun):
  temel = arac_bilgisi_ayikla(arac_tanimi)
  prompt = f"""Sen Türkiye otomotiv yedek parça kataloğu uzmanısın.
Araç: {temel['marka']} {temel['model']} ({temel['yil_baslangic']}-{temel['yil_bitis']})

Bu araç için Türkiye piyasasına uygun 8 temel bakım ve yedek parçasını (Motor Yağı, Yağ Filtresi, Hava Filtresi, Polen Filtresi, Ön Fren Balatası, Ön Fren Diski, Manuel Debriyaj Seti, Otomatik Kavrama Seti) SADECE şu 7 sütunlu formatta 8 satır olarak yaz, başka hiçbir açıklama yazma:
Kategori | Parça Adı | Gerçekçi OEM Kodu | Orijinal Fiyat (Sadece Rakam) | Muadil Marka | Muadil Fiyat (Sadece Rakam) | Şanzıman Uyumu (Tümü veya Manuel veya Otomatik)"""

  yanit = requests.post(
      OLLAMA_URL,
      json={
          "model": MODEL_NAME,
          "prompt": prompt,
          "stream": False,
          "options": {"num_predict": 2500, "temperature": 0.2},
      },
      timeout=900,
  )
  metin = yanit.json().get("response", "")
  parcalar = []
  for satir in metin.splitlines():
    if "|" in satir:
      sutunlar = [s.strip() for s in satir.split("|")]
      if len(sutunlar) >= 6:
        try:
          orij_f = int(re.sub(r"[^\d]", "", sutunlar[3]) or 1200)
          muad_f = int(re.sub(r"[^\d]", "", sutunlar[5]) or 850)
        except Exception:
          orij_f, muad_f = 1200, 850
        oem = sutunlar[2] if sutunlar[2] else "OEM-8841"
        parcalar.append({
            "kategori": sutunlar[0],
            "parca_adi": sutunlar[1],
            "oem_kodu": oem,
            "orijinal_fiyat": orij_f,
            "muadil_marka": sutunlar[4],
            "muadil_fiyat": muad_f,
            "kasa_uyumu": "Tümü",
            "sanziman_uyumu": sutunlar[6] if len(sutunlar) > 6 else "Tümü",
            "satici_adi": "Yetkili Satıcı",
            "satis_linki": f"https://google.com{oem}",
            "sponsorlu": True,
            "son_guncelleme": bugun,
        })
  if not parcalar:
    raise ValueError("Satır üretilemedi")
  temel["parcalar"] = parcalar
  return temel

def githuba_gonder(mesaj):
  subprocess.run(["git", "add", "."], check=False)
  subprocess.run(["git", "commit", "-m", mesaj], check=False)
  subprocess.run(["git", "push", "origin", "main"], check=False)

def main():
  bugun = datetime.now().strftime("%Y-%m-%d")
  araclar = hedef_araclari_oku()
  tum_veriler = mevcut_verileri_oku()
  islenen_etiketler = {v.get("kaynak_satir") for v in tum_veriler}

  print(
      f"[{bugun}] Yüksek Kapasiteli AI Ajan başladı... Toplam {len(araclar)}"
      " araç."
  )
  for arac in araclar:
    if arac in islenen_etiketler:
      continue
    print(f"-> İşleniyor: {arac}")
    try:
      arac_verisi = ai_ile_veri_uret(arac, bugun)
      arac_verisi["kaynak_satir"] = arac
      tum_veriler.append(arac_verisi)
      with open(CIKTI_DOSYA, "w", encoding="utf-8") as f:
        json.dump(tum_veriler, f, ensure_ascii=False, indent=2)
      githuba_gonder(f"Eklendi: {arac[:25]}")
      print(
          f"   [OK] ({len(arac_verisi['parcalar'])} parça) Canlı siteye"
          f" gönderildi: {arac}"
      )
    except Exception as e:
      print(f"   [ATLANDI] ({arac}): {e}")

  print("Tüm liste tamamlandı!")

main()