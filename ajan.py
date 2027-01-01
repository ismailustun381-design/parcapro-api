import json
import os
import re
import subprocess
from datetime import datetime
import requests

os.chdir(r"C:\Users\İ7\Desktop\parcapro-api")

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:1.5b"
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

def ai_ile_veri_uret(arac_tanimi, bugun):
  prompt = f"""Sadece JSON ver. Başka yazı yazma.
Araç: {arac_tanimi}
Şu formatta 5 parça (Motor Yağı, Yağ Filtresi, Hava Filtresi, Ön Fren Balatası, Debriyaj Seti) oluştur:
{{"id":"arac-id","marka":"Marka","model":"Model","yil_baslangic":2018,"yil_bitis":2025,"vin_wmi":"VF1","vin_kasa_kodu":"RFB","parcalar":[{{"kategori":"Motor Yağı","parca_adi":"5W-30 Motor Yağı 4L","oem_kodu":"7711943681","orijinal_fiyat":1450,"muadil_marka":"Castrol","muadil_fiyat":1100,"kasa_uyumu":"Tümü","sanziman_uyumu":"Tümü","satici_adi":"Yetkili Satıcı","satis_linki":"https://google.com","sponsorlu":true,"son_guncelleme":"{bugun}"}}]}}"""

  yanit = requests.post(
      OLLAMA_URL,
      json={
          "model": MODEL_NAME,
          "prompt": prompt,
          "stream": False,
          "options": {"num_predict": 650, "temperature": 0.1},
      },
      timeout=180,
  )
  metin = yanit.json().get("response", "")
  eslesme = re.search(r"\{.*\}", metin, re.DOTALL)
  if eslesme:
    return json.loads(eslesme.group(0))
  raise ValueError("JSON ayıklanamadı")

def githuba_gonder(mesaj):
  subprocess.run(["git", "add", "."], check=False)
  subprocess.run(["git", "commit", "-m", mesaj], check=False)
  subprocess.run(["git", "push", "origin", "main"], check=False)

def main():
  bugun = datetime.now().strftime("%Y-%m-%d")
  araclar = hedef_araclari_oku()
  tum_veriler = mevcut_verileri_oku()
  islenen_etiketler = {v.get("kaynak_satir") for v in tum_veriler}

  print(f"[{bugun}] Turbo AI Ajan başladı... Toplam {len(araclar)} araç.")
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
      print(f"   [OK] Canlı siteye gönderildi: {arac}")
    except Exception as e:
      print(f"   [ATLANDI] ({arac}): {e}")

  print("Tüm liste tamamlandı!")

main()