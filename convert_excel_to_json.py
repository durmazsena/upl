"""
Excel Veri Dönüştürücü - Tarım Sektörü için Chat Uyumlu JSON
Bu script, upl_abt.xlsx dosyasını shopify_agent_v3.py ile uyumlu JSON formatına dönüştürür.
"""

import pandas as pd
import json
from typing import List, Dict, Any
import uuid


def create_sector_profile() -> Dict[str, Any]:
    """Tarım sektörü için profil oluşturur."""
    return {
        "sector_name": "Tarımsal İlaçlar ve Bitki Koruma Ürünleri",
        "primary_category_feature": "Kategori",
        "key_attributes": [
            {"name": "category", "tr": "Kategori"},
            {"name": "brand", "tr": "Marka"},
            {"name": "price", "tr": "Fiyat"},
            {"name": "subcategory", "tr": "Kullanım Alanı"},
            {"name": "material", "tr": "Etken Madde"}
        ],
        "agent_persona": {
            "name": "Tarım Danışmanı",
            "role": "Çiftçilerin ve tarım profesyonellerinin ihtiyaçlarına yönelik en uygun bitki koruma ürünlerini önerme yetkisine sahip uzman.",
            "tone": "Dostça, bilgilendirici ve güvenilir.",
            "example_greeting": "Merhaba! Size tarımsal ilaçlar ve bitki koruma ürünleri konusunda yardımcı olabilirim. Hangi ürün grubu veya hangi bitki için çözüm arıyorsunuz?"
        },
        "question_prompts": {
            "category": "Hangi ürün kategorisinde arama yapıyorsunuz? (Örneğin: Herbisitler, Fungisitler, İnsektisitler)",
            "subcategory": "Hangi bitki veya kullanım alanı için ürün arıyorsunuz? (Örneğin: Buğday, Mısır, Domates, Bağ)",
            "brand": "Hangi markalara ilgi duyuyorsunuz?",
            "butce_max": "Maksimum bütçeniz nedir?"
        },
        "system_prompt_examples": [
            "Örnek 1: 'Buğday için yabancı ot ilacı' -> kategori: 'Herbisitler', kullanım alanı: 'Buğday'",
            "Örnek 2: 'Elma bahçesi için mantar ilacı' -> kategori: 'Fungisitler', kullanım alanı: 'Elma'",
            "Örnek 3: 'Domates serasında böcek sorunu' -> kategori: 'İnsektisitler', kullanım alanı: 'Domates Sera'"
        ],
        "exclusions_examples": {
            "Herbisitler": ["Yabancı ot dışı ürünler"],
            "Fungisitler": ["Böcek ilaçları"],
            "İnsektisitler": ["Mantar ilaçları"]
        }
    }


def extract_tags(row: pd.Series) -> List[str]:
    """
    Ürün satırından tag listesi oluşturur.
    """
    tags = []
    
    # Kategori
    if pd.notna(row.get('category')):
        tags.append(str(row['category']).strip())
    
    # Marka
    if pd.notna(row.get('brand')):
        tags.append(str(row['brand']).strip().upper())
    
    # Alt kategori / Kullanım alanları
    if pd.notna(row.get('subcategory')):
        subcats = str(row['subcategory']).split(',')
        for subcat in subcats[:5]:  # İlk 5 kullanım alanı
            cleaned = subcat.strip()
            if cleaned:
                tags.append(f"kullanim:{cleaned}")
    
    return tags


def extract_features_dict(features_str: str) -> Dict[str, str]:
    """
    Features string'ini dictionary'e dönüştürür.
    """
    if pd.isna(features_str) or not features_str:
        return {}
    
    features = {}
    try:
        # "Key: Value | Key2: Value2" formatını parse et
        parts = str(features_str).split('|')
        for part in parts:
            if ':' in part:
                key, value = part.split(':', 1)
                features[key.strip()] = value.strip()
    except:
        pass
    
    return features


def convert_row_to_product(row: pd.Series, index: int) -> Dict[str, Any]:
    """
    DataFrame satırını ürün dictionary'sine dönüştürür.
    """
    # ID oluştur
    product_id = str(row.get('product_code', f'TARIM_{index}'))
    
    # Fiyat
    price = 0.0
    if pd.notna(row.get('price')):
        try:
            price = float(row['price'])
        except:
            price = 0.0
    
    # Description oluştur
    description_parts = []
    if pd.notna(row.get('description')):
        description_parts.append(str(row['description']))
    if pd.notna(row.get('specifications')):
        description_parts.append(f"Teknik Özellikler: {row['specifications']}")
    if pd.notna(row.get('features')):
        description_parts.append(f"Özellikler: {row['features']}")
    
    description = " | ".join(description_parts) if description_parts else "Açıklama mevcut değil."
    
    # URL
    url = str(row.get('url', '')) if pd.notna(row.get('url')) else ''
    
    # Image URL
    image_url = str(row.get('main_image', '')) if pd.notna(row.get('main_image')) else ''
    
    # Kategori
    category = str(row.get('category', 'Genel')).lower().strip() if pd.notna(row.get('category')) else 'genel'
    
    # Marka
    brand = str(row.get('brand', 'UPL')).strip() if pd.notna(row.get('brand')) else 'UPL'
    
    # Kullanım alanı (subcategory)
    subcategory = str(row.get('subcategory', '')).strip() if pd.notna(row.get('subcategory')) else ''
    
    return {
        "id": product_id,
        "title": str(row.get('product_name', f'Ürün {index}')).strip() if pd.notna(row.get('product_name')) else f'Ürün {index}',
        "description": description,
        "price": price,
        "url": url,
        "image_url": image_url,
        "attributes": {
            "category": category,
            "brand": brand,
            "style": f"kullanim:{subcategory}" if subcategory else "",
            "color": "belirsiz",
            "tags": extract_tags(row),
            "options": [
                {
                    "name": "Title",
                    "values": ["Default Title"],
                    "position": 1
                }
            ],
            "variants": [
                {
                    "id": f"{product_id}_var1",
                    "title": "Default Title",
                    "price": price,
                    "sku": product_id,
                    "inventory": 100,
                    "options": ["Default Title", None, None]
                }
            ],
            "price_range": {
                "min": price,
                "max": price
            },
            # Tarım spesifik alanlar
            "kullanim_alani": subcategory,
            "features": extract_features_dict(row.get('features', '')),
            "specifications": str(row.get('specifications', '')) if pd.notna(row.get('specifications')) else ''
        }
    }


def convert_excel_to_json(excel_path: str, output_path: str) -> None:
    """
    Excel dosyasını chat uyumlu JSON formatına dönüştürür.
    """
    print(f"📂 Excel dosyası okunuyor: {excel_path}")
    
    # Excel'i oku
    df = pd.read_excel(excel_path)
    print(f"✅ {len(df)} satır okundu.")
    
    # NaN kategorileri filtrele
    df_valid = df[df['category'].notna()].copy()
    print(f"✅ {len(df_valid)} geçerli ürün bulundu.")
    
    # Sektör profilini oluştur
    sector_profile = create_sector_profile()
    
    # Ürünleri dönüştür
    products = []
    for index, row in df_valid.iterrows():
        try:
            product = convert_row_to_product(row, index)
            products.append(product)
        except Exception as e:
            print(f"⚠️ Satır {index} dönüştürülemedi: {e}")
    
    print(f"✅ {len(products)} ürün dönüştürüldü.")
    
    # Final JSON yapısı
    output_data = {
        "sector_profile": sector_profile,
        "products": products
    }
    
    # JSON olarak kaydet
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"🎉 JSON dosyası oluşturuldu: {output_path}")
    
    # Özet bilgiler
    categories = df_valid['category'].dropna().unique().tolist()
    print(f"\n📊 Özet:")
    print(f"   - Toplam ürün: {len(products)}")
    print(f"   - Kategoriler: {categories}")


if __name__ == "__main__":
    import os
    
    # Dosya yolları
    script_dir = os.path.dirname(os.path.abspath(__file__))
    excel_path = os.path.join(script_dir, "upl_abt.xlsx")
    output_path = os.path.join(script_dir, "products_tarim.json")
    
    # Dönüştürme işlemini başlat
    convert_excel_to_json(excel_path, output_path)
