"""
Walmart Business Analysis
==========================
Business Objective:
    Identify the best-value product categories on Walmart by computing:

    1. COUNT   — Total number of products scraped per category
    2. AVERAGE — Average price and average rating per category
    3. SUM     — Total reviews (social proof) per category
    4. RANKING — Categories ranked by average rating (best value score)
    5. TOP 3   — Highest-rated in-stock product per category

"""

import pymongo
from datetime import datetime, timezone

# Configurations

MONGO_URI  = "mongodb+srv://sonalkolhe2317:Sonal2026@cluster0.musoe0d.mongodb.net/?appName=Cluster0"
DB_NAME    = "walmart_db"
COLLECTION = "products"

client     = pymongo.MongoClient(MONGO_URI)
collection = client[DB_NAME][COLLECTION]

#  Category Summary (COUNT + AVG + SUM) 

print("=" * 65)
print("  WALMART PRODUCT ANALYSIS — BUSINESS REPORT")
print(f"  Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
print("=" * 65)

pipeline_summary = [
    {
        "$match": {
            "price_usd": {"$gt": 0},
            "rating":    {"$ne": None}
        }
    },
    {
        "$group": {
            "_id":            "$category",
            "product_count":  {"$sum": 1},
            "avg_price":      {"$avg": "$price_usd"},
            "min_price":      {"$min": "$price_usd"},
            "max_price":      {"$max": "$price_usd"},
            "avg_rating":     {"$avg": "$rating"},
            "total_reviews":  {"$sum": "$reviews"},
            "in_stock_count": {"$sum": {"$cond": ["$in_stock", 1, 0]}},
        }
    },
    {
        "$addFields": {
            # Value Score = rating weighted by review volume (log scale)
            "value_score": {
                "$round": [
                    {
                        "$multiply": [
                            "$avg_rating",
                            {"$divide": ["$total_reviews", 10000]}
                        ]
                    }, 2
                ]
            }
        }
    },
    {"$sort": {"avg_rating": -1}}   
]

results = list(collection.aggregate(pipeline_summary))

print("\n📊 SECTION 1 — Category Ranking by Average Rating\n")
print(f"{'Rank':<5} {'Category':<25} {'#Products':<10} {'Avg Price':<12} "
      f"{'Avg Rating':<12} {'Total Reviews':<15} {'In Stock'}")
print("-" * 90)

for rank, row in enumerate(results, start=1):
    print(
        f"{rank:<5} "
        f"{row['_id']:<25} "
        f"{row['product_count']:<10} "
        f"${row['avg_price']:<11.2f} "
        f"{row['avg_rating']:<12.2f} "
        f"{row['total_reviews']:<15,} "
        f"{row['in_stock_count']}"
    )

# Price Range Analysis (SUM / distribution) 

pipeline_price_bands = [
    {
        "$bucket": {
            "groupBy": "$price_usd",
            "boundaries": [0, 25, 50, 100, 200, 500, 99999],
            "default": "Other",
            "output": {
                "count":      {"$sum": 1},
                "avg_rating": {"$avg": "$rating"},
            }
        }
    }
]

price_bands = list(collection.aggregate(pipeline_price_bands))
labels = ["$0–$25", "$25–$50", "$50–$100", "$100–$200", "$200–$500", "$500+"]

print("\n\n📊 SECTION 2 — Product Count by Price Band\n")
print(f"{'Price Band':<15} {'# Products':<12} {'Avg Rating'}")
print("-" * 40)

for i, band in enumerate(price_bands):
    label = labels[i] if i < len(labels) else str(band["_id"])
    rating_str = f"{band['avg_rating']:.2f}" if band.get("avg_rating") else "N/A"
    print(f"{label:<15} {band['count']:<12} {rating_str}")

# Top 3 Products Per Category (RANKING within category) 

print("\n\n📊 SECTION 3 — Top 3 Highest-Rated Products Per Category\n")

categories = collection.distinct("category")

for cat in sorted(categories):
    top_products = list(
        collection.find(
            {"category": cat, "rating": {"$ne": None}, "in_stock": True},
            {"name": 1, "price_usd": 1, "rating": 1, "reviews": 1, "seller": 1}
        )
        .sort([("rating", -1), ("reviews", -1)])
        .limit(3)
    )

    print(f"  🏷  {cat.upper()}")
    for i, p in enumerate(top_products, 1):
        name = (p["name"][:55] + "…") if len(p["name"]) > 55 else p["name"]
        print(f"    {i}. {name}")
        print(f"       ⭐ {p['rating']}  |  ${p['price_usd']:.2f}  "
              f"|  {p['reviews']:,} reviews  |  {p['seller']}")
    print()

# Overall Stats

total_docs      = collection.count_documents({})
in_stock_total  = collection.count_documents({"in_stock": True})
free_ship_total = collection.count_documents({"free_ship": True})

pipeline_totals = [
    {"$group": {
        "_id":           None,
        "total_reviews": {"$sum": "$reviews"},
        "avg_price":     {"$avg": "$price_usd"},
        "avg_rating":    {"$avg": "$rating"},
    }}
]
totals = list(collection.aggregate(pipeline_totals))
t = totals[0] if totals else {}

print("=" * 65)
print("  OVERALL SUMMARY")
print("=" * 65)
print(f"  Total products scraped : {total_docs:,}")
print(f"  In stock               : {in_stock_total:,}")
print(f"  Free shipping          : {free_ship_total:,}")
if t:
    print(f"  Avg price (all)        : ${t['avg_price']:.2f}")
    print(f"  Avg rating (all)       : {t['avg_rating']:.2f} / 5")
    print(f"  Total reviews (sum)    : {t['total_reviews']:,}")
print("=" * 65)

# Saving report summary back to MongoDB

report_collection = client[DB_NAME]["analysis_report"]
report_collection.drop()

report = {
    "generated_at":    datetime.now(timezone.utc),
    "total_products":  total_docs,
    "in_stock":        in_stock_total,
    "free_shipping":   free_ship_total,
    "category_summary": [
        {
            "rank":          i + 1,
            "category":      r["_id"],
            "product_count": r["product_count"],
            "avg_price":     round(r["avg_price"], 2),
            "avg_rating":    round(r["avg_rating"], 2),
            "total_reviews": r["total_reviews"],
            "in_stock":      r["in_stock_count"],
        }
        for i, r in enumerate(results)
    ]
}

report_collection.insert_one(report)
print("\n✅ Analysis report saved to MongoDB collection: 'analysis_report'")
print("   You can view it in MongoDB Atlas under your cluster.\n")
