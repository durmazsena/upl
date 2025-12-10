const API_URL = import.meta.env.VITE_API_URL || "https://web-production-a434.up.railway.app";

export class Agent {
    constructor() {
        this.history = [];
        this.categories = [];
    }

    getInitialGreeting() {
        // We can fetch this from the backend too, but for speed we keep it static or fetch on init
        return {
            id: 'init',
            text: "Merhabalar, sizin için en doğru ve kaliteli ürünleri bulmanıza yardımcı olmak için buradayım. Size nasıl yardımcı olabilirim?",
            sender: 'agent',
            timestamp: new Date(),
        };
    }

    async getCategories() {
        try {
            const response = await fetch(`${API_URL}/categories`);
            if (!response.ok) {
                throw new Error(`API Error: ${response.statusText}`);
            }
            const data = await response.json();
            this.categories = data.categories || [];
            return this.categories.map((cat, idx) => ({
                id: cat.id || cat.name || idx,
                label: cat.label || cat.name || cat,
                value: cat.value || cat.id || cat.name,
                badge: cat.badge || null,
                image: cat.image || null,
            }));
        } catch (error) {
            console.error("Error fetching categories:", error);
            // Fallback categories
            return [
                { id: 'snowboard', label: 'Snowboard' },
                { id: 'accessories', label: 'Aksesuarlar' },
                { id: 'giftcard', label: 'Hediye Kartı' },
            ];
        }
    }

    async processMessage(message) {
        try {
            const response = await fetch(`${API_URL}/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message }),
            });

            if (!response.ok) {
                throw new Error(`API Error: ${response.statusText}`);
            }

            const data = await response.json();

            // The backend currently returns a text response.
            // If the text contains product recommendations, we might want to parse them or 
            // update the backend to return structured data.
            // For now, we display the text.

            return {
                id: Date.now().toString(),
                text: data.response,
                sender: 'agent',
                timestamp: new Date(),
                products: data.products || [],
                options: data.options || [],
                input_mode: data.input_mode || 'text'
            };

        } catch (error) {
            console.error("Error processing message:", error);
            return {
                id: Date.now().toString(),
                text: "Üzgünüm, bir bağlantı hatası oluştu. Lütfen sunucunun çalıştığından emin olun.",
                sender: 'agent',
                timestamp: new Date(),
                isError: true
            };
        }
    }

    async reset() {
        try {
            await fetch(`${API_URL}/reset`, { method: 'POST' });
        } catch (e) {
            console.error("Reset error", e);
        }
    }
}

export const agent = new Agent();

