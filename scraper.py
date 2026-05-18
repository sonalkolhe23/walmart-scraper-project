"""
Walmart Product Scraper
========================
Scrapes Walmart product data via SerpApi and stores it in MongoDB Atlas.

Business Objective:
    Identify the best-value product categories on Walmart by analyzing:
    - Total product count per category
    - Average price per category
    - Average customer rating per category
    - Top-ranked products by rating within each category

"""

import time
import re
from datetime import datetime, timezone
import pymongo
import requests

# Configuration 

SERPAPI_KEY = "5df84360834da0e2a2732ce758e0dfdd63706132d7367cd71392611c34672760"  

MONGO_URI   = "mongodb+srv://sonalkolhe2317:Sonal2026@cluster0.musoe0d.mongodb.net/?appName=Cluster0"
DB_NAME     = "walmart_db"
COLLECTION  = "products"

# Categories to scrape 
QUERIES   = ["laptop", "headphones", "kitchen appliances", "running shoes", "toys"]
MAX_PAGES = 3      

SERPAPI_URL = "https://serpapi.com/search"

# MongoDB Setup
client     = pymongo.MongoClient(MONGO_URI)
db         = client[DB_NAME]
collection = db[COLLECTION]

collection.drop()
print("✅ MongoDB connected. Collection cleared for fresh run.\n")

def parse_price(raw):
    """Extract a float from a price value like '$29.99' or 29.99."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return round(float(raw), 2)
    match = re.search(r"[\d,]+\.?\d*", str(raw).replace(",", ""))
    return round(float(match.group()), 2) if match else None

total = 0

for query in QUERIES:
    print(f"🔍 Scraping category: '{query}'")

    for page in range(1, MAX_PAGES + 1):
        params = {
            "engine":   "walmart",
            "query":    query,
            "page":     page,
            "api_key":  SERPAPI_KEY,
            "no_cache": True,          
            "sort":     "best_seller",
        }

        try:
            response = requests.get(SERPAPI_URL, params=params, timeout=20)
            data     = response.json()
        except Exception as e:
            print(f"  ⚠ Request failed (page {page}): {e}")
            break

        if "error" in data:
            print(f"  ⚠ API error: {data['error']}")
            break

        items = data.get("organic_results", [])
        if not items:
            print(f"  [Done] No results on page {page}.")
            break

        documents = []
        for item in items:
            offer      = item.get("primary_offer", {})
            raw_price  = offer.get("offer_price") or item.get("price")
            clean_price = parse_price(raw_price)

            # Skipping products with no price (can't use in business analysis)
            if clean_price is None:
                continue

            rating  = item.get("rating")
            reviews = item.get("reviews", 0)

            doc = {                
                "item_id":    item.get("us_item_id", "N/A"),
                "name":       item.get("title", "N/A").strip(),
                "category":   query,

                # Pricing
                "price_usd":  clean_price,
                "min_price":  parse_price(offer.get("min_price")),

                #Quality signals
                "rating":     round(float(rating), 1) if rating else None,
                "reviews":    int(reviews) if reviews else 0,

                # Seller & availability
                "seller":     item.get("seller_name", "N/A"),
                "in_stock":   not item.get("out_of_stock", False),
                "sponsored":  item.get("sponsored", False),
                "free_ship":  item.get("free_shipping", False),

                # Links
                "url":        item.get("product_page_url", "N/A"),
                "thumbnail":  item.get("thumbnail", "N/A"),

                # Metadata
                "scraped_at": datetime.now(timezone.utc),
            }

            documents.append(doc)

        if documents:
            collection.insert_many(documents)
            total += len(documents)
            print(f"  ✅ Page {page}: inserted {len(documents)} products")

        # Polite delay between the pages
        time.sleep(2)

    print()

print(f"🎉 Scraping complete! {total} products saved to MongoDB.\n")
print("➡  Run  python analysis.py  to generate the business report.")