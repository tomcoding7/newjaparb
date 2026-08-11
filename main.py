import asyncio
import sys
import os
from typing import List, Dict, Any, Optional

# Ensure project root is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.config import Config
from scrapers.market_scrapers import YahooAuctionsScraper, MercariScraper
from scrapers.japan_client import normalize_title, normalize_condition
from processing.landed_cost import calculate_landed_cost, fetch_live_usd_jpy_rate
from processing.scoring import evaluate_deal
from services.alert_bot import send_deal_alert, get_buyee_url
from scrapers.ebay_client import get_ebay_average_sold_price

async def run_deal_finder(search_query: str, estimated_global_value_usd: Optional[float] = None):
    """
    Orchestration task running deal finding queries, scoring, and formatting.
    """
    # 1. Fetch live JPY exchange rate
    print(f"[*] Initializing Deal Sourcing Engine for query: '{search_query}'")
    
    if estimated_global_value_usd is None:
        estimated_global_value_usd = get_ebay_average_sold_price(search_query)
        
    print(f"[*] Estimated Global Resale Value (eBay/130point): ${estimated_global_value_usd:.2f} USD")
    
    jpy_rate = fetch_live_usd_jpy_rate()
    print(f"[*] Live USD/JPY rate loaded: 1 USD = {jpy_rate:.2f} JPY")
    print("-" * 80)
    
    # 2. Scrape Listings from Marketplaces concurrently
    yahoo_scraper = YahooAuctionsScraper()
    mercari_scraper = MercariScraper()
    
    print("[*] Dispatching resilient scrapers...")
    yahoo_task = yahoo_scraper.scrape(search_query, limit=3)
    mercari_task = mercari_scraper.scrape(search_query, limit=3)
    
    # Run scrapers concurrently
    yahoo_raw_items, mercari_raw_items = await asyncio.gather(yahoo_task, mercari_task)
    raw_listings = yahoo_raw_items + mercari_raw_items
    print(f"[+] Retrieved {len(raw_listings)} listings from Japanese markets.")
    print("-" * 80)
    
    # 3. Process, clean, and calculate landed costs and arbitrage scores
    processed_deals = []
    for item in raw_listings:
        # Normalize titles & condition metrics
        cleaned_title = normalize_title(item["title_raw"])
        eng_condition = normalize_condition(item["condition_raw"])
        
        # Calculate full landed cost in USD
        landed_cost_data = calculate_landed_cost(
            price_jpy=item["price_jpy"],
            weight_grams=item["weight_estimate_grams"],
            domestic_shipping_jpy=0.0,  # Assume free domestic shipping for simulation
            custom_rate=jpy_rate
        )
        
        # Evaluate deal feasibility and profitability
        # Let's set a slight variance in data reliability for demonstration
        reliability = 0.90 if "極美品" in item["title_raw"] else 0.80
        deal_evaluation = evaluate_deal(
            total_landed_cost_usd=landed_cost_data["total_landed_usd"],
            global_market_value_usd=estimated_global_value_usd,
            data_reliability=reliability
        )
        
        processed_deals.append({
            "platform": item["platform"],
            "item_id": item["item_id"],
            "title_raw": item["title_raw"],
            "title_cleaned": cleaned_title,
            "condition": eng_condition,
            "cost_details": landed_cost_data,
            "deal_eval": deal_evaluation,
            "image_url": item.get("image_url")
        })
        
    # 4. Sort and filter deals by score descending
    processed_deals.sort(key=lambda x: x["deal_eval"]["deal_score"], reverse=True)
    
    # 5. Output structured opportunities table
    print(f"\n{'ACTION':<12} | {'SCORE':<5} | {'PLATFORM':<15} | {'LANDED COST':<11} | {'PROFIT':<10} | {'CLEANED TITLE'}")
    print("=" * 110)
    
    for deal in processed_deals:
        eval_data = deal["deal_eval"]
        action = eval_data["action"]
        score = eval_data["deal_score"]
        platform = deal["platform"]
        landed_usd = f"${deal['cost_details']['total_landed_usd']:.2f}"
        profit_usd = f"${eval_data['net_profit_usd']:.2f}"
        title = deal["title_cleaned"]
        
        # Display each lead
        print(f"{action:<12} | {score:<5} | {platform:<15} | {landed_usd:<11} | {profit_usd:<10} | {title}")
        
        # If opportunity matches criteria, send a real-time Discord alert
        if action in ["STRONG BUY", "BUY"]:
            item_url = get_buyee_url(platform, deal["item_id"])
            send_deal_alert({
                "title": title,
                "url": item_url,
                "platform": platform,
                "price_jpy": deal["cost_details"]["base_price_jpy"],
                "landed_cost_usd": deal["cost_details"]["total_landed_usd"],
                "net_profit": eval_data["net_profit_usd"],
                "margin": eval_data["profit_margin_pct"],
                "recommendation": action,
                "image_url": deal.get("image_url")
            })
        
    print("=" * 110)
    print(f"[*] Processing completed. Found {len([d for d in processed_deals if d['deal_eval']['action'] in ['STRONG BUY', 'BUY']])} active buying opportunities.")

if __name__ == "__main__":
    # Ensure stdout handles UTF-8 on Windows
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        
    # Configure simple input parameters
    search_keyword = "フーパ xy p"
    asyncio.run(run_deal_finder(search_keyword))
