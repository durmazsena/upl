"""
Shopify Akilli Urun Eslestirme Agent i - V3 (Simplified)
Kart tabanlı dinamik akış ile ürün öneri sistemi.
"""

import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from openai import OpenAI
from dotenv import load_dotenv
from tools import LLMToolAgent

load_dotenv()


# ============================================================================
# VERI YAPILARI
# ============================================================================

@dataclass
class SectorProfile:
    """Sektor profili bilgilerini tutar."""
    sector_name: str
    primary_category_feature: str
    key_attributes: List[Dict[str, str]]
    agent_persona: Dict[str, str]
    question_prompts: Dict[str, str] = None
    system_prompt_examples: List[str] = None
    exclusions_examples: Dict[str, List[str]] = None


@dataclass
class Product:
    """Urun bilgilerini tutar."""
    id: str
    title: str
    description: str
    price: float
    url: str
    image_url: Optional[str]
    attributes: Dict[str, Any]

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "price": self.price,
            "url": self.url,
            "image_url": self.image_url,
            "attributes": self.attributes
        }


@dataclass
class UserProfileFeature:
    """Kullanici profilindeki bir ozellik."""
    value: Any
    importance: float  # 0.0 - 1.0
    source: str  # "user", "inferred", "ai_analyzed", "revised"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class UserProfile:
    """Kullanicinin ideal urun profili."""
    features: Dict[str, UserProfileFeature] = field(default_factory=dict)
    exclusions: List[str] = field(default_factory=list)
    language: str = "tr"
    
    def add_feature(self, name: str, value: Any, importance: float, source: str = "user"):
        """Profile yeni ozellik ekler."""
        self.features[name] = UserProfileFeature(
            value=value,
            importance=importance,
            source=source
        )
    
    def to_dict(self) -> Dict:
        """Profili dictionary formatina cevirir."""
        return {
            "features": {
                name: {
                    "value": feat.value,
                    "importance": feat.importance,
                    "source": feat.source,
                    "timestamp": feat.timestamp
                }
                for name, feat in self.features.items()
            },
            "exclusions": self.exclusions
        }


# ============================================================================
# DINAMIK AKIS MOTORU
# ============================================================================
from collections import Counter

class DynamicFlowEngine:
    """
    7-Step Dynamic Conversation Flow Engine.
    
    Flow:
    1. Show all product categories
    2. User selects category → Filter products
    3. Extract available features from filtered products
    4. Ask questions in order: Color → Brand → Style → Material → Price
    5. User answers (or says "fark etmez" for low importance)
    6. Filter products with each answer
    7. Show final products with sales strategy
    """
    
    # Ordered feature list - questions asked in this order
    FEATURE_ORDER = [
        {"key": "style", "tr": "Kullanım Alanı", "question": "Hangi kullanım alanı/bitki için arıyorsunuz?"},
        {"key": "brand", "tr": "Marka", "question": "Hangi markayı tercih edersiniz?"},
        {"key": "color", "tr": "Renk", "question": "Hangi renk tercih edersiniz?"},
        {"key": "material", "tr": "Malzeme", "question": "Hangi malzeme tercih edersiniz?"},
        {"key": "price_range", "tr": "Fiyat Aralığı", "question": "Fiyat aralığınız nedir?"},
    ]
    
    # "Doesn't matter" keywords
    INDIFFERENT_KEYWORDS = ["fark etmez", "farketmez", "önemli değil", "hepsi olur", "herhangi"]
    
    # Minimum questions before showing results
    MIN_QUESTIONS_BEFORE_FINALIZE = 3
    
    # Common colors to extract from product titles
    COMMON_COLORS = [
        'beyaz', 'siyah', 'krom', 'mat siyah', 'mat beyaz', 'gri', 'manyetik gri',
        'altın', 'fırçalanmış altın', 'bakır', 'gümüş', 'gümüş fırtına', 'bronz',
        'antrasit', 'bej', 'krem', 'kahverengi', 'lacivert', 'mavi', 'yeşil',
        'bordo', 'pembe', 'turuncu', 'sarı', 'mor', 'vizon', 'parlak', 'mat'
    ]
    
    # Common styles to extract from product titles
    COMMON_STYLES = [
        'modern', 'klasik', 'retro', 'vintage', 'minimalist', 'rustik',
        'endüstriyel', 'skandinav', 'lüks', 'premium', 'standart', 'geometrik',
        'kare', 'yuvarlak', 'oval', 'eğimli', 'düz', 'tam', 'yarım'
    ]
    
    def __init__(self, products: List[Product], sector_profile=None, llm_client=None):
        self.all_products = products
        self.products = products
        self.sector_profile = sector_profile
        self.llm_client = llm_client
        self.llm_agent = LLMToolAgent(llm_client) if llm_client else None
        
        # Flow State
        self.current_step = "init"
        self.selections = {}
        self.filtered_products = products
        self.current_feature_index = 0
        self.questions_asked = 0
        
        # Chat History - for follow-up questions
        self.conversation_history = []  # List of {"role": "user/assistant", "content": "..."}
        self.shown_products = []  # Products that were shown to user
        self.last_strategy = None  # Last used strategy
        self.search_history = []  # List of previous searches [{selections, products, strategy}]
        
    def reset(self):
        """Resets the flow completely (new session)."""
        self.current_step = "init"
        self.selections = {}
        self.filtered_products = self.all_products
        self.current_feature_index = 0
        self.questions_asked = 0
        self.conversation_history = []
        self.shown_products = []
        self.last_strategy = None
        self.search_history = []
    
    def start_new_search(self):
        """Starts a new search while preserving conversation history.
        
        Saves the current search to history and resets flow state,
        but keeps conversation_history and search_history intact.
        """
        # Save current search to history if there are shown products
        if self.shown_products:
            self.search_history.append({
                "selections": dict(self.selections),
                "products": [p.to_dict() if hasattr(p, 'to_dict') else p for p in self.shown_products],
                "strategy": self.last_strategy
            })
            print(f"[DynamicFlow] Saved search to history. Total searches: {len(self.search_history)}")
        
        # Add to conversation history
        selection_summary = ", ".join([f"{k}: {v['value']}" for k, v in self.selections.items() if v.get('value')])
        self.conversation_history.append({
            "role": "assistant",
            "content": f"\u00d6nceki arama: {selection_summary}. Yeni \u00fcr\u00fcn aramas\u0131 ba\u015flat\u0131l\u0131yor."
        })
        
        # Reset flow state but keep history
        self.current_step = "init"
        self.selections = {}
        self.filtered_products = self.all_products
        self.current_feature_index = 0
        self.questions_asked = 0
        self.shown_products = []
        self.last_strategy = None
        
        print(f"[DynamicFlow] Starting new search. Conversation history: {len(self.conversation_history)} messages")
        
        return self._get_category_selection()
    
    def _get_category_selection(self):
        """Returns category selection options without resetting history."""
        
        # Aggregate unique categories from products
        categories = Counter()
        for p in self.all_products:
            cat = p.attributes.get('category')
            if cat and cat.lower() not in ['genel', 'belirsiz', '']:
                categories[cat.lower()] += 1
        
        if not categories:
            return {
                "type": "error",
                "text": "Üzgünüm, ürün kategorisi bulunamadı."
            }
        
        # Sort by popularity
        sorted_cats = sorted(categories.items(), key=lambda x: x[1], reverse=True)
        
        # Build category-to-image mapping
        category_images = {}
        for p in self.all_products:
            cat = p.attributes.get('category', '').lower()
            if cat and cat not in category_images and p.image_url:
                category_images[cat] = p.image_url
        
        options = []
        for i, (cat, count) in enumerate(sorted_cats[:50]):  # Show all categories (up to 50)
            options.append({
                "id": cat,
                "label": cat.title(),
                "value": cat,
                "badge": "En Popüler" if i == 0 else None,
                "image": category_images.get(cat)
            })
        
        self.current_step = "init"
        
        # Build message based on search history
        if self.search_history:
            message = "Harika! Başka hangi kategoriye bakmak istersiniz?"
        else:
            message = "Merhaba! Size en uygun ürünü bulmak için önce hangi kategoriyle ilgilendiğinizi seçer misiniz?"
        
        return {
            "type": "question",
            "step_id": "category",
            "text": message,
            "input_mode": "card-select",
            "options": options
        }
    
    def _get_smart_category_selection(self, relevant_categories: List[str]):
        """Returns category selection options filtered to specific categories."""
        
        # Set step to awaiting_smart_category so we can handle questions
        self.current_step = "awaiting_smart_category"
        self._smart_category_options = [cat.lower() for cat in relevant_categories]
        
        # Build category-to-image mapping
        category_images = {}
        for p in self.all_products:
            cat = p.attributes.get('category', '').lower()
            if cat and cat not in category_images and p.image_url:
                category_images[cat] = p.image_url
        
        options = []
        for cat in relevant_categories:
            cat_lower = cat.lower()
            options.append({
                "id": cat_lower,
                "label": cat.title(),
                "value": cat_lower,
                "badge": "Önerilen",
                "image": category_images.get(cat_lower)
            })
        
        return {
            "type": "question",
            "step_id": "category",
            "text": f"Bu kullanım alanı için {len(relevant_categories)} farklı kategori buldum. Hangisiyle ilgileniyorsunuz?",
            "input_mode": "card-select",
            "options": options
        }
    
    def _answer_category_question(self, question: str, categories: List[str]) -> str:
        """Uses LLM to answer questions about category options."""
        
        # Build category descriptions
        category_info = []
        for cat in categories:
            cat_products = [p for p in self.filtered_products if p.attributes.get('category', '').lower() == cat.lower()]
            category_info.append(f"- {cat.title()}: {len(cat_products)} ürün")
        
        prompt = f"""Sen bir tarım ürünleri uzmanısın. Kullanıcı aşağıdaki kategoriler arasında seçim yapacak ve soru sordu.

Mevcut kategoriler:
{chr(10).join(category_info)}

Kullanıcının sorusu: "{question}"

Bu kategoriler hakkında kısa ve yardımcı bir cevap ver:
- Herbisitler: Yabancı ot kontrolü için kullanılır
- Fungisitler: Mantar hastalıklarına karşı koruma sağlar  
- İnsektisitler-Akarisitler: Böcek ve akar zararlılarına karşı etkilidir
- Fumigantlar: Toprak dezenfeksiyonu için kullanılır
- Bitki Gelişim Düzenleyiciler: Bitki büyümesini optimize eder
- Yayıcı Yapıştırıcılar: İlaçların etkinliğini artırır

2-3 cümle ile hangisinin hangi durumda tercih edilmesi gerektiğini açıkla. Türkçe yanıt ver."""

        try:
            response = self.llm_agent.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"[DynamicFlow] Category question error: {e}")
            return "Her kategori farklı bir ihtiyaca yöneliktir. Herbisitler yabancı otlar için, fungisitler mantarlar için, insektisitler ise böcekler için kullanılır."
    
    def _build_smart_category_options(self, categories: List[str]) -> List[Dict]:
        """Builds category options for smart selection."""
        category_images = {}
        for p in self.all_products:
            cat = p.attributes.get('category', '').lower()
            if cat and cat not in category_images and p.image_url:
                category_images[cat] = p.image_url
        
        options = []
        for cat in categories:
            cat_lower = cat.lower()
            options.append({
                "id": cat_lower,
                "label": cat.title(),
                "value": cat_lower,
                "badge": "Önerilen",
                "image": category_images.get(cat_lower)
            })
        return options
    
    def _build_question_response(self, answer: str, current_options: List[str]) -> Dict[str, Any]:
        """Builds a response for a question that keeps the current step context.
        
        This allows the user to get an answer but continue where they left off.
        """
        
        # Build options with images
        if self.current_step == "awaiting_smart_category":
            options = self._build_smart_category_options(current_options)
            follow_up = f"\n\n📋 {len(current_options)} kategori seçeneğiniz var. Hangisini tercih edersiniz?"
            step_id = "category"
        elif self.current_step == "init" or not self.selections:
            # Category selection
            category_images = {}
            for p in self.all_products:
                cat = p.attributes.get('category', '').lower()
                if cat and cat not in category_images and p.image_url:
                    category_images[cat] = p.image_url
            
            options = []
            for cat in current_options[:10]:
                cat_lower = cat.lower()
                options.append({
                    "id": cat_lower,
                    "label": cat.title(),
                    "value": cat_lower,
                    "image": category_images.get(cat_lower)
                })
            follow_up = "\n\n📋 Hangi kategoriyle devam etmek istersiniz?"
            step_id = "category"
        else:
            # Feature selection (color, brand, style, etc.)
            current_feature = self._get_current_asking_feature()
            step_id = current_feature["key"] if current_feature else "feature"
            
            options = []
            for v in current_options[:10]:
                options.append({
                    "id": v,
                    "label": v.title(),
                    "value": v
                })
            options.append({
                "id": "fark_etmez",
                "label": "Fark Etmez",
                "value": "fark etmez"
            })
            follow_up = "\n\n📋 Seçiminizi yapabilir misiniz?"
        
        return {
            "type": "question_response",
            "step_id": step_id,
            "text": answer + follow_up,
            "input_mode": "card-select",
            "options": options
        }
        
    def get_initial_step(self):
        """Step 1: Returns category selection options (full reset)."""
        self.reset()
        return self._get_category_selection()
    
    def process_selection(self, step_id: str, value: str) -> Dict[str, Any]:
        """Processes a user selection and returns the next step."""
        
        # SPECIAL HANDLING: additional_input step
        if step_id == "additional_input":
            self.selections[step_id] = {
                "value": value.strip() if value.strip() else None,
                "importance": 0.6 if value.strip() else 0.0
            }
            print(f"[DynamicFlow] Additional input received: '{value}'")
            
            if value.strip():
                self._apply_llm_scoring(value)
            
            return self._finalize_with_strategy()
        
        # Check if user said "doesn't matter"
        is_indifferent = any(kw in value.lower() for kw in self.INDIFFERENT_KEYWORDS)
        
        # Store selection with importance
        importance = 0.2 if is_indifferent else 0.8
        self.selections[step_id] = {
            "value": value if not is_indifferent else None,
            "importance": importance
        }
        
        print(f"[DynamicFlow] Selection: {step_id} = {value} (importance: {importance})")
        
        # Category selection triggers filtering
        if step_id == "category":
            self.current_step = "category_selected"
            if not is_indifferent:
                self.filtered_products = self._filter_by_category(value)
            print(f"[DynamicFlow] Filtered to {len(self.filtered_products)} products in category '{value}'")
        else:
            self.current_step = "asking_features"
            if not is_indifferent:
                self.filtered_products = self._filter_products()
            print(f"[DynamicFlow] After {step_id} filter: {len(self.filtered_products)} products")
        
        self.questions_asked += 1
        
        # Check if we should show results early
        should_finalize = (
            (len(self.filtered_products) <= 1) or
            (len(self.filtered_products) <= 3 and self.questions_asked >= self.MIN_QUESTIONS_BEFORE_FINALIZE)
        )
        
        if should_finalize:
            if "additional_input" not in self.selections:
                self.current_step = "asking_additional"
                return {
                    "type": "question",
                    "step_id": "additional_input",
                    "text": "Ürünle ilgili eklemek istediğiniz başka bir özellik veya tercih var mı? (Örn: kolay temizlenebilir, su tasarruflu vb.)",
                    "input_mode": "text",
                    "options": None
                }
            print(f"[DynamicFlow] Finalizing: {len(self.filtered_products)} products, {self.questions_asked} questions asked")
            return self._finalize_with_strategy()
        
        return self._get_next_feature_question()
    
    def process_selection_from_message(self, message: str) -> Dict[str, Any]:
        """Infers the current step and processes the message as a selection.
        
        Smart flow:
        - If user selects from card → direct processing (no LLM)
        - If user types free text at category step → LLM entity extraction
        - Extracted entities are auto-applied, missing ones are asked via cards
        """
        
        # Add user message to conversation history
        self.conversation_history.append({"role": "user", "content": message})
        
        # Handle follow-up questions after products are shown
        if self.current_step == "awaiting_followup":
            return self._handle_followup_question(message)
        
        # Handle additional_input step BEFORE intent detection
        # This ensures "yok" and similar responses are processed correctly
        if self.current_step == "asking_additional":
            print(f"[DynamicFlow] Processing additional_input: '{message}'")
            return self.process_selection("additional_input", message)
        
        # ═══════════════════════════════════════════════════════════════════
        # UNIVERSAL DYNAMIC INTENT DETECTION
        # This runs BEFORE entity extraction to catch questions at ANY point
        # ═══════════════════════════════════════════════════════════════════
        
        message_lower = message.lower().strip()
        
        # Get available categories for context
        available_categories = list(set(
            p.attributes.get('category', '').lower() 
            for p in self.all_products 
            if p.attributes.get('category')
        ))
        
        # Get current available options based on step
        current_options = []
        if self.current_step == "awaiting_smart_category":
            current_options = getattr(self, '_smart_category_options', [])
        elif self.current_step == "init" or not self.selections:
            current_options = available_categories
        else:
            # Get options from current feature being asked
            current_feature = self._get_current_asking_feature()
            if current_feature:
                current_options = self._extract_feature_values(current_feature["key"])
        
        # Quick check: Is this a direct selection from available options?
        is_direct_selection = message_lower in [opt.lower() for opt in current_options]
        
        # If NOT a direct selection, use dynamic intent detection
        if not is_direct_selection and self.llm_agent:
            print(f"[DynamicFlow] Running dynamic intent detection for: '{message}'")
            
            # Build context for LLM
            intent_context = {
                "current_step": self.current_step,
                "available_categories": available_categories,
                "available_options": current_options,
                "filtered_products": self.filtered_products[:5],
                "selections": self.selections
            }
            
            # Detect intent
            intent_result = self.llm_agent.detect_message_intent(message, intent_context)
            intent = intent_result.get("intent", "selection")
            
            print(f"[DynamicFlow] Intent detected: {intent}")
            
            # Handle based on intent
            if intent == "question":
                answer = intent_result.get("answer", "")
                if answer:
                    # Add to conversation history
                    self.conversation_history.append({"role": "assistant", "content": answer})
                    
                    # Return the answer but keep current step context
                    return self._build_question_response(answer, current_options)
            
            elif intent == "reset":
                return self.get_initial_step()
            
            elif intent == "new_search":
                category = intent_result.get("category")
                return self.start_new_search() if not category else self.process_selection("category", category)
            
            elif intent == "search":
                # This is a product search request - continue with entity extraction
                print(f"[DynamicFlow] Search intent detected, continuing to entity extraction")
                # Don't return, let it fall through to entity extraction below
                pass
            
            elif intent == "selection":
                selected_value = intent_result.get("selected_value")
                if selected_value:
                    # LLM determined this is a selection - process it
                    message = selected_value  # Use the extracted value
                    message_lower = selected_value.lower().strip()
        
        # ═══════════════════════════════════════════════════════════════════
        # END DYNAMIC INTENT DETECTION - Continue with normal flow
        # ═══════════════════════════════════════════════════════════════════
        
        # Handle smart category selection (direct category selection)
        if self.current_step == "awaiting_smart_category":
            smart_options = getattr(self, '_smart_category_options', [])
            if message_lower in smart_options:
                print(f"[DynamicFlow] Smart category selected: '{message}'")
                return self.process_selection("category", message)
        
        # SMART DETECTION: At category step, check if message is a valid category or free text
        if self.current_step == "init" or not self.selections:
            message_lower = message.lower().strip()
            
            # Get available categories
            available_categories = list(set(
                p.attributes.get('category', '').lower() 
                for p in self.all_products 
                if p.attributes.get('category')
            ))
            
            # Check if message is an exact category match (card selection)
            is_exact_category = message_lower in available_categories
            
            if is_exact_category:
                # Card selection - direct processing
                print(f"[DynamicFlow] Card selection detected: '{message}'")
                return self.process_selection("category", message)
            
            # Free text detected - use LLM to extract entities
            if self.llm_agent:
                print(f"[DynamicFlow] Free text detected, using LLM extraction: '{message}'")
                
                # Get available styles for LLM context
                available_styles = self._get_all_available_styles()
                
                # Extract entities using LLM
                extracted = self.llm_agent.extract_entities_from_text(
                    text=message,
                    available_categories=available_categories,
                    available_styles=available_styles
                )
                
                # Apply extracted category if found
                if extracted.get("category"):
                    self.selections["category"] = {
                        "value": extracted["category"],
                        "importance": 0.8
                    }
                    self.filtered_products = self._filter_by_category(extracted["category"])
                    self.current_step = "category_selected"
                    print(f"[DynamicFlow] Auto-applied category: {extracted['category']}, {len(self.filtered_products)} products")
                
                # Apply extracted style if found (before category is determined)
                if extracted.get("style") and not extracted.get("category"):
                    # First, filter ALL products by style to find matching ones
                    style_value = extracted["style"].lower()
                    style_filtered = []
                    for p in self.all_products:
                        style_attr = p.attributes.get('style', '').lower()
                        kullanim = p.attributes.get('kullanim_alani', '').lower()
                        if style_value in style_attr or style_value.replace('kullanim:', '') in kullanim:
                            style_filtered.append(p)
                    
                    if style_filtered:
                        self.filtered_products = style_filtered
                        print(f"[DynamicFlow] Style filtered to {len(style_filtered)} products")
                        
                        # Check categories of filtered products
                        categories = set(p.attributes.get('category', '').lower() for p in style_filtered if p.attributes.get('category'))
                        
                        if len(categories) == 1:
                            # All same category - auto apply and continue
                            single_category = list(categories)[0]
                            self.selections["category"] = {"value": single_category, "importance": 0.8}
                            self.selections["style"] = {"value": extracted["style"], "importance": 0.8}
                            self.current_step = "category_selected"
                            self.current_feature_index = 1  # Skip style question
                            print(f"[DynamicFlow] All products in same category '{single_category}', auto-applied")
                            
                            # If few products, go to finalize
                            if len(self.filtered_products) <= 5:
                                return self._finalize_with_strategy()
                            return self._get_next_feature_question()
                        else:
                            # Different categories - show only relevant categories
                            self.selections["style"] = {"value": extracted["style"], "importance": 0.8}
                            print(f"[DynamicFlow] Multiple categories found: {categories}, asking user")
                            return self._get_smart_category_selection(list(categories))
                    else:
                        # No products match style, ask for category
                        print(f"[DynamicFlow] No products match style '{style_value}'")
                        return self._get_category_selection()
                
                # Apply style if category was already set
                elif extracted.get("style") and extracted.get("category"):
                    self.selections["style"] = {
                        "value": extracted["style"],
                        "importance": 0.8
                    }
                    self.filtered_products = self._filter_products()
                    self.current_feature_index = 1
                    print(f"[DynamicFlow] Auto-applied style: {extracted['style']}, {len(self.filtered_products)} products")
                
                # Apply extracted brand if found
                if extracted.get("brand"):
                    self.selections["brand"] = {
                        "value": extracted["brand"],
                        "importance": 0.8
                    }
                    self.filtered_products = self._filter_products()
                    print(f"[DynamicFlow] Auto-applied brand: {extracted['brand']}")
                
                # Store additional query for later scoring
                if extracted.get("additional_query"):
                    self.selections["_additional_query"] = {
                        "value": extracted["additional_query"],
                        "importance": 0.5
                    }
                
                # Determine next question based on what's missing
                missing = extracted.get("missing_features", [])
                
                # If category is missing, ask for it
                if "category" in missing and not extracted.get("category"):
                    return self._get_category_selection()
                
                # If we have category, continue with next features
                self.questions_asked = len(extracted.get("extracted_features", []))
                
                # If enough info extracted and few products, go to finalize
                if len(self.filtered_products) <= 3 and self.questions_asked >= 2:
                    return self._finalize_with_strategy()
                
                # Otherwise, ask next missing feature
                return self._get_next_feature_question()
            else:
                # No LLM available, treat as category selection
                return self.process_selection("category", message)
        
        if self.current_step == "asking_additional":
            return self.process_selection("additional_input", message)
        
        current_feature = self._get_current_asking_feature()
        
        if current_feature:
            self.current_feature_index += 1
            return self.process_selection(current_feature["key"], message)
        
        if "additional_input" not in self.selections:
            self.current_step = "asking_additional"
            return {
                "type": "question",
                "step_id": "additional_input",
                "text": "Ürünle ilgili eklemek istediğiniz başka bir özellik veya tercih var mı?",
                "input_mode": "text",
                "options": None
            }
        
        return self._finalize_with_strategy()
    
    def _handle_followup_question(self, question: str) -> Dict[str, Any]:
        """Handles follow-up questions after products are shown using LLM intent classification."""
        
        print(f"[DynamicFlow] Handling follow-up question: '{question}'")
        
        # Get available categories for intent classification
        available_categories = list(set(
            p.attributes.get('category', '').lower() 
            for p in self.all_products 
            if p.attributes.get('category')
        ))
        
        # Use LLM to classify user intent
        if self.llm_agent:
            intent_result = self.llm_agent.classify_intent(question, available_categories)
            intent = intent_result.get("intent", "question")
            extracted_category = intent_result.get("category")
            
            print(f"[DynamicFlow] Intent: {intent}, Category: {extracted_category}")
            
            # Handle based on intent
            if intent == "reset":
                return self.get_initial_step()
            
            elif intent == "new_search":
                # Save current search to history
                if self.shown_products:
                    self.search_history.append({
                        "selections": dict(self.selections),
                        "products": [p.to_dict() if hasattr(p, 'to_dict') else p for p in self.shown_products],
                        "strategy": self.last_strategy
                    })
                    print(f"[DynamicFlow] Saved search to history. Total: {len(self.search_history)}")
                
                # Add to conversation history
                selection_summary = ", ".join([f"{k}: {v['value']}" for k, v in self.selections.items() if v.get('value')])
                self.conversation_history.append({
                    "role": "assistant",
                    "content": f"Önceki arama: {selection_summary}. Yeni arama başlatılıyor."
                })
                
                # Reset flow state but keep history
                self.current_step = "init"
                self.selections = {}
                self.filtered_products = self.all_products
                self.current_feature_index = 0
                self.questions_asked = 0
                self.shown_products = []
                self.last_strategy = None
                
                # If category was extracted, auto-select it
                if extracted_category:
                    print(f"[DynamicFlow] Auto-selecting category: {extracted_category}")
                    return self.process_selection("category", extracted_category)
                else:
                    # Show category selection
                    return self._get_category_selection()
            
            else:  # intent == "question"
                # Answer the follow-up question about current products
                answer = self.llm_agent.answer_followup(
                    question=question,
                    selections=self.selections,
                    products=self.shown_products,
                    conversation_history=self.conversation_history
                )
        else:
            answer = "Üzgünüm, şu anda sorunuzu yanıtlayamıyorum."
        
        # Add assistant response to history
        self.conversation_history.append({"role": "assistant", "content": answer})
        
        # Add follow-up prompt
        followup_prompt = "\n\n💬 Başka bir sorunuz var mı?"
        
        return {
            "type": "followup_response",
            "text": answer + followup_prompt,
            "products": [p.to_dict() for p in self.shown_products],  # Keep showing same products
            "strategy": self.last_strategy,
            "options": [],
            "awaiting_followup": True
        }
    
    def _apply_llm_scoring(self, additional_input: str) -> None:
        """Keyword-based scoring for additional user preferences."""
        if not additional_input or not additional_input.strip():
            return
        
        stopwords = [
            "olsun", "olmali", "olsa", "ve", "ile", "icin", "için", "gibi", 
            "bir", "bu", "su", "şu", "de", "da", "var", "yok", "istiyorum"
        ]
        
        raw_keywords = additional_input.lower().replace(",", " ").replace(".", " ").split()
        keywords = [kw.strip() for kw in raw_keywords if kw.strip() not in stopwords and len(kw.strip()) > 2]
        
        print(f"[DynamicFlow] LLM Scoring - Keywords extracted: {keywords}")
        
        if not keywords:
            print("[DynamicFlow] No valid keywords found for scoring")
            return
        
        self.product_scores = {}
        
        for product in self.filtered_products:
            score = 0.0
            product_text = (product.title + " " + (product.description or "")).lower()
            
            matches = []
            for keyword in keywords:
                if keyword in product_text:
                    score += 0.15
                    matches.append(keyword)
            
            score = min(score, 0.6)
            
            self.product_scores[product.id] = {
                "base_score": 0.5,
                "keyword_bonus": score,
                "total_score": 0.5 + score,
                "matched_keywords": matches
            }
            
            if matches:
                print(f"[DynamicFlow] Product '{product.title[:40]}...' matched keywords: {matches}, score: {0.5 + score:.2f}")
        
        self.filtered_products = sorted(
            self.filtered_products,
            key=lambda p: self.product_scores.get(p.id, {}).get("total_score", 0.5),
            reverse=True
        )
        
        print(f"[DynamicFlow] Products re-sorted by LLM scores")
    
    def _filter_by_category(self, category: str) -> List[Product]:
        """Filters products by category."""
        category_lower = category.lower()
        return [
            p for p in self.all_products
            if p.attributes.get('category', '').lower() == category_lower
        ]
    
    def _filter_products(self) -> List[Product]:
        """Applies all current selections to filter products."""
        filtered = self.filtered_products
        
        for step_id, selection in self.selections.items():
            if selection["value"] is None:
                continue
                
            value = selection["value"].lower()
            
            if step_id == "category":
                filtered = [p for p in filtered if p.attributes.get('category', '').lower() == value]
            elif step_id == "color":
                new_filtered = []
                for p in filtered:
                    attr_color = p.attributes.get('color', '').lower()
                    title_lower = p.title.lower()
                    # Also check tags for color
                    tags = p.attributes.get('tags', [])
                    tag_colors = [t[5:].strip().lower() for t in tags if isinstance(t, str) and t.lower().startswith('renk:')]
                    if value in attr_color or value in title_lower or value in tag_colors:
                        new_filtered.append(p)
                filtered = new_filtered if new_filtered else filtered
            elif step_id == "brand":
                filtered = [p for p in filtered if value in p.attributes.get('brand', '').lower()]
            elif step_id == "style":
                new_filtered = []
                for p in filtered:
                    attr_style = p.attributes.get('style', '').lower()
                    title_lower = p.title.lower()
                    desc_lower = p.description.lower() if p.description else ''
                    if value in attr_style or value in title_lower or value in desc_lower:
                        new_filtered.append(p)
                filtered = new_filtered if new_filtered else filtered
            elif step_id == "material":
                new_filtered = []
                for p in filtered:
                    title_lower = p.title.lower()
                    desc_lower = p.description.lower() if p.description else ''
                    if value in desc_lower or value in title_lower:
                        new_filtered.append(p)
                filtered = new_filtered if new_filtered else filtered
            elif step_id == "price_range":
                filtered = self._filter_by_price_range(filtered, value)
        
        print(f"[DynamicFlow] Filter result: {len(filtered)} products remaining")
        
        return filtered if filtered else self.filtered_products
    
    def _filter_by_price_range(self, products: List[Product], range_str: str) -> List[Product]:
        """Filters products by price range."""
        try:
            if "-" in range_str:
                parts = range_str.replace("₺", "").replace("TL", "").split("-")
                min_price = float(parts[0].strip())
                max_price = float(parts[1].strip())
                return [p for p in products if min_price <= p.price <= max_price]
        except:
            pass
        return products
    
    def _get_current_asking_feature(self) -> Optional[Dict]:
        """Gets the feature currently being asked about."""
        if self.current_feature_index < len(self.FEATURE_ORDER):
            return self.FEATURE_ORDER[self.current_feature_index]
        return None
    
    def _get_all_available_styles(self) -> List[str]:
        """Gets all available style/usage area values from products."""
        styles = set()
        for p in self.all_products:
            style = p.attributes.get('style', '')
            if style and style.lower() not in ['belirsiz', 'standart', '']:
                styles.add(style)
            # Also extract from kullanim_alani if present
            kullanim = p.attributes.get('kullanim_alani', '')
            if kullanim:
                for k in kullanim.split(','):
                    k = k.strip()
                    if k:
                        styles.add(f"kullanim:{k}")
        return list(styles)[:30]
    
    def _extract_feature_values(self, feature_key: str) -> List[str]:
        """Extracts unique values for a feature from filtered products."""
        values = set()
        
        for p in self.filtered_products:
            title_lower = p.title.lower()
            desc_lower = p.description.lower() if p.description else ''
            
            if feature_key == "color":
                val = p.attributes.get('color', '')
                if val and val.lower() not in ['belirsiz', 'genel', '']:
                    values.add(val)
                else:
                    # Check tags for 'renk:xxx' pattern
                    tags = p.attributes.get('tags', [])
                    found_in_tags = False
                    for tag in tags:
                        if isinstance(tag, str) and tag.lower().startswith('renk:'):
                            color_val = tag[5:].strip()
                            if color_val:
                                values.add(color_val.title())
                                found_in_tags = True
                                break
                    
                    if not found_in_tags:
                        for color in self.COMMON_COLORS:
                            if color in title_lower:
                                values.add(color.title())
                                break
                            
            elif feature_key == "brand":
                val = p.attributes.get('brand', '')
                if val and val.lower() not in ['belirsiz', 'genel', '']:
                    values.add(val)
                    
            elif feature_key == "style":
                val = p.attributes.get('style', '')
                # Skip if style contains 'renk:' (it's actually a color, not style)
                if val and val.lower() not in ['belirsiz', 'standart', ''] and not val.lower().startswith('renk:'):
                    values.add(val)
                else:
                    for style in self.COMMON_STYLES:
                        if style in title_lower or style in desc_lower:
                            values.add(style.title())
                            break
                            
            elif feature_key == "material":
                material_keywords = ['paslanmaz', 'pirinç', 'krom', 'seramik', 'cam', 
                                    'akrilik', 'metal', 'plastik', 'ahşap', 'mermer']
                for mat in material_keywords:
                    if mat in desc_lower or mat in title_lower:
                        values.add(mat.title())
                        
            elif feature_key == "price_range":
                price = p.price
                if price < 1000:
                    values.add("0-1000")
                elif price < 3000:
                    values.add("1000-3000")
                elif price < 5000:
                    values.add("3000-5000")
                elif price < 10000:
                    values.add("5000-10000")
                else:
                    values.add("10000+")
        
        print(f"[DynamicFlow] Extracted {len(values)} values for '{feature_key}': {list(values)[:5]}...")
        return sorted(list(values))[:10]
    
    def _get_feature_value_images(self, feature_key: str, values: List[str]) -> Dict[str, str]:
        """Gets a representative product image for each feature value."""
        value_images = {}
        values_lower = [v.lower() for v in values]
        
        for p in self.filtered_products:
            if not p.image_url:
                continue
                
            title_lower = p.title.lower()
            
            if feature_key == "color":
                for tag in p.attributes.get('tags', []):
                    if isinstance(tag, str) and tag.lower().startswith('renk:'):
                        color_val = tag[5:].strip().lower()
                        if color_val in values_lower and color_val not in value_images:
                            value_images[color_val] = p.image_url
                            
            elif feature_key == "brand":
                brand = p.attributes.get('brand', '').lower()
                if brand in values_lower and brand not in value_images:
                    value_images[brand] = p.image_url
                    
            elif feature_key == "style":
                style = p.attributes.get('style', '').lower()
                if style in values_lower and style not in value_images:
                    value_images[style] = p.image_url
                else:
                    for style in self.COMMON_STYLES:
                        if style in title_lower and style.lower() in values_lower and style.lower() not in value_images:
                            value_images[style.lower()] = p.image_url
                            break
                            
            elif feature_key == "price_range":
                price = p.price
                range_key = None
                if price < 1000:
                    range_key = "0-1000"
                elif price < 3000:
                    range_key = "1000-3000"
                elif price < 5000:
                    range_key = "3000-5000"
                elif price < 10000:
                    range_key = "5000-10000"
                else:
                    range_key = "10000+"
                if range_key and range_key in values_lower and range_key not in value_images:
                    value_images[range_key] = p.image_url
        
        return value_images
    
    def _get_next_feature_question(self) -> Dict[str, Any]:
        """Gets the next feature question based on available data."""
        
        while self.current_feature_index < len(self.FEATURE_ORDER):
            feature = self.FEATURE_ORDER[self.current_feature_index]
            feature_key = feature["key"]
            
            if feature_key in self.selections:
                self.current_feature_index += 1
                continue
            
            values = self._extract_feature_values(feature_key)
            
            if len(values) <= 1:
                self.current_feature_index += 1
                continue
            
            value_images = self._get_feature_value_images(feature_key, values)
            
            options = []
            for v in values:
                options.append({
                    "id": v, 
                    "label": v.title() if feature_key != "price_range" else f"{v} ₺", 
                    "value": v,
                    "image": value_images.get(v.lower())
                })
            options.append({
                "id": "fark_etmez",
                "label": "Fark Etmez",
                "value": "fark etmez",
                "badge": None,
                "image": None
            })
            
            return {
                "type": "question",
                "step_id": feature_key,
                "text": feature["question"],
                "input_mode": "card-select",
                "options": options
            }
        
        if "additional_input" not in self.selections:
            self.current_step = "asking_additional"
            return {
                "type": "question",
                "step_id": "additional_input",
                "text": "Ürünle ilgili eklemek istediğiniz başka bir özellik veya tercih var mı?",
                "input_mode": "text",
                "options": None
            }
        
        return self._finalize_with_strategy()
    
    def _finalize_with_strategy(self) -> Dict[str, Any]:
        """Finalizes the flow and returns products based on strategy class.
        
        Flow:
        1. LLM scores all products
        2. Strategy is selected based on score distribution
        3. Only products in the selected strategy class are returned
        4. If strategy class has > 5 products, only first 5 are shown
        """
        
        additional_input = self.selections.get("additional_input", {}).get("value", "")
        product_scores = []
        strategy = "alternatives"
        strategy_products = []
        
        # Use LLM Agent for scoring (even without additional input if we have enough products)
        use_llm_agent = (
            len(self.filtered_products) > 1 and 
            self.llm_agent is not None
        )
        
        if use_llm_agent:
            user_query = additional_input if additional_input else "kullanıcı tercihlerine göre değerlendir"
            print(f"[DynamicFlow] Using LLM Agent for {len(self.filtered_products)} products")
            
            # Run agent tools - get scores for all products
            agent_result = self.llm_agent.run_agent(
                user_input=user_query,
                products=self.filtered_products[:10],
                selections=self.selections
            )
            
            strategy = agent_result.get("strategy", "alternatives")
            product_scores = agent_result.get("product_scores", [])
            strategy_products = agent_result.get("strategy_products", [])
            
            print(f"[LLMAgent] Strategy selected: {strategy}")
            print(f"[LLMAgent] Products in strategy class: {len(strategy_products)}")
            
            # Get product IDs that belong to the selected strategy class
            strategy_product_ids = {sp["product_id"] for sp in strategy_products}
            
            # Filter products to ONLY include those in the strategy class
            if strategy_product_ids:
                strategy_filtered = [p for p in self.filtered_products if p.id in strategy_product_ids]
                # Sort by score (highest first)
                score_map = {ps["product_id"]: ps["score"] for ps in product_scores}
                strategy_filtered = sorted(
                    strategy_filtered,
                    key=lambda p: score_map.get(p.id, 0),
                    reverse=True
                )
                
                # Show exactly what's in the strategy class, max 5
                strategy_class_count = len(strategy_filtered)
                products_to_show = strategy_filtered[:5]  # Max 5 limit
                
                print(f"[DynamicFlow] Strategy '{strategy}' has {strategy_class_count} products, showing {len(products_to_show)}")
            else:
                # No products in any strategy class - show top scored ones
                score_map = {ps["product_id"]: ps["score"] for ps in product_scores}
                sorted_products = sorted(
                    self.filtered_products,
                    key=lambda p: score_map.get(p.id, 0),
                    reverse=True
                )
                products_to_show = sorted_products[:5]
                strategy = "alternatives"
                print(f"[DynamicFlow] No strategy class products, showing top {len(products_to_show)} alternatives")
            
            # Generate LLM response with strategy-aware message
            response_text = self.llm_agent.generate_response(
                strategy=strategy,
                products=products_to_show,
                selections=self.selections
            )
        else:
            # Fallback: No LLM, use simple scoring
            avg_score = 0.5
            if hasattr(self, 'product_scores') and self.product_scores:
                scores = [s.get("total_score", 0.5) for s in self.product_scores.values()]
                avg_score = sum(scores) / len(scores) if scores else 0.5
            
            # Determine strategy based on average score
            if avg_score >= 0.8:
                strategy = "perfect_match"
            elif avg_score >= 0.6:
                strategy = "good_match"
            else:
                strategy = "alternatives"
            
            print(f"[DynamicFlow] Fallback strategy: {strategy} (avg score: {avg_score:.2f})")
            
            # Max 5 products
            products_to_show = self.filtered_products[:5]
            
            # Build product scores for response
            for p in products_to_show:
                product_scores.append({
                    "product_id": p.id,
                    "product_title": p.title[:50],
                    "score": avg_score,
                    "reason": "fallback scoring"
                })
            
            # Generate simple response
            category_request = self.selections.get("category", {}).get("value", "ürün")
            
            if len(products_to_show) == 0:
                response_text = f"Maalesef '{category_request}' için uygun ürün bulamadık."
            elif len(products_to_show) == 1:
                response_text = f"Sizin için mükemmel bir {category_request} bulduk!"
            else:
                response_text = f"İşte sizin için seçtiğimiz {len(products_to_show)} {category_request}:"
        
        self.current_step = "awaiting_followup"
        
        # Save shown products and strategy for follow-up questions
        self.shown_products = products_to_show
        self.last_strategy = strategy
        
        # Add to conversation history
        selection_summary = ", ".join([f"{k}: {v['value']}" for k, v in self.selections.items() if v.get('value')])
        self.conversation_history.append({
            "role": "assistant",
            "content": f"Kullanıcı seçimleri: {selection_summary}. Gösterilen ürünler: {', '.join([p.title for p in products_to_show[:3]])}{'...' if len(products_to_show) > 3 else ''}"
        })
        
        # Add follow-up prompt to response
        followup_prompt = "\n\n💬 Ürünlerle ilgili sormak istediğiniz başka bir şey var mı?"
        
        # Return result with LLM scores included
        return {
            "type": "result",
            "text": response_text + followup_prompt,
            "products": [p.to_dict() for p in products_to_show],
            "strategy": strategy,
            "product_scores": product_scores,  # LLM scores returned
            "strategy_product_count": len(strategy_products),  # How many in strategy class
            "options": [],
            "awaiting_followup": True  # Signal to frontend
        }


# ============================================================================
# ANA AGENT
# ============================================================================

class ShopifyAgentV3:
    """Ana agent orkestratoru - Dinamik Kart Akışı."""
    
    def __init__(self, products_file: str, openai_api_key: Optional[str] = None):
        self.products_file = products_file
        self.api_key = openai_api_key
        
        self.products = []
        self.sector_profile = None
        self.flow_engine = None 
        
        self.load_data()
        
        self.llm_client = OpenAI(api_key=self.api_key) if self.api_key else OpenAI()
        
        # Initialize Flow Engine with LLM client
        self.flow_engine = DynamicFlowEngine(
            products=self.products,
            sector_profile=self.sector_profile,
            llm_client=self.llm_client
        )
        
        print("Agent initialized successfully.")

    def load_data(self):
        with open(self.products_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        self.sector_profile = SectorProfile(**data["sector_profile"])
        self.products = [Product(**p) for p in data["products"]]
        print(f"[MatchingEngine] Indexing {len(self.products)} products...")

    def process_message(self, message: str) -> Dict[str, Any]:
        """Processes the message using the Dynamic Flow Engine."""
        print(f"Processing message: {message}")
        
        if message == "RESET_FLOW" or message.lower() in ["yeni sohbet", "reset", "başa dön"]:
            return self.flow_engine.get_initial_step()
            
        next_step = self.flow_engine.process_selection_from_message(message)
        return next_step
