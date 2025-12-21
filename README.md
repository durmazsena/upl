# UPL - Akıllı Ürün Öneri Sistemi

LLM tabanlı, sektör-agnostik bir e-ticaret satış asistanı. Kullanıcının doğal dilde yazdığı isteklerden ürün özelliklerini çıkarır, ürün kataloğu ile akıllı eşleştirme yapar ve satış odaklı yanıtlarla ürün önerir.

## Proje Nedir?

Bu proje, kullanıcıların doğal dilde yazdığı ürün isteklerini anlayan ve uygun ürünleri öneren bir AI asistanıdır. Backend'de Python/Flask ve OpenAI API kullanılır, frontend'de React/Vite ile modern bir web arayüzü sunulur.

**Örnek kullanım:**
> "mısır için herbisit arıyorum, yabancı ot ilacı lazım"

Asistan bu mesajdan kategori, kullanım alanı ve özel istekleri çıkarır ve uygun ürünleri önerir.

## Proje Yapısı

```
upl/
├── server.py                 # Flask backend server
├── shopify_agent_v3.py       # Ana agent sınıfı
├── tools.py                  # LLM tool agent
├── requirements.txt          # Python bağımlılıkları
├── products_tarim.json       # Tarım ürünleri kataloğu (aktif)
├── products_ayakkabi.json    # Ayakkabı ürünleri kataloğu
├── products_makyaj.json      # Makyaj ürünleri kataloğu
├── products_shopify.json     # Shopify ürünleri kataloğu
├── convert_excel_to_json.py # Excel'den JSON'a dönüştürme
├── Procfile                  # Deployment config
├── nixpacks.toml            # Deployment config
├── start.sh                  # Hızlı başlatma script'i
└── web-interface/           # React frontend
    └── src/
        ├── components/      # React bileşenleri
        └── lib/            # Frontend client
```

## Teknoloji Stack

- **Backend:** Python 3.9+, Flask, OpenAI API
- **Frontend:** React, Vite, TailwindCSS, Framer Motion
- **Deployment:** Heroku/Railway ready (Procfile, nixpacks.toml)

## Kurulum

### 1. Backend Kurulumu

```bash
# Proje dizinine git
cd upl

# Virtual environment oluştur
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Bağımlılıkları yükle
pip install -r requirements.txt
```

### 2. Environment Variables

Proje kök dizininde `.env` dosyası oluştur:

```bash
touch .env
```

`.env` içine OpenAI API anahtarını ekle:

```env
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://api.openai.com/v1  # Opsiyonel
OPENAI_MODEL=gpt-4o-mini  # Opsiyonel
```

### 3. Ürün Kataloğu

`server.py` dosyasında varsayılan olarak `products_tarim.json` kullanılır. Farklı bir katalog için `PRODUCTS_FILE` değişkenini güncelleyin:

```python
PRODUCTS_FILE = "products_tarim.json"  # veya diğer JSON dosyaları
```

### 4. Frontend Kurulumu

```bash
cd web-interface
npm install
```

## Çalıştırma

### Hızlı Başlatma (Otomatik)

```bash
chmod +x start.sh
./start.sh
```

Bu script hem backend'i (port 5001) hem frontend'i (port 5173) başlatır.

### Manuel Başlatma

**Backend:**
```bash
source venv/bin/activate
python server.py
```
Backend `http://127.0.0.1:5001` üzerinde çalışır.

**Frontend** (yeni terminal):
```bash
cd web-interface
npm run dev
```
Frontend `http://localhost:5173` üzerinde çalışır.

Tarayıcıdan `http://localhost:5173` adresini açın.

## API Endpoints

- `POST /chat` - Kullanıcı mesajını işler ve yanıt döner
- `POST /reset` - Agent session'ını sıfırlar
- `GET /categories` - Mevcut kategorileri listeler

## Deployment

### Heroku

```bash
heroku create
heroku config:set OPENAI_API_KEY=sk-...
git push heroku main
```

### Railway

- Repo'yu Railway'e bağla
- Environment variables'ı ayarla (`OPENAI_API_KEY`)
- Otomatik deploy edilir

## Veri Formatı

Ürün JSON dosyaları şu formatta olmalıdır:

```json
{
  "products": [
    {
      "id": "unique-id",
      "title": "Ürün Başlığı",
      "description": "Ürün açıklaması",
      "price": 99.99,
      "url": "https://...",
      "image_url": "https://...",
      "attributes": {
        "category": "kategori",
        "color": "renk",
        "brand": "marka"
      }
    }
  ]
}
```

## Sorun Giderme

**Backend başlamıyor:**
- `.env` dosyasının var olduğundan ve `OPENAI_API_KEY`'in doğru ayarlandığından emin ol
- Python versiyonunun 3.9+ olduğunu kontrol et

**Frontend backend'e bağlanamıyor:**
- Backend'in çalıştığını kontrol et (`http://127.0.0.1:5001`)
- `web-interface/src/lib/agent.js` içindeki `API_URL`'in doğru olduğundan emin ol

## Lisans

Bu repo kişisel / özel kullanım amaçlıdır.
