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
    
    def classify_intent(self, user_message: str, available_categories: List[str]) -> Dict[str, Any]:
        """Classifies user intent using LLM.
        
        Args:
            user_message: User's message after products are shown
            available_categories: List of available product categories
        
        Returns:
            {
                "intent": "question" | "new_search" | "reset",
                "category": "extracted category if new_search" | None,
                "confidence": 0.0-1.0
            }
        """
        
        print(f"[LLMAgent] Classifying intent for: '{user_message}'")
        
        # Build category list for prompt
        categories_str = ", ".join(available_categories[:30])
        
        prompt = f"""Kullanıcı bir ürün asistanıyla konuşuyor. Ürünler gösterildikten sonra kullanıcı şunu yazdı:
"{user_message}"

Mevcut kategoriler: {categories_str}

Kullanıcının niyetini belirle ve JSON formatında yanıt ver:

1. Eğer kullanıcı mevcut ürünler hakkında soru soruyorsa (fiyat, özellik, karşılaştırma vb.):
   {{"intent": "question", "category": null}}

2. Eğer kullanıcı farklı bir ürün/kategori aramak istiyorsa:
   {{"intent": "new_search", "category": "kategori adı"}}
   
   ÖRNEK: 
   - "duş bataryasına da bakalım" → {{"intent": "new_search", "category": "duş bataryası"}}
   - "lavabo armatürü istiyorum" → {{"intent": "new_search", "category": "lavabo armatürü"}}
   - "başka ürünlere bakmak istiyorum" → {{"intent": "new_search", "category": null}}

3. Eğer kullanıcı sohbeti tamamen sıfırlamak istiyorsa:
   {{"intent": "reset", "category": null}}

Sadece JSON döndür, başka bir şey yazma."""

        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                max_tokens=100,
                temperature=0.3
            )
            
            result = json.loads(response.choices[0].message.content)
            intent = result.get("intent", "question")
            category = result.get("category")
            
            # Normalize category if provided
            if category:
                category = category.lower().strip()
                # Try to match with available categories
                for available_cat in available_categories:
                    if category in available_cat.lower() or available_cat.lower() in category:
                        category = available_cat
                        break
            
            print(f"[LLMAgent] Intent classified: {intent}, category: {category}")
            
            return {
                "intent": intent,
                "category": category,
                "confidence": 0.9
            }
            
        except Exception as e:
            print(f"[LLMAgent] Intent classification error: {e}")
            # Default to question if classification fails
            return {
                "intent": "question",
                "category": None,
                "confidence": 0.5
            }
