import asyncio
import json
import os
import sys
import time
from datetime import datetime
from typing import Set, Dict, Any

# Ensure project root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import Config
from scrapers.market_scrapers import YahooAuctionsScraper, MercariScraper
from scrapers.japan_client import normalize_title, normalize_condition
from processing.landed_cost import calculate_landed_cost, fetch_live_usd_jpy_rate
from processing.scoring import evaluate_deal
from services.alert_bot import send_deal_alert, get_buyee_url
from scrapers.ebay_client import get_ebay_average_sold_price

HISTORY_FILE = "leads_history.json"
SEARCH_TERMS_FILE = "search_terms.json"

def load_history() -> Dict[str, Any]:
    """Loads previous notifications from leads_history.json."""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[Daemon Warning] Failed to load history: {e}. Starting fresh.")
    return {}

def save_history(history: Dict[str, Any]):
    """Saves notification logs to leads_history.json."""
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[Daemon Error] Failed to save history: {e}")

async def daemon_loop():
    print("==========================================================")
    print(" JAPAN SOURCING MONITOR - BACKGROUND ARBITRAGE DAEMON LOOP ")
    print("==========================================================")
    print(f"[*] Loading watch terms from {SEARCH_TERMS_FILE}...")
    
    if not os.path.exists(SEARCH_TERMS_FILE):
        print(f"[Daemon Error] {SEARCH_TERMS_FILE} not found!")
        return
        
    try:
        with open(SEARCH_TERMS_FILE, "r", encoding="utf-8") as f:
            search_terms = json.load(f)
    except Exception as e:
        print(f"[Daemon Error] Failed to read search terms: {e}")
        return
        
    print(f"[+] Loaded {len(search_terms)} search terms successfully.")
    
    webhook_configured = bool(os.getenv("DISCORD_WEBHOOK_URL"))
    if webhook_configured:
        print("[+] Discord webhook configured.")
    else:
        print("[Daemon Error] DISCORD_WEBHOOK_URL is missing. Alerts will not be sent.")
    
    # Load past notified leads to prevent duplicate spam
    history = load_history()
    print(f"[Info] History loaded: {len(history)} items already notified.")
    
    yahoo_scraper = YahooAuctionsScraper()
    mercari_scraper = MercariScraper()
    
    cycle = 1
    while True:
        print(f"\n--- Starting Sourcing Cycle #{cycle} at {datetime.now().isoformat()} ---")
        
        try:
            jpy_rate = fetch_live_usd_jpy_rate()
            print(f"[*] Current USD/JPY Rate: 1 USD = {jpy_rate:.2f} JPY")
        except Exception as e:
            jpy_rate = 158.0  # Fallback
            print(f"[Daemon Warning] Failed to fetch live rate: {e}. Using fallback JPY_RATE=158.0")
            
        for index, term_entry in enumerate(search_terms, 1):
            japanese_query = term_entry.get("japanese_query")
            english_label = term_entry.get("english_label", japanese_query)
            
            if not japanese_query:
                continue
                
            print(f"\n[{index}/{len(search_terms)}] Processing keyword: '{japanese_query}' ({english_label})")
            
            try:
                # Retrieve eBay sold pricing valuation (using local completed fallback DB if geoblocked)
                estimated_global_value_usd = get_ebay_average_sold_price(japanese_query)
                print(f"  -> Est. Global Resale Value: ${estimated_global_value_usd:.2f} USD")
                
                # Fetch active listings from Japanese marketplaces concurrently
                yahoo_task = yahoo_scraper.scrape(japanese_query, limit=3)
                mercari_task = mercari_scraper.scrape(japanese_query, limit=3)
                
                yahoo_raw, mercari_raw = await asyncio.gather(yahoo_task, mercari_task)
                raw_listings = yahoo_raw + mercari_raw
                print(f"  -> Found {len(raw_listings)} listings from scrapers.")
                
                skipped_duplicates = 0
                new_opportunities_count = 0
                for item in raw_listings:
                    item_id = item["item_id"]
                    platform = item["platform"]
                    
                    # Prevent duplicates
                    if item_id in history:
                        skipped_duplicates += 1
                        continue
                        
                    cleaned_title = normalize_title(item["title_raw"])
                    eng_condition = normalize_condition(item["condition_raw"])
                    
                    # Calculate Landed Cost (domestic + shipping + commission)
                    landed_cost_data = calculate_landed_cost(
                        price_jpy=item["price_jpy"],
                        weight_grams=item["weight_estimate_grams"],
                        domestic_shipping_jpy=0.0,  # Proxy purchase default
                        custom_rate=jpy_rate
                    )
                    
                    # Score Arbitrage Opportunity
                    reliability = 0.90 if "極美品" in item["title_raw"] else 0.80
                    deal_evaluation = evaluate_deal(
                        total_landed_cost_usd=landed_cost_data["total_landed_usd"],
                        global_market_value_usd=estimated_global_value_usd,
                        data_reliability=reliability
                    )
                    
                    action = deal_evaluation["action"]
                    score = deal_evaluation["deal_score"]
                    profit_usd = deal_evaluation["net_profit_usd"]
                    margin = deal_evaluation["profit_margin_pct"]
                    
                    # Match BUY criteria
                    if action in ["STRONG BUY", "BUY"]:
                        item_url = get_buyee_url(platform, item_id)
                        print(f"  [DEAL FOUND] {platform} {item_id}: {action} | Profit: ${profit_usd:.2f} USD | Title: {cleaned_title}")
                        
                        sent = send_deal_alert({
                            "title": cleaned_title,
                            "url": item_url,
                            "platform": platform,
                            "price_jpy": item["price_jpy"],
                            "landed_cost_usd": landed_cost_data["total_landed_usd"],
                            "net_profit": profit_usd,
                            "margin": margin,
                            "recommendation": action,
                            "image_url": item.get("image_url")
                        })
                        
                        if not sent:
                            print(f"  [Discord Error] Failed to send alert for {item_id}. Will retry next cycle.")
                            continue
                        
                        print(f"  [Discord] Alert sent for {item_id}.")
                        
                        # Save to history dict only after a successful Discord send
                        history[item_id] = {
                            "title": cleaned_title,
                            "platform": platform,
                            "price_jpy": item["price_jpy"],
                            "profit_usd": profit_usd,
                            "recommendation": action,
                            "notified_at": datetime.now().isoformat(),
                            "image_url": item.get("image_url")
                        }
                        new_opportunities_count += 1
                
                if skipped_duplicates:
                    print(f"  -> Skipped {skipped_duplicates} listings already in history.")
                if new_opportunities_count > 0:
                    save_history(history)
                    
            except Exception as e:
                print(f"[Daemon Error] Error processing keyword '{japanese_query}': {e}")
                
            # Respect rate limit safety delay
            await asyncio.sleep(5)
            
        print(f"\n[+] Sourcing Cycle #{cycle} completed. Sleeping for 15 minutes...")
        cycle += 1
        await asyncio.sleep(900)

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        
    try:
        asyncio.run(daemon_loop())
    except KeyboardInterrupt:
        print("\n[Daemon] Process stopped by keyboard interrupt.")
