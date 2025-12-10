import requests
import json
import time
import re
import os
from typing import Optional, List, Dict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Shopify Credentials from .env
SHOP_URL = os.getenv("SHOP_URL", "thebluered.myshopify.com")
ACCESS_TOKEN = os.getenv("SHOPIFY_ACCESS_TOKEN")
API_VERSION = os.getenv("SHOPIFY_API_VERSION", "2024-01")

BASE_URL = f"https://{SHOP_URL}/admin/api/{API_VERSION}"
HEADERS = {
    "X-Shopify-Access-Token": ACCESS_TOKEN,
    "Content-Type": "application/json"
}

# Bilinen renkler listesi (Türkçe + İngilizce)
KNOWN_COLORS = [
    # Siyah tonları
    "Mat Siyah", "Parlak Siyah", "Siyah",
    # Beyaz tonları  
    "Mat Beyaz", "Parlak Beyaz", "Beyaz",
    # Krom/Gümüş tonları
    "Krom", "Mat Krom", "Gümüş Fırtına", "Silver", "Gümüş",
    # Altın tonları
    "Fırçalanmış Altın", "Mat Altın", "Parlak Altın", "Altın", "Gold",
    # Gri tonları
    "Manyetik Gri", "Antrasit", "Füme", "Gri",
    # Bakır tonları
    "Parlak Bakır", "Bakır", "Rose", "Rose Gold",
    # Diğer renkler
    "Vizon", "Kaşmir", "Pudra", "Nar", "Adaçayı", "Barut", "Beton", 
    "Arduvaz Grisi", "Kırmızı", "Mavi", "Yeşil", "Sarı",
    # İngilizce
    "Black", "White", "Chrome", "Red", "Blue", "Green", "Yellow"
]

def extract_color(title: str, description: str) -> Optional[str]:
    """Başlık veya açıklamadan renk çıkarır."""
    text = f"{title} {description}".lower()
    
    # Önce başlıkta ara (daha güvenilir)
    for color in KNOWN_COLORS:
        if color.lower() in title.lower():
            return color
    
    # Başlıkta bulunamazsa açıklamada ara
    for color in KNOWN_COLORS:
        if color.lower() in description.lower():
            return color
    
    # Tire sonrası pattern kontrolü (örn: "Lavabo Bataryası - Mat Siyah")
    match = re.search(r'-\s*([^-]+)$', title)
    if match:
        suffix = match.group(1).strip()
        for color in KNOWN_COLORS:
            if color.lower() in suffix.lower():
                return color
    
    return None

def get_all_products() -> List[Dict]:
    """Tüm ürünleri çeker."""
    url = f"{BASE_URL}/products.json?limit=250&fields=id,title,body_html,tags"
    all_products = []
    
    print("Ürünler çekiliyor...")
    page = 0
    while url:
        response = requests.get(url, headers=HEADERS)
        if response.status_code != 200:
            print(f"Hata: {response.status_code}")
            break
            
        data = response.json()
        products = data.get("products", [])
        all_products.extend(products)
        page += 1
        
        if page % 5 == 0:
            print(f"  {len(all_products)} ürün çekildi...")
        
        # Pagination
        link_header = response.headers.get("Link")
        url = None
        if link_header:
            for link in link_header.split(", "):
                if 'rel="next"' in link:
                    url = link[link.index("<")+1 : link.index(">")]
                    break
    
    print(f"Toplam {len(all_products)} ürün bulundu.")
    return all_products

def update_product_tags(product_id: int, current_tags: str, color: str) -> bool:
    """Ürün tag'lerine renk ekler."""
    url = f"{BASE_URL}/products/{product_id}.json"
    
    # Mevcut tag'leri parse et
    tags_list = [t.strip() for t in current_tags.split(",") if t.strip()]
    
    # Eski renk tag'lerini kaldır
    tags_list = [t for t in tags_list if not t.startswith("renk:")]
    
    # Yeni renk tag'i ekle
    tags_list.append(f"renk:{color}")
    
    new_tags = ", ".join(tags_list)
    
    payload = {
        "product": {
            "id": product_id,
            "tags": new_tags
        }
    }
    
    response = requests.put(url, headers=HEADERS, json=payload)
    return response.status_code == 200

def main():
    print("=" * 50)
    print("RENK ÇIKARMA VE SHOPIFY GÜNCELLEME")
    print("=" * 50)
    
    products = get_all_products()
    
    updated = 0
    skipped = 0
    no_color = 0
    
    print("\nRenk çıkarma ve güncelleme başlıyor...")
    
    for i, p in enumerate(products):
        product_id = p["id"]
        title = p.get("title", "")
        description = p.get("body_html", "") or ""
        current_tags = p.get("tags", "") or ""
        
        # Renk çıkar
        color = extract_color(title, description)
        
        if not color:
            no_color += 1
            continue
        
        # Zaten renk tag'i varsa atla
        if f"renk:{color}" in current_tags:
            skipped += 1
            continue
        
        # Güncelle
        success = update_product_tags(product_id, current_tags, color)
        
        if success:
            print(f"✅ {title[:40]}... -> {color}")
            updated += 1
        else:
            print(f"❌ {title[:40]}... güncelenemedi")
        
        time.sleep(0.3)  # Rate limiting
        
        if (i + 1) % 100 == 0:
            print(f"\nİlerleme: {i + 1}/{len(products)} ({updated} güncellendi)")
    
    print("\n" + "=" * 50)
    print(f"TAMAMLANDI!")
    print(f"  Güncellenen: {updated}")
    print(f"  Zaten var: {skipped}")
    print(f"  Renk bulunamadı: {no_color}")
    print("=" * 50)

if __name__ == "__main__":
    main()
