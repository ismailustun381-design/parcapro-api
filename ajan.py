import json
import os
import subprocess
from datetime import datetime
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"
HEDEF_DOSYA = "hedef_araclar.txt"
CIKTI_DOSYA = "veriler.json"


def hedef_araclari_oku():
  if not os.path.exists(HEDEF_DOSYA):
    varsayilan_araclar = [
        "Renault Megane IV 1.3 TCe (2018-2025) - VIN WMI: VF1, Kasa: RFB",
        "Renault Megane II 1.5 dCi (2003-2009) - VIN WMI: VF1, Kasa: BM0",
        "Fiat Egea 1.3 Multijet (2015-2025) - VIN WMI: ZFA, Kasa: 356",
        "Volkswagen Golf 7 1.6 TDI (2013-2020) - VIN WMI: WVW, Kasa: AU",
    ]
    with open(HEDEF_DOSYA, "w", encoding="utf-8") as f:
      f.write("\n".join(varsayilan_araclar))
  with open(HEDEF_DOSYA, "r", encoding="utf-8") as f:
    return [satir.strip() for satir in f if satir.strip()]


def ai_ile_veri_uret(arac_tanimi, bugun):
  prompt = f"""
    Sen bir otomotiv yedek parça veri uzmanısın. Aşağıdaki araç için Türkiye piyasasına uygun en çok değişen 4 temel bakım/yedek parçasını (Yağ Filtresi, Hava Filtresi, Ön Fren Balatası, Bujiler veya Yakıt Filtresi) oluştur.
    Araç: {arac_tanimi}
    
    Sadece ve sadece geçerli bir JSON objesi döndür, başka hiçbir açıklama yazma. Format birebir şöyle olsun:
    {{
      "id": "kucuk-harf-tireli-benzersiz-id",
      "marka": "Marka Adı",
      "model": "Model ve Motor Adı",
      "yil_baslangic": 2018,
      "yil_bitis": 2025,
      "vin_wmi": "İlk 3 hane VIN kodu",
      "vin_kasa_kodu": "4-6 hane kasa kodu",
      "parcalar": [
        {{
          "kategori": "Filtre Grubu veya Fren Sistemi",
          "parca_adi": "Parça Adı",
          "oem_kodu": "Gerçekçi OEM Kodu",
          "orijinal_fiyat": 650,
          "muadil_marka": "Mann veya Bosch veya TRW",
          "muadil_fiyat": 420,
          "kasa_uyumu": "Tümü",
          "sanziman_uyumu": "Tümü",
          "satici_adi": "Yetkili Dağıtıcı",
          "satis_linki": "https://google.com",
          "sponsorlu": true,
          "son_guncelleme": "{bugun}"
        }}
      ]
    }}
    """
  yanit = requests.post(
      OLLAMA_URL,
      json={
          "model": MODEL_NAME,
          "prompt": prompt,
          "stream": False,
          "format": "json",
      },
      timeout=120,
  )
  veri_metni = yanit.json().get("response", "{}")
  return json.loads(veri_metni)


def githuba_gonder(bugun):
  subprocess.run(["git", "add", "."], check=False)
  subprocess.run(
      ["git", "commit", "-m", f"Otomatik AI Guncellemesi: {bugun}"], check=False
  )
  subprocess.run(["git", "push", "origin", "main"], check=False)


def main():
  bugun = datetime.now().strftime("%Y-%m-%d")
  araclar = hedef_araclari_oku()
  tum_veriler = []

  print(f"[{bugun}] AI Ajan çalışıyor... Toplam {len(araclar)} araç işlenecek.")
  for arac in araclar:
    print(f"-> İşleniyor: {arac}")
    try:
      arac_verisi = ai_ile_veri_uret(arac, bugun)
      tum_veriler.append(arac_verisi)
    except Exception as e:
      print(f"Hata ({arac}): {e}")

  if tum_veriler:
    with open(CIKTI_DOSYA, "w", encoding="utf-8") as f:
      json.dump(tum_veriler, f, ensure_ascii=False, indent=2)
    print("veriler.json güncellendi, GitHub Pages'e gönderiliyor...")
    githuba_gonder(bugun)
    print("İşlem tamamlandı! Canlı sayfanız 1 dakika içinde güncellenecektir.")


main()
  