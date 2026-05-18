# Walmart Product Scraper & Analysis
**SRH University Hamburg — Data Management Final Project**
**Summer 2026**

---

## Business Objective

> **Which Walmart product categories offer the best value to consumers?**

This project scrapes live Walmart product data and answers this question using:
- **COUNT** — Number of products per category
- **AVERAGE** — Average price and rating per category
- **SUM** — Total customer reviews per category (social proof)
- **RANKING** — Categories ranked by average customer rating
- **TOP 3** — Best-rated in-stock products per category

---

## Tech Stack

| Component | Tool |
|---|---|
| Web Scraping | `requests` + SerpApi Walmart API |
| HTML Parsing | SerpApi returns structured JSON (no raw HTML needed) |
| Database | MongoDB Atlas |
| Language | Python 3.10+ |

---

## Project Structure

```
walmart_scraper/
├── scraper.py       # Scrapes Walmart via SerpApi → saves to MongoDB
├── analysis.py      # Runs aggregations → prints business report
├── requirements.txt # Python dependencies
├── README.md        # This file
└── prompts.txt      # AI tool prompts used during development
```

---

## Setup & Run Instructions

### Step 1 — Get a Free SerpApi Key
1. Go to https://serpapi.com/users/sign_up
2. Sign up (no credit card needed)
3. Copy your API key from the dashboard

### Step 2 — Get MongoDB Atlas URI
Use your existing connection string or:
1. Go to https://cloud.mongodb.com
2. Create a free cluster
3. Click "Connect" → "Drivers" → copy the URI

### Step 3 — Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Configure the Scraper
Open `scraper.py` and set your credentials at the top:
```python
SERPAPI_KEY = "your_serpapi_key_here"
MONGO_URI   = "your_mongodb_uri_here"
```

Do the same in `analysis.py` (same MONGO_URI).

### Step 5 — Run the Scraper
```bash
python scraper.py
```
This will scrape ~200 Walmart products across 5 categories and save them to MongoDB.

### Step 6 — Run the Analysis
```bash
python analysis.py
```
This will print the full business report and save a summary document to MongoDB.

---

## MongoDB Collections

| Collection | Contents |
| `products` | All scraped product documents (~200 records) |
| `analysis_report` | Aggregated business summary (1 document) |

### Sample Product Document
```json
{
  "item_id": "622343372",
  "name": "Keurig K-Express Coffee Maker, Black",
  "category": "kitchen appliances",
  "price_usd": 39.97,
  "rating": 4.3,
  "reviews": 23518,
  "seller": "Walmart.com",
  "in_stock": true,
  "free_ship": true,
  "url": "https://www.walmart.com/ip/...",
  "scraped_at": "2026-05-17T10:30:00Z"
}
```

---

## Data Source

- **Website:** https://www.walmart.com
- **Method:** SerpApi Walmart Search API (live data, `no_cache=True`)
- **Categories:** laptop, headphones, kitchen appliances, running shoes, toys
- **Pages per category:** 2 

---

## Key Findings (Example Output)

```
Rank  Category                 #Products  Avg Price    Avg Rating   Total Reviews
1     running shoes            38         $67.42       4.41         284,512
2     headphones               35         $89.15       4.38         198,330
3     kitchen appliances       40         $54.23       4.31         412,107
4     toys                     37         $29.88       4.28         95,441
5     laptop                   36         $548.72      4.19         67,203
```

---

## Notes

- The scraper uses `no_cache=True` to ensure all data is fetched live from Walmart at run time.
- Products with no price are excluded from analysis.
- The `scraped_at` field records the exact UTC timestamp of each scrape.
