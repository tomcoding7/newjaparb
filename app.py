from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import os
import sys
import asyncio
from typing import List, Dict, Any, Optional

# Ensure project root is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.config import Config
from scrapers.market_scrapers import YahooAuctionsScraper, MercariScraper
from scrapers.japan_client import normalize_title, normalize_condition
from processing.landed_cost import calculate_landed_cost, fetch_live_usd_jpy_rate
from processing.scoring import evaluate_deal
from scrapers.ebay_client import get_ebay_average_sold_price
from services.alert_bot import get_buyee_url

app = FastAPI(title="Japan Sourcing Arbitrage API")

# Enable CORS for local React development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TERMS_FILE = os.path.join(PROJECT_DIR, "search_terms.json")

class SearchTerm(BaseModel):
    english_label: str
    japanese_query: str
    buyee_url: Optional[str] = ""
    params: Optional[Dict[str, Any]] = {}

def load_terms() -> List[Dict[str, Any]]:
    if not os.path.exists(TERMS_FILE):
        return []
    try:
        with open(TERMS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading terms: {e}")
        return []

def save_terms(terms: List[Dict[str, Any]]):
    try:
        with open(TERMS_FILE, "w", encoding="utf-8") as f:
            json.dump(terms, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving terms: {e}")
        raise HTTPException(status_code=500, detail="Could not save terms file.")

@app.get("/api/terms")
def get_terms():
    return load_terms()

@app.post("/api/terms")
def add_or_update_term(term: SearchTerm):
    terms = load_terms()
    found = False
    for i, t in enumerate(terms):
        if t["english_label"].lower() == term.english_label.lower():
            terms[i] = term.model_dump()
            found = True
            break
    if not found:
        terms.append(term.model_dump())
    
    save_terms(terms)
    return {"status": "success", "terms_count": len(terms)}

@app.delete("/api/terms/{label}")
def delete_term(label: str):
    terms = load_terms()
    new_terms = [t for t in terms if t["english_label"].lower() != label.lower()]
    if len(new_terms) == len(terms):
        raise HTTPException(status_code=404, detail="Term not found")
    save_terms(new_terms)
    return {"status": "success", "terms_count": len(new_terms)}

@app.get("/api/rates")
def get_exchange_rate():
    try:
        rate = fetch_live_usd_jpy_rate()
        return {"usd_jpy": rate, "source": "exchangeratesapi"}
    except Exception as e:
        print(f"Failed to fetch exchange rate: {e}")
        return {"usd_jpy": 158.0, "source": "fallback"}

@app.get("/api/search")
async def search_marketplace(
    query: str,
    weight: float = Query(250.0, description="Estimated item weight in grams"),
    rate: float = Query(158.0, description="Custom USD/JPY exchange rate"),
    limit: int = Query(5, description="Limit listings per platform")
):
    if not query:
        raise HTTPException(status_code=400, detail="Query is required")
        
    # Get global average sold price on eBay
    try:
        resale_val = get_ebay_average_sold_price(query)
    except Exception:
        resale_val = 80.0
        
    yahoo_scraper = YahooAuctionsScraper()
    mercari_scraper = MercariScraper()
    
    # Run scraping concurrently
    try:
        yahoo_task = yahoo_scraper.scrape(query, limit=limit)
        mercari_task = mercari_scraper.scrape(query, limit=limit)
        yahoo_results, mercari_results = await asyncio.gather(yahoo_task, mercari_task)
    except Exception as e:
        print(f"[Error] Scraping failed during API request: {e}")
        yahoo_results, mercari_results = [], []
        
    all_results = []
    
    for item in (yahoo_results + mercari_results):
        cleaned_title = normalize_title(item["title_raw"])
        eng_condition = normalize_condition(item["condition_raw"])
        
        # Calculate landed cost
        cost_breakdown = calculate_landed_cost(
            price_jpy=item["price_jpy"],
            weight_grams=weight,
            domestic_shipping_jpy=0.0,
            custom_rate=rate
        )
        
        # Evaluate deal
        reliability = 0.90 if "極美品" in item["title_raw"] else 0.80
        deal_eval = evaluate_deal(
            total_landed_cost_usd=cost_breakdown["total_landed_usd"],
            global_market_value_usd=resale_val,
            data_reliability=reliability
        )
        
        # Build URLs
        buyee_url = get_buyee_url(item["platform"], item["item_id"])
        
        all_results.append({
            "item_id": item["item_id"],
            "title_raw": item["title_raw"],
            "title_cleaned": cleaned_title,
            "price_jpy": item["price_jpy"],
            "image_url": item["image_url"],
            "platform": item["platform"],
            "condition": eng_condition,
            "buyee_url": buyee_url,
            "cost_breakdown": cost_breakdown,
            "deal_eval": deal_eval
        })
        
    # Sort by profit descending
    all_results.sort(key=lambda x: x["deal_eval"]["net_profit_usd"], reverse=True)
    
    return {
        "query": query,
        "global_market_value_usd": resale_val,
        "weight_grams": weight,
        "exchange_rate": rate,
        "total_results": len(all_results),
        "results": all_results
    }

if __name__ == "__main__":
    import uvicorn
    # Set UTF-8 encoding environment variable
    os.environ["PYTHONIOENCODING"] = "utf-8"
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
