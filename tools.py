"""
LLM Tool Agent - Tool-calling agent for feature extraction, scoring, and strategy selection.
"""

import json
from typing import List, Dict, Any
from openai import OpenAI


class LLMToolAgent:
    """LLM-based agent with tools for feature extraction, scoring, and strategy selection."""
    
    TOOLS = [
        {
            "type": "function",
            "function": {
                "name": "extract_features",
                "description": "Kullanıcının ek talebinden özellik ve anahtar kelimeler çıkarır",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "keywords": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Ürün arama için anahtar kelimeler"
                        },
                        "preferences": {
                            "type": "object",
                            "description": "Çıkarılan tercihler (renk, stil, özellik vb.)"
                        }
                    },
                    "required": ["keywords"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "score_products",
                "description": "Verilen anahtar kelimelere göre ürünleri puanlar",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "product_scores": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "product_id": {"type": "string"},
                                    "score": {"type": "number"},
                                    "matched_keywords": {"type": "array", "items": {"type": "string"}}
                                }
                            }
                        }
                    },
                    "required": ["product_scores"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "select_strategy",
                "description": "Puanlara göre satış stratejisi seçer",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "strategy": {
                            "type": "string",
                            "enum": ["perfect_match", "good_match", "alternatives"],
                            "description": "Seçilen strateji"
                        },
                        "reason": {
                            "type": "string",
                            "description": "Strateji seçim nedeni"
                        }
                    },
                    "required": ["strategy"]
                }
            }
        }
    ]
    
    def __init__(self, llm_client: OpenAI):
        self.llm_client = llm_client
    
    def run_agent(self, user_input: str, products: List, selections: Dict) -> Dict[str, Any]:
        """Runs the agent to analyze products and select strategy using semantic matching."""
        
        # Build product context (top 10 products)
        product_details = []
        for i, p in enumerate(products[:10]):
            desc = p.description[:200] if p.description else 'Açıklama yok'
            product_details.append(f"{i+1}. {p.title}\n   Fiyat: {p.price}₺\n   Açıklama: {desc}")
        
        selection_summary = ", ".join([f"{k}: {v['value']}" for k, v in selections.items() if v.get('value')])
        
        # LLM prompt for semantic scoring
        prompt = f"""Sen bir ürün değerlendirme uzmanısın. Kullanıcının isteklerine göre ürünleri puanla.

Kullanıcının seçimleri: {selection_summary}
Kullanıcının ek talebi: "{user_input}"

Mevcut ürünler:
{chr(10).join(product_details)}

Her ürün için 0.0 ile 1.0 arasında bir uyumluluk skoru ver.
Ürün açıklamasında kullanıcının istediği özellikler (doğrudan veya dolaylı) varsa skor yükselt.

JSON formatında yanıt ver:
{{
  "scores": [
    {{"index": 1, "score": 0.X, "reason": "kısa neden"}},
    ...
  ],
  "best_match_reason": "En iyi eşleşmeyi açıkla"
}}"""

        # Results
        tool_results = {
            "keywords": user_input.split(),
            "product_scores": [],
            "strategy": "alternatives"
        }
        
        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                max_tokens=500,
                temperature=0.3
            )
            
            result = json.loads(response.choices[0].message.content)
            scores = result.get("scores", [])
            
            print(f"[LLMAgent] Semantic scoring for '{user_input}':")
            
            for score_item in scores:
                idx = score_item.get("index", 1) - 1
                if 0 <= idx < len(products):
                    product = products[idx]
                    score = score_item.get("score", 0.5)
                    reason = score_item.get("reason", "")
                    
                    tool_results["product_scores"].append({
                        "product_id": product.id,
                        "product_title": product.title[:50],
                        "score": round(score, 2),
                        "reason": reason
                    })
                    
                    print(f"  - {product.title[:40]}: {score:.2f} ({reason})")
            
            # Sort by score
            tool_results["product_scores"].sort(key=lambda x: x["score"], reverse=True)
            
            # Categorize products by strategy thresholds
            perfect_match_products = [p for p in tool_results["product_scores"] if p["score"] >= 0.75]
            good_match_products = [p for p in tool_results["product_scores"] if 0.55 <= p["score"] < 0.75]
            alternative_products = [p for p in tool_results["product_scores"] if p["score"] < 0.55]
            
            print(f"[LLMAgent] Product distribution - Perfect: {len(perfect_match_products)}, Good: {len(good_match_products)}, Alternatives: {len(alternative_products)}")
            
            # Determine strategy based on which category has products
            if perfect_match_products:
                tool_results["strategy"] = "perfect_match"
                tool_results["strategy_products"] = perfect_match_products
                print(f"[LLMAgent] Strategy: perfect_match with {len(perfect_match_products)} products")
            elif good_match_products:
                tool_results["strategy"] = "good_match"
                tool_results["strategy_products"] = good_match_products
                print(f"[LLMAgent] Strategy: good_match with {len(good_match_products)} products")
            else:
                tool_results["strategy"] = "alternatives"
                tool_results["strategy_products"] = alternative_products if alternative_products else tool_results["product_scores"]
                print(f"[LLMAgent] Strategy: alternatives with {len(tool_results['strategy_products'])} products")
            
        except Exception as e:
            print(f"[LLMAgent] Semantic scoring error: {e}")
            tool_results["strategy"] = "alternatives"
            tool_results["strategy_products"] = []
        
        return tool_results
    
    def generate_response(self, strategy: str, products: List, selections: Dict) -> str:
        """Generates sales response based on strategy."""
        
        product_names = [p.title for p in products[:6]]
        selection_summary = ", ".join([f"{k}: {v['value']}" for k, v in selections.items() if v.get('value')])
        
        if strategy == "perfect_match":
            prompt = f"""Sen uzman bir satış danışmanısın. Müşteriye ürün öneriyorsun.

Müşteri şunları istedi: {selection_summary}
Önerilen ürünler: {', '.join(product_names)}

CEVABINI ŞU ŞEKİLDE BAŞLAT: "Sizin için tam aradığınız özelliklerde ürünler buldum!"

Sonra 2-3 cümle ile:
- Bu ürünlerin neden mükemmel bir seçim olduğunu anlat
- Satışı kapatacak ikna edici bir mesaj ver

Pazarlamacı ve ikna edici ol. Türkçe yaz."""

        elif strategy == "good_match":
            prompt = f"""Sen uzman bir satış danışmanısın. Müşteriye ürün öneriyorsun.

Müşteri şunları istedi: {selection_summary}
Önerilen ürünler: {', '.join(product_names)}

CEVABINI ŞU ŞEKİLDE BAŞLAT: "Sizin için çok uygun seçenekler buldum!"

Sonra 2-3 cümle ile:
- Bu ürünlerin müşterinin isteklerine nasıl uyduğunu anlat
- Satışı kapatacak ikna edici bir mesaj ver

Pazarlamacı ve ikna edici ol. Türkçe yaz."""

        else:  # alternatives
            prompt = f"""Sen uzman bir satış danışmanısın. Müşteriye alternatif ürünler öneriyorsun.

Müşteri şunları istedi: {selection_summary}
Alternatif ürünler: {', '.join(product_names)}

CEVABINI ŞU ŞEKİLDE BAŞLAT: "İşte sizin için tercih edilebilecek ürünler!"

Sonra 2-3 cümle ile:
- Bu alternatiflerin neden iyi birer seçenek olduğunu anlat
- Satışı teşvik edecek pozitif bir mesaj ver

Pazarlamacı ve ikna edici ol. Türkçe yaz."""

        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"[LLMAgent] Response generation error: {e}")
            return f"İşte sizin için seçtiğimiz {len(products)} ürün:"
    
    def answer_followup(self, question: str, selections: Dict, products: List, conversation_history: List) -> str:
        """Answers follow-up questions using conversation context.
        
        Args:
            question: User's follow-up question
            selections: User's previous selections (category, color, etc.)
            products: List of shown products
            conversation_history: List of previous messages [{role, content}]
        
        Returns:
            LLM-generated answer string
        """
        
        print(f"[LLMAgent] Answering follow-up question: '{question}'")
        
        # Build selection summary
        selection_summary = ", ".join([f"{k}: {v['value']}" for k, v in selections.items() if v.get('value')])
        
        # Build product details
        product_details = []
        for i, p in enumerate(products[:5]):
            title = p.title if hasattr(p, 'title') else p.get('title', 'Ürün')
            price = p.price if hasattr(p, 'price') else p.get('price', 0)
            product_details.append(f"{i+1}. {title} - {price}₺")
        
        # Build conversation context (last 6 messages)
        history_text = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in conversation_history[-6:]])
        
        prompt = f"""Sen bir banyo ürünleri satış danışmanısın. Kullanıcıya daha önce ürün önerdin ve şimdi takip sorusu soruyor.

Kullanıcının önceki seçimleri:
{selection_summary}

Gösterilen ürünler:
{chr(10).join(product_details)}

Son konuşma:
{history_text}

Kullanıcının yeni sorusu: "{question}"

Bu soruya önceki seçimlerini ve gösterilen ürünleri dikkate alarak kısa ve yardımcı bir cevap ver. 
- Türkçe yanıt ver
- 2-3 cümle ile sınırlı tut
- Satış odaklı ve ikna edici ol"""
        
        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.7
            )
            answer = response.choices[0].message.content.strip()
            print(f"[LLMAgent] Follow-up answer generated successfully")
            return answer
        except Exception as e:
            print(f"[LLMAgent] Follow-up answer error: {e}")
            return "Üzgünüm, sorunuzu anlayamadım. Lütfen tekrar dener misiniz?"
    
    def detect_message_intent(self, user_message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Dynamically detects user intent at ANY point in the conversation.
        
        This is the universal intent detector that works for:
        - Category selection questions ("hangisi daha iyi?")
        - Product questions ("bu ürün şu bitkide işe yarar mı?")
        - Feature selection questions
        - New search requests
        - Reset requests
        
        Args:
            user_message: User's message
            context: {
                "current_step": str,  # init, category_selected, awaiting_smart_category, etc.
                "available_categories": List[str],
                "available_options": List[str],  # Current selectable options
                "filtered_products": List,  # Current product list
                "selections": Dict,  # User's previous selections
            }
        
        Returns:
            {
                "intent": "question" | "selection" | "new_search" | "reset",
                "answer": "LLM answer if question" | None,
                "selected_value": "value if selection" | None,
                "category": "category if new_search" | None,
                "confidence": 0.0-1.0
            }
        """
        
        print(f"[LLMAgent] Detecting intent for: '{user_message}'")
        
        current_step = context.get("current_step", "init")
        available_options = context.get("available_options", [])
        categories = context.get("available_categories", [])
        filtered_products = context.get("filtered_products", [])
        selections = context.get("selections", {})
        
        # Build context for LLM
        options_str = ", ".join(available_options[:20]) if available_options else "seçenek yok"
        categories_str = ", ".join(categories[:15])
        selection_summary = ", ".join([f"{k}: {v['value']}" for k, v in selections.items() if v.get('value')])
        
        # Build product info for context
        product_info = []
        for p in filtered_products[:5]:
            title = p.title if hasattr(p, 'title') else p.get('title', '')
            desc = (p.description[:100] if hasattr(p, 'description') else p.get('description', '')[:100]) if p else ''
            product_info.append(f"- {title}: {desc}")
        products_str = chr(10).join(product_info) if product_info else "Ürün listesi yok"
        
        prompt = f"""Sen bir tarım ürünleri satış asistanısın. Kullanıcının mesajının amacını belirle.

MEVCUT DURUM:
- Adım: {current_step}
- Kullanıcının önceki seçimleri: {selection_summary or 'Henüz seçim yok'}
- Mevcut seçenekler: {options_str}
- Mevcut kategoriler: {categories_str}
- Filtrelenmiş ürünler:
{products_str}

KULLANICININ MESAJI: "{user_message}"

Bu mesajın amacını belirle ve JSON formatında yanıt ver:

1. ÜRÜN ARAMA (search): Kullanıcı ürün arıyor, bitki/kullanım alanı belirtiyor
   Örnekler: "mısır için ürün arıyorum", "buğday için ilaç istiyorum", "domates hastalıkları için", "yabancı ot ilacı lazım"
   ANAHTAR KELİMELER: arıyorum, istiyorum, lazım, bakıyorum, için ürün, için ilaç
   → {{"intent": "search"}}

2. SORU (question): Kullanıcı SADECE bilgi istiyor, karşılaştırma yapıyor, tavsiye istiyor (ürün aramıyor)
   Örnekler: "hangisi daha iyi?", "bu ürün işe yarar mı?", "fiyatları nasıl?", "aralarındaki fark ne?"
   → {{"intent": "question", "answer": "Soruya detaylı ve yardımcı cevap"}}

3. SEÇİM (selection): Kullanıcı mevcut seçeneklerden birini seçiyor
   Örnekler: "herbisitler", "fungisitler", tek kelime kategori/marka seçimi
   → {{"intent": "selection", "selected_value": "seçilen değer"}}

4. YENİ ARAMA (new_search): Kullanıcı FARKLI bir kategoriye geçmek istiyor (önceki arama tamamlandıktan sonra)
   Örnekler: "başka ürünlere bakalım", "fungisitlere de bakayım"
   → {{"intent": "new_search", "category": "varsa kategori adı veya null"}}

5. SIFIRLAMA (reset): Kullanıcı sohbeti baştan başlatmak istiyor
   Örnekler: "baştan başla", "sıfırla"
   → {{"intent": "reset"}}

ÖNEMLİ KURALLAR:
- "arıyorum", "istiyorum", "lazım", "için ürün/ilaç" gibi ifadeler varsa → MUTLAKA "search" intent'i
- Soru işareti veya karşılaştırma ifadesi varsa VE arama ifadesi YOKSA → "question" intent'i
- Eğer intent "question" ise, "answer" alanında cevap ver. Türkçe, 2-4 cümle olsun.

Sadece JSON döndür."""

        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                max_tokens=400,
                temperature=0.5
            )
            
            result = json.loads(response.choices[0].message.content)
            intent = result.get("intent", "question")
            
            print(f"[LLMAgent] Intent detected: {intent}")
            
            # Normalize category if provided
            category = result.get("category")
            if category:
                category = category.lower().strip()
                for cat in categories:
                    if category in cat.lower() or cat.lower() in category:
                        category = cat
                        break
            
            return {
                "intent": intent,
                "answer": result.get("answer"),
                "selected_value": result.get("selected_value"),
                "category": category,
                "confidence": 0.9
            }
            
        except Exception as e:
            print(f"[LLMAgent] Intent detection error: {e}")
            return {
                "intent": "question",
                "answer": "Üzgünüm, sorunuzu tam anlayamadım. Lütfen tekrar dener misiniz?",
                "selected_value": None,
                "category": None,
                "confidence": 0.3
            }
    
    def classify_intent(self, user_message: str, available_categories: List[str]) -> Dict[str, Any]:
        """Legacy method - calls detect_message_intent with minimal context."""
        context = {
            "current_step": "awaiting_followup",
            "available_categories": available_categories,
            "available_options": available_categories,
            "filtered_products": [],
            "selections": {}
        }
        result = self.detect_message_intent(user_message, context)
        return {
            "intent": result.get("intent", "question") if result.get("intent") != "selection" else "question",
            "category": result.get("category"),
            "confidence": result.get("confidence", 0.5)
        }
    
    def extract_entities_from_text(self, text: str, available_categories: List[str], 
                                    available_styles: List[str]) -> Dict[str, Any]:
        """Extracts category, style, and other features from free text using LLM.
        
        This is used when user types free text instead of selecting from cards.
        Returns extracted entities and which features are still missing.
        
        Args:
            text: User's free text input
            available_categories: List of available product categories
            available_styles: List of available styles/usage areas
        
        Returns:
            {
                "category": "herbisitler" | None,
                "style": "kullanim:Mısır" | None,
                "brand": "upl" | None,
                "additional_query": "temizlik, su tasarrufu",
                "extracted_features": ["category", "style"],  # What was found
                "missing_features": ["brand"],  # What should be asked
                "confidence": 0.8
            }
        """
        
        print(f"[LLMAgent] Extracting entities from text: '{text}'")
        
        # Build context for LLM
        categories_str = ", ".join(available_categories[:20])
        styles_str = ", ".join(available_styles[:20]) if available_styles else "Kullanım alanları henüz belirlenmedi"
        
        prompt = f"""Sen bir ürün arama asistanısın. Kullanıcının yazdığı metinden özellikler çıkar.

Kullanıcının mesajı: "{text}"

Mevcut kategoriler: {categories_str}
Mevcut kullanım alanları/stiller: {styles_str}

Bu metinden çıkarabildiğin bilgileri JSON olarak döndür:

{{
    "category": "tespit edilen kategori (küçük harf) veya null",
    "style": "tespit edilen kullanım alanı/bitki (örn: kullanim:Mısır) veya null",
    "brand": "tespit edilen marka veya null",
    "additional_query": "ürün özelliklerine dair ek talepler (örn: organik, hızlı etkili)",
    "confidence": 0.0-1.0
}}

ÖNEMLİ KURALLAR:
1. Kategori için SADECE mevcut kategorilerden birini seç (herbisitler, fungisitler, insektisitler-akarisitler, fumigantlar, bitki gelişim düzenleyiciler, yayıcı yapıştırıcılar, tohum)
2. Kullanım alanı için bitkiyi tespit et (mısır, buğday, domates, elma vb.) ve "kullanim:Bitki" formatında yaz
3. Eğer "yabancı ot", "ot ilacı", "herbisit" geçiyorsa → category: "herbisitler"
4. Eğer "mantar", "küf", "fungisit" geçiyorsa → category: "fungisitler"  
5. Eğer "böcek", "zararlı", "insektisit" geçiyorsa → category: "insektisitler-akarisitler"
6. Tespit edemediğin alanları null bırak

Sadece JSON döndür."""

        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                max_tokens=200,
                temperature=0.3
            )
            
            result = json.loads(response.choices[0].message.content)
            
            # Normalize category
            category = result.get("category")
            if category:
                category = category.lower().strip()
                # Match with available categories
                matched = False
                for avail_cat in available_categories:
                    if category in avail_cat.lower() or avail_cat.lower() in category:
                        category = avail_cat.lower()
                        matched = True
                        break
                if not matched:
                    category = None
            
            # Determine extracted and missing features
            extracted_features = []
            missing_features = []
            
            if category:
                extracted_features.append("category")
            else:
                missing_features.append("category")
            
            style = result.get("style")
            if style:
                extracted_features.append("style")
            else:
                missing_features.append("style")
            
            brand = result.get("brand")
            if brand:
                extracted_features.append("brand")
            
            print(f"[LLMAgent] Extracted - Category: {category}, Style: {style}, Brand: {brand}")
            print(f"[LLMAgent] Extracted features: {extracted_features}, Missing: {missing_features}")
            
            return {
                "category": category,
                "style": style,
                "brand": brand,
                "additional_query": result.get("additional_query", ""),
                "extracted_features": extracted_features,
                "missing_features": missing_features,
                "confidence": result.get("confidence", 0.7)
            }
            
        except Exception as e:
            print(f"[LLMAgent] Entity extraction error: {e}")
            return {
                "category": None,
                "style": None,
                "brand": None,
                "additional_query": text,
                "extracted_features": [],
                "missing_features": ["category", "style"],
                "confidence": 0.3
            }

