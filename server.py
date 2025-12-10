import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from shopify_agent_v3 import ShopifyAgentV3

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Initialize Agent
# Ensure you have the JSON file in the same directory
PRODUCTS_FILE = "products_shopify.json"
API_KEY = os.getenv("OPENAI_API_KEY")

if not API_KEY:
    print("WARNING: OPENAI_API_KEY not found in environment variables.")

try:
    agent = ShopifyAgentV3(PRODUCTS_FILE, openai_api_key=API_KEY)
    print("Agent initialized successfully.")
except Exception as e:
    print(f"Error initializing agent: {e}")
    agent = None

@app.route('/chat', methods=['POST'])
def chat():
    global agent
    data = request.json
    user_message = data.get('message', '')
    
    if not user_message:
        return jsonify({"error": "No message provided"}), 400
        
    try:
        # process_message now returns a dict with rich data
        response_data = agent.process_message(user_message)
        
        # Ensure we return all necessary fields for the UI
        return jsonify({
            "response": response_data.get("text", ""),
            "products": response_data.get("products", []),
            "options": response_data.get("options", []),
            "input_mode": response_data.get("input_mode", "text"),
            "sender": "agent",
            "timestamp": "now"
        })
    except Exception as e:
        print(f"Error processing message: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/reset', methods=['POST'])
def reset():
    global agent
    try:
        # Re-initialize to reset state
        agent = ShopifyAgentV3(PRODUCTS_FILE, openai_api_key=API_KEY)
        return jsonify({"message": "Agent session reset."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/categories', methods=['GET'])
def get_categories():
    """Return unique categories from products for dynamic UI rendering"""
    try:
        import json
        with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        products = data.get('products', [])
        
        # Extract unique categories with counts and first image
        from collections import Counter
        categories_counter = Counter()
        category_images = {}
        
        for product in products:
            cat = product.get('attributes', {}).get('category', '')
            if cat and cat.lower() not in ['genel', 'belirsiz', '']:
                cat_lower = cat.lower()
                categories_counter[cat_lower] += 1
                # Store first product image for this category
                if cat_lower not in category_images and product.get('image_url'):
                    category_images[cat_lower] = product.get('image_url')
        
        # Sort by popularity
        sorted_cats = sorted(categories_counter.items(), key=lambda x: x[1], reverse=True)
        
        categories = []
        for idx, (cat, count) in enumerate(sorted_cats[:50]):  # Show all categories (up to 50)
            categories.append({
                'id': cat,
                'name': cat,
                'label': cat.title(),
                'value': cat,
                'badge': 'En Popüler' if idx == 0 else None,
                'image': category_images.get(cat)
            })
        
        return jsonify({"categories": categories})
    except Exception as e:
        print(f"Error getting categories: {e}")
        return jsonify({"categories": []})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
