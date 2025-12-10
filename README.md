# Shopify Agent V3 – Akıllı E‑Ticaret Satış Asistanı

Bu repo, **LLM tabanlı**, **sektör‑agnostik** bir e‑ticaret satış asistanı içerir.  
Amaç, kullanıcının doğal dilde yazdığı isteklerden ürün özelliklerini (kategori, stil, renk, bütçe, marka, özel istekler vb.) çıkarmak, önem derecelerini analiz etmek, ürün kataloğu ile akıllı eşleştirme yapmak ve **kısa, satış odaklı yanıtlarla** ürün önermek.

> Örnek:  
> “lavabo bataryası siyah klasik marka fark etmez fiyat da fark etmez sağlam ve dayanıklı olsun”

Asistan, bu cümleden **kategori**, **stil**, **renk**, **bütçe**, **marka tercihi** ve **“sağlam ve dayanıklı”** gibi özel istekleri çıkarır, önem dereceleri ile birlikte bir profil oluşturur ve buna göre ürünleri skorlama yapar.

---

## İçindekiler

- Özellikler
- Mimari Genel Bakış
- Backend Kurulum (Flask + OpenAI)
- Frontend Kurulum (React + Vite)
- Ortam Değişkenleri
- Çalıştırma
- Konuşma Akışı (Strict 5-Step Flow)
- Özellik Çıkarımı ve Önem Analizi
- Matching Engine ve Skrolama
- Strateji Danışmanı
- Yanıt Üretici (Response Generator)
- Frontend: Ürün Kartları ve Modal
- Loglama ve Debug
- Test Senaryoları
- Gelecek Geliştirmeler
- Lisans

---

## Özellikler

- **Çoklu bilgi çıkarımı**: Tek bir kullanıcı mesajından birden fazla özellik (kategori, stil, renk, bütçe, marka, özel istekler vb.) çıkarır.
- **Önem (importance) analizi**:
  - 0.0–1.0 arası önem skoru.
  - “yeter ki sağlam ve dayanıklı olsun” → `ozel_ozellikler` için 0.9–1.0
  - “fark etmez / önemli değil” → ilgili özellik için 0.1 ve **hesaplamada devre dışı**.
- **Konuşma bağlamı koruma**:
  - Daha önce verilen özellikler (**özellikle yüksek önemliler**) korunur.
  - LLM yanlışlıkla “belirsiz” çıkarsa, mevcut yüksek önem değerleri ezilmez.
- **Sektör‑agnostik kategori ve title eşleştirme**:
  - `lavabo bataryası`, `duş bataryası`, `küvet bataryası` gibi kompozit ifadeleri dinamik olarak anlar.
  - Mevcut ürün kategorilerinden (`lavabo`, `batarya`, `dus_seti`, `ayna` vb.) otomatik çıkarım yapar.
  - Başlık (title) benzerliğini **yumuşak bonus** olarak kullanır, ama skorun tamamını domine etmez.
- **“Fark etmez” yönetimi**:
  - “fark etmez / belirsiz / önemli değil / bilmiyorum” → `fark_etmez` olarak normalize edilir.
  - Profilde tutulur ama **benzerlik skoruna dahil edilmez**.
- **Ek soru (clarifying question) aklı**:
  - Eksik kritik özellikler için soru sorar (ör. stil, renk, bütçe, marka).
  - Aynı soruyu tekrar tekrar sormaz.
  - Kullanıcının cevabını LLM ile yorumlayarak profili günceller (özellikle “klasik olsa daha iyi olur” gibi ince yanıtlar).
  - Ek sorulardan sonra **tüm kataloğu tekrar taramaz**, ilk eşleşmeden gelen **top 10 aday** üzerinden yeniden skorlar.
- **Strateji tabanlı sunum**:
  - `perfect_match`, `near_perfect`, `price_flexibility`, `feature_compromise`, `multiple_alternatives`, `partial_match_high_relevance`, `low_match_alternatives`.
  - Her strateji için skor ve gap (mismatch) bilgisi.
- **Kısa, kart uyumlu yanıtlar**:
  - Backend yanıtları **2–3 cümlelik kısa tanıtım metni** üretir.
  - Ürün detayları frontend ürün kartlarında gösterilir.
- **Modern frontend**:
  - React + Vite + TailwindCSS
  - Ürün kartları ve detay modal (Framer Motion ve ikonlarla).

---

## Mimari Genel Bakış

Proje iki ana parçadan oluşur:

- **Backend (Python + Flask)**
  - Dosya(lar): `server.py`, `shopify_agent_v3.py`
- **Frontend (React + Vite)**
  - Klasör: `web-interface/`

Ana bileşenler:

- `ConversationalExtractor`: LLM ile özellik çıkarımı (çoklu özellik, önem, negatif ifadeler).
- `AdvancedImportanceAnalyzer`: Önem skorlarını bağlamsal olarak ayarlar.
- `MatchingEngine`: Ürün – kullanıcı profili eşleştirmesi ve skor hesaplama.
- `StrategyAdvisor`: Skora ve mismatch’lere göre satış stratejisi seçer.
- `ResponseGenerator`: Kısa, satış odaklı, ürün tanıtım mesajı üretir.
- `ShopifyAgentV3`: Konuşma akışını yöneten ana orchestrator sınıfı.
- Frontend: `ChatInterface.jsx`, `ProductCard.jsx`, `ProductModal.jsx`.

---

## Backend Kurulum (Flask + OpenAI)

### 1. Python ortamı

Python 3.9+ önerilir.

```bash
cd shopify_agent_v3_final

python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 2. OpenAI API key

`.env.example` dosyasında örnek yapı var. Gerçek `.env` **repoda yok** ve `.gitignore` ile korunuyor.

`.env` dosyası oluştur:

```bash
cp .env.example .env
```

`.env` içine kendi anahtarını ekle:

```env
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4.1
```

> Not: Bu değerler sadece örnektir; kendi hesabına göre güncelle.

### 3. Flask server’ı çalıştır

```bash
python server.py
```

Varsayılan olarak `http://127.0.0.1:5000` üzerinde çalışır.

---

## Frontend Kurulum (React + Vite)

```bash
cd web-interface
npm install
npm run dev
```

Dev server genelde `http://127.0.0.1:5173` üzerinde çalışır.

`web-interface/src/lib/agent.js` içinde backend URL’ini gerektiğinde güncelleyebilirsin:

```js
const API_URL = 'http://127.0.0.1:5000/chat';
```

---

## Ortam Değişkenleri

Backend `.env` için tipik değişkenler:

- `OPENAI_API_KEY` – zorunlu
- `OPENAI_BASE_URL` – opsiyonel (varsayılan OpenAI endpoint)
- `OPENAI_MODEL` – kullanılacak LLM modeli (`gpt-4.1` gibi)
- (Opsiyonel) log seviyeleri, vs.

`.env` **GitHub’a push edilmez**:

- `.gitignore` içinde `.env` ignore edilir.
- Repoda sadece `.env.example` vardır.

---

## Çalıştırma

1. **Backend**:

```bash
cd shopify_agent_v3_final
source venv/bin/activate
python server.py
```

2. **Frontend**:

```bash
cd web-interface
npm run dev
```

3. Tarayıcıdan frontend URL’ini aç (ör: `http://localhost:5173`).

---

## Konuşma Akışı (Strict 5-Step Flow)

`ShopifyAgentV3.process_message`:

1. **Mesajı conversation history’ye ekler.**
2. **LLM ile çoklu özellik çıkarımı**:
   - `ConversationalExtractor.extract_all_features`
   - Mevcut profili prompt’a ekler ve “mevcut değerleri koru” kuralını vurgular.
3. **Profili günceller**:
   - TR → EN feature mapping (`stil` → `style`, `renk` → `color`, `marka` → `brand`, `butce` → `butce_max`).
   - “belirsiz / fark etmez” değerleri `fark_etmez` olarak normalize edilir.
   - Yüksek importance’lı mevcut değerler, düşük importance’lı belirsiz çıkarlara karşı korunur.
4. **Eksik kritik özellikleri kontrol eder** (`category`, `style`, `color`, `butce_max`, `brand`):
   - Eksik varsa uygun soruyu sorar.
   - Eğer kullanıcı daha önce “fark etmez” dediyse veya LLM “fark_etmez” çıkardıysa, bu alan **dolu sayılır**, tekrar sorulmaz.
   - Soru sorulduğunda `last_matched_products` temizlenir → frontend ürün kartı göstermez.
5. **Bütün kritik bilgiler tamamlandığında** matching yapılır ve strateji belirlenir.

Ek adımlar:

- Ek sorulardan sonra, ilk match’in top‑N (N=10) adayları cache’lenir ve sonraki rematch’ler bu 10 ürün üzerinden yapılır.
- Kullanıcının ek soruya cevabı (ör. “klasik olsa daha iyi”) LLM tarafından değerlendirilir ve acceptance/ret tercihine göre profil güncellenir.

---

## Özellik Çıkarımı ve Önem Analizi

### ConversationalExtractor

- Giren: kullanıcı mesajı + sector context + son birkaç mesaj + current profile özeti.
- Çıkan (örnek):

```json
{
  "category": {"value": "lavabo", "confidence": 0.95, "importance": 1.0},
  "stil": {"value": "klasik", "confidence": 0.9, "importance": 0.95},
  "renk": {"value": "siyah", "confidence": 0.9, "importance": 0.9},
  "butce_max": {"value": "fark_etmez", "confidence": 0.8, "importance": 0.1},
  "marka": {"value": "fark_etmez", "confidence": 0.8, "importance": 0.1},
  "ozel_ozellikler": {"value": ["sağlam", "dayanıklı"], "confidence": 0.95, "importance": 0.95},
  "exclusions": ["duş", "evye", "kuvet"],
  "important_keywords": ["lavabo", "bataryası", "siyah", "klasik", "sağlam", "dayanıklı"],
  "reasoning": "LLM'in açıklaması..."
}
```

Önem kuralları:

- “kesinlikle / mutlaka / şart / yeter ki” → 0.9–1.0
- “olsun / istiyorum / önemli” → 0.7–0.9
- “olabilir / sorun olmaz” → 0.4–0.6
- “fark etmez / önemli değil / bilmiyorum / belirsiz” → normalize edilip max 0.15

**Fark etmez tipleri**:

- `belirsiz`, `fark etmez`, `onemsiz`, `bilmiyorum`, vs. → `fark_etmez` + importance max 0.15
- Skorlama hesaplamasına dahil edilmez (**ama profil’de durur**).

---

## Matching Engine ve Skrolama

`MatchingEngine`:

- `match_products(user_profile, conversation_history)`:
  - Kategori ve exclusions’a göre aday havuzunu oluşturur.
  - Yalnızca **exclusions** için hard filter uygular; diğer her şey soft scoring ile gelir.
  - Kullanıcı mesajından **önemli anahtar kelimeleri** ve **mevcut kategori isimlerini** dinamik olarak çıkarır.
- `match_products_from_candidates(user_profile, conversation_history, candidates)`:
  - Ek sorulardan sonraki rematch için sadece verilen `candidates` (top‑10) üzerinden skor hesaplar.

Skor bileşenleri:

1. **Özellik skoru (feature_score)**:
   - Sadece importance ≥ 0.3 olan özellikler dahil.
   - Değerleri `fark_etmez` / `belirsiz` olanlar tamamen atlanır.
   - Normal eşleşmelerde:
     - Tam eşleşme: 1.0
     - Sayısal (bütçe vs.) için oran bazlı.
     - `ozel_ozellikler` için title + description içinde keyword taraması.

2. **Title bonus (düşürülmüş ve sınırlandırılmış)**:
   - Önemli kelime title’da → +0.08
   - Kategori kelimesi title’da → +0.05
   - Exclusion’dan gelen ama title’da olumlu görülen keyword → +0.05
   - Tüm önemli kelimeler title’da → +0.1
   - Toplam title bonus max 0.2 ve **feature_score’u 0.99’un üstüne taşıyamaz**.

Böylece sadece başlık benzerliğinden ötürü “perfect match” çıkması engellenir; **özellik uyumu ana belirleyici** olur.

---

## Strateji Danışmanı

`StrategyAdvisor.determine_strategy(match_results, user_profile)`:

- `PERFECT_MATCH` (≥ 0.90) durumu:
  - Önce style/color/category gibi **kritik özelliklerde yüksek önemli mismatch** var mı bakar.
  - Varsa `feature_compromise` stratejisine döner.
  - Yoksa `perfect_match` + tek ürün döner.
- `GOOD_MATCH` (≥ 0.70):
  - Fiyat mismatch’leri → `price_flexibility`
  - Diğer kritik mismatch’ler → `feature_compromise`
  - Hiç kritik mismatch yok → `near_perfect`
- `ACCEPTABLE_MATCH` (≥ 0.50):
  - `multiple_alternatives` (en iyi 3 ürün)
- Daha düşük:
  - Eğer kategori+renk önemli ve uyumlu → `partial_match_high_relevance` (en iyi 3 ürün)
  - Aksi → `low_match_alternatives`

Tüm strateji sonuçlarında `score` alanı bulunur.

---

## Yanıt Üretici (Response Generator)

`ResponseGenerator.generate_response(strategy_result, user_profile)`:

- LLM’e şu bilgiler verilir:
  - Seçilen strateji
  - Ürün(ler)in başlık, fiyat, açıklama, attribute’ları, URL, görsel URL’si
  - Kullanıcı profilindeki istekler (value + importance)
  - Mismatch listesi (nerelerde fark var?)
  - Kullanıcının **orijinal kategori isteği** (ör. “duş bataryası”, “lavabo bataryası”).

Kurallar:

- **Sadece 2–3 cümlelik kısa giriş** üretir.
- Ürün kartı detaylarını **yazmaz** (bunu frontend gösterir).
- Kullanıcının istediği özellikleri **övgüyle vurgular**.
- Eksik veya farklı olan özellikleri **dürüst ama satış odaklı** anlatır:
  - Örnek: “Siz klasik bir stil istemiştiniz; bu ürün modern tasarımlı ama mat siyah kaplamasıyla oldukça şık ve güncel bir görünüm sunuyor.”

Çoklu ürün durumda:

- Her ürün için ayrı ayrı analiz yapması istenir.
- “İlk ürün siyah, diğer ikisi beyaz” gibi durumlarda her ürün için doğru renk/stil bilgisiyle konuşması prompt’ta özellikle vurgulanmıştır.

---

## Frontend: Ürün Kartları ve Modal

### `ChatInterface.jsx`

- Kullanıcı mesajlarını ve asistan yanıtlarını gösterir.
- Backend’den gelen:
  - `message` (asistanın metinsel cevabı)
  - `products` (ürün listesi)
- Clarifying question durumunda backend `last_matched_products`’u temizlediğinden, frontend **sadece soruyu gösterir, kart göstermez**.

### `ProductCard.jsx`

- Ürün kartları:
  - Başlık
  - Fiyat
  - Marka (attribute’lardan)
  - Renk
  - “İncele” butonu
- `İncele`:
  - Eskiden `alert(JSON.stringify(...))` idi.
  - Şimdi `ProductModal`’ı açacak şekilde güncellendi.

### `ProductModal.jsx`

- Yeni modal bileşeni:
  - Görsel (`image_url`)
  - Başlık, fiyat
  - **Tam açıklama** (`description` – backend artık truncate etmiyor)
  - Tüm attribute’lar grid halinde
  - “Ürün Sayfasına Git” butonu (`url` varsa)
  - Kapat butonu
- Framer Motion ile yumuşak animasyonlar içerir.

---

## Loglama ve Debug

Backend tarafında ayrıntılı loglar vardır:

- `[Coklu Cikarim]` – çıkarılan özellik sayısı ve adları.
- `[LLM Reasoning]` – LLM’in iç açıklaması.
- `[Feature Debug]` – her özellik için confidence, value ve importance.
- `[Eksik Kontrol]` – eksik özellikler ve `fark_etmez` nedeniyle dolu sayılanlar.
- `[Strict Flow]` – strict akıştaki adımlar, skorlar, ek sorular.
- `[MatchingEngine]` – önemli kelimeler, kategoriler, exclusions, aday sayıları.
- `[Match Debug]` – her ürün için feature_score, title_bonus ve final_score.
- `[Profil Guncelleme]` / `[Profil Koruma]` – profilin güncellenmesi veya korunması.
- `[Negatif Deger]` – “fark etmez / belirsiz” normalizasyonu.

Bu logları kullanarak:

- Neden belirli bir ürünün önerildiğini,
- Neden belirli soruların sorulduğunu,
- Neden “perfect match” olup olmadığını

kolayca izleyebilirsin.

---

## Test Senaryoları

Projede çeşitli test ve debug script’leri bulunuyor:

- `test_agent_v3.py` – ajan davranışını senaryolarla test eder.
- `test_llm_scenarios.py` – farklı kullanıcı cümleleriyle LLM çıkarımını test eder.
- `test_strict_flow.py` – strict 5-step flow üzerindeki akışı test eder.
- `debug_multi_feature.py` – çoklu özellik çıkarımı debugging’i için.
- `demo_interactive.py` – terminal üzerinden interaktif denemeler için (gerekirse).

---

## Gelecek Geliştirmeler

- Daha fazla sektör için örnek ürün setleri (mobilya, giyim, elektronik vb.).
- Kullanıcının cevaplarını **LLM ile doğrudan acceptance / rejection sınıflandırması** (şu anda rule + LLM hibrit).
- Öğrenme modülü (conversion loglarından ağırlıkları dinamik ayarlama).
- Çoklu dil desteği (şu an Türkçe odaklı; prompt’lar buna göre yazıldı).

---

## Lisans

Bu repo şu an için kişisel / özel kullanım amaçlıdır.  
Lisans koşulları ihtiyaçlara göre güncellenebilir.

---

