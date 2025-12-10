import requests
import json
import re
import os
from typing import Dict, List, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Shopify Credentials from .env
SHOP_URL = os.getenv("SHOP_URL", "thebluered.myshopify.com")
ACCESS_TOKEN = os.getenv("SHOPIFY_ACCESS_TOKEN")
API_VERSION = os.getenv("SHOPIFY_API_VERSION", "2024-01")

# Output Files
RAW_OUTPUT_FILE = "shopify_raw_dump.json"
OUTPUT_FILE = "products_shopify.json"

def clean_html(raw_html):
    if not raw_html:
        return ""
    cleanr = re.compile('<.*?>')
    cleantext = re.sub(cleanr, '', raw_html)
    return cleantext.strip()

def fetch_products():
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/products.json?limit=250"
    headers = {
        "X-Shopify-Access-Token": ACCESS_TOKEN,
        "Content-Type": "application/json"
    }
    products = []
    
    print(f"Fetching products from {SHOP_URL}...")
    
    while url:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            print(f"Error fetching products: {response.status_code} - {response.text}")
            break
            
        data = response.json()
        products.extend(data.get("products", []))
        
        # Pagination
        link_header = response.headers.get("Link")
        url = None
        if link_header:
            links = link_header.split(", ")
            for link in links:
                if 'rel="next"' in link:
                    url = link[link.index("<")+1 : link.index(">")]
                    break
    
    print(f"Fetched {len(products)} products.")
    return products

import os
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize OpenAI Client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def analyze_sector_with_llm(products):
    print("\n--- ANALYZING SECTOR WITH LLM ---")
    
    # Prepare summary data for LLM
    product_types = {}
    all_tags = {}
    sample_titles = []
    
    for p in products[:50]: # Analyze first 50 products to save tokens
        p_type = p.get("product_type", "Genel")
        product_types[p_type] = product_types.get(p_type, 0) + 1
        
        tags = p.get("tags", "").split(", ") if p.get("tags") else []
        for tag in tags:
            if tag:
                all_tags[tag] = all_tags.get(tag, 0) + 1
        
        sample_titles.append(p.get("title", ""))

    sorted_tags = sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:20]
    
    prompt = f"""
    Analyze the following Shopify store data and generate a 'Sector Profile' in JSON format.
    
    Product Types: {json.dumps(product_types)}
    Top Tags: {json.dumps(dict(sorted_tags))}
    Sample Titles: {json.dumps(sample_titles[:10])}
    
    Output JSON format:
    {{
        "sector_name": "Sector Name (e.g., Winter Sports, Home Decor)",
        "primary_category_feature": "category",
        "key_attributes": [
            {{"name": "category", "tr": "Category Name (in Turkish)"}},
            {{"name": "brand", "tr": "Marka"}},
            {{"name": "price", "tr": "Fiyat"}},
            {{"name": "style", "tr": "Stil/Tarz"}},
            {{"name": "material", "tr": "Malzeme"}},
            {{"name": "color", "tr": "Renk"}}
        ],
        "agent_persona": {{
            "name": "Agent Name",
            "role": "Role Description (in Turkish)",
            "tone": "Tone Description (in Turkish)",
            "example_greeting": "Greeting Example (in Turkish)"
        }},
        "question_prompts": {{
            "category": "Question to ask for category (in Turkish)",
            "style": "Question to ask for style (in Turkish, with examples from data)",
            "color": "Question to ask for color (in Turkish, with examples from data)",
            "brand": "Question to ask for brand (in Turkish)",
            "butce_max": "Maksimum bütçeniz nedir?"
        }},
        "system_prompt_examples": [
            "Example 1: 'Product X' -> category: 'Cat', style: 'Style'",
            "Example 2: 'Product Y' -> category: 'Cat', color: 'Color'"
        ],
        "exclusions_examples": {{
            "Category A": ["Exclusion 1", "Exclusion 2"],
            "Category B": ["Exclusion 3"]
        }}
    }}
    
    IMPORTANT: 
    1. Ensure all Turkish text is natural and professional.
    2. 'question_prompts' for 'style' and 'color' MUST include real examples found in the tags/titles (e.g., "Orn: Modern, Klasik" or "Orn: Freestyle, All-Mountain").
    3. 'system_prompt_examples' should be relevant to the specific products found.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an expert e-commerce analyst."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        profile = json.loads(content)
        print("Sector Profile Generated Successfully.")
        return profile
        
    except Exception as e:
        print(f"Error generating sector profile: {e}")
        # Fallback profile
        return {
            "sector_name": "Genel Magaza",
            "primary_category_feature": "category",
            "key_attributes": [
                {"name": "category", "tr": "Kategori"},
                {"name": "price", "tr": "Fiyat"}
            ],
            "agent_persona": {
                "name": "Satis Asistani",
                "role": "Satis Danismani",
                "tone": "Yardimsever",
                "example_greeting": "Merhaba, nasil yardimci olabilirim?"
            },
            "question_prompts": {
                "category": "Hangi urunle ilgileniyorsunuz?",
                "style": "Nasil bir tarz ariyorsunuz?",
                "color": "Hangi renk?",
                "brand": "Marka tercihiniz var mi?",
                "butce_max": "Butceniz nedir?"
            },
            "system_prompt_examples": [],
            "exclusions_examples": {}
        }

def transform_products(shopify_products, sector_profile):
    transformed_products = []
    
    for p in shopify_products:
        # Basic fields
        p_id = str(p.get("id"))
        title = p.get("title")
        description = clean_html(p.get("body_html", ""))
        vendor = p.get("vendor")
        product_type = p.get("product_type")
        tags = p.get("tags", "").split(", ") if p.get("tags") else []
        handle = p.get("handle")
        
        # Options extraction (Essential for dynamic flow)
        options = []
        raw_options = p.get("options", [])
        for opt in raw_options:
            options.append({
                "name": opt.get("name"),
                "values": opt.get("values", []),
                "position": opt.get("position")
            })

        # Variant info (Full extraction)
        variants = []
        min_price = float('inf')
        max_price = 0.0
        
        raw_variants = p.get("variants", [])
        for v in raw_variants:
            v_price = float(v.get("price", 0))
            if v_price < min_price: min_price = v_price
            if v_price > max_price: max_price = v_price
            
            variants.append({
                "id": str(v.get("id")),
                "title": v.get("title"),
                "price": v_price,
                "sku": v.get("sku", ""),
                "inventory": v.get("inventory_quantity", 0),
                "options": [
                    v.get("option1"),
                    v.get("option2"),
                    v.get("option3")
                ]
            })
            
        if not variants:
            min_price = 0.0
        
        # Main variant for display
        main_variant = raw_variants[0] if raw_variants else {}
        price = float(main_variant.get("price", 0)) if main_variant else 0.0
            
        # Image
        images = p.get("images", [])
        image_url = images[0].get("src") if images else ""
        
        # Attributes extraction
        attributes = {
            "category": product_type.lower() if product_type else "genel",
            "brand": vendor,
            "style": "standart", # Will be updated by tags
            "color": "belirsiz", # Will be updated by tags/options
            "tags": tags,
            "options": options,   # NEW: Structured options
            "variants": variants, # NEW: Structured variants
            "price_range": {"min": min_price, "max": max_price}
        }
        
        # Dynamic Attribute Extraction from Options & Tags
        # Map options to attributes for easier filtering
        for opt in options:
            opt_name = opt["name"].lower()
            if "color" in opt_name or "renk" in opt_name:
                attributes["color_options"] = opt["values"]
            elif "size" in opt_name or "beden" in opt_name or "boyut" in opt_name:
                attributes["size_options"] = opt["values"]
            elif "material" in opt_name or "malzeme" in opt_name:
                attributes["material_options"] = opt["values"]

        # Tag Analysis for Style/Color fallback
        for tag in tags:
            tag_lower = tag.lower().strip()
            if tag_lower in ["siyah", "beyaz", "kirmizi", "mavi", "yesil", "sari", "black", "white", "red", "blue", "green", "yellow"]:
                if attributes["color"] == "belirsiz": attributes["color"] = tag_lower
            elif tag_lower != vendor.lower() and tag_lower != product_type.lower():
                if attributes["style"] == "standart": attributes["style"] = tag_lower

        transformed_product = {
            "id": p_id,
            "title": title,
            "description": description,
            "price": price,
            "url": f"/products/{handle}",
            "image_url": image_url,
            "attributes": attributes
        }
        
        transformed_products.append(transformed_product)
        
    return transformed_products

def main():
    shopify_products = fetch_products()
    
    if not shopify_products:
        print("No products fetched.")
        return

    # Save RAW data
    with open(RAW_OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(shopify_products, f, ensure_ascii=False, indent=2)
    print(f"Raw Shopify data saved to {RAW_OUTPUT_FILE}")

    # Analyze Sector with LLM
    sector_profile = analyze_sector_with_llm(shopify_products)

    # Transform Products
    transformed_data = transform_products(shopify_products, sector_profile)
    
    # Create final JSON structure
    final_json = {
        "sector_profile": sector_profile,
        "products": transformed_data
    }
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(final_json, f, ensure_ascii=False, indent=2)
        
    print(f"Successfully saved {len(transformed_data)} products to {OUTPUT_FILE}")
    print(f"Detected Sector: {sector_profile.get('sector_name')}")

if __name__ == "__main__":
    main()
