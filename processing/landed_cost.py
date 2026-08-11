import os
import json
import time
import urllib.request
from typing import Dict, Any, Optional
from core.config import Config

# Path to cache exchange rates locally
CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rates_cache.json")
CACHE_DURATION_SECONDS = 3600 * 6  # Cache exchange rate for 6 hours

def fetch_live_usd_jpy_rate() -> float:
    """
    Queries open exchange rate api for the latest USD/JPY rate.
    Uses caching to minimize external network requests.
    """
    now = time.time()
    
    # Try loading cached rate
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                cache = json.load(f)
                if now - cache.get("timestamp", 0) < CACHE_DURATION_SECONDS:
                    return float(cache.get("usd_jpy", Config.DEFAULT_USD_JPY_RATE))
        except Exception:
            pass # Fallback to fetching live
            
    # Fetch live rate
    try:
        url = "https://open.er-api.com/v6/latest/USD"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
            rate = float(data["rates"]["JPY"])
            
            # Cache the rate
            os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
            with open(CACHE_FILE, "w") as f:
                json.dump({"usd_jpy": rate, "timestamp": now}, f)
                
            return rate
    except Exception as e:
        print(f"[Warning] Failed to fetch live exchange rate: {e}. Using default config rate.")
        return Config.DEFAULT_USD_JPY_RATE

def estimate_intl_shipping_jpy(weight_grams: float, method: str = "EMS") -> float:
    """
    Estimates international shipping costs from Japan based on weight tiers.
    Supports EMS (standard, fast, insured) and Airmail (economical, slower).
    """
    weight_grams = max(weight_grams, 1.0)
    
    if method.upper() == "EMS":
        # EMS Japan Post standard tiers (USA, Europe, Oceania average)
        ems_tiers = [
            (100, 1450),
            (300, 1850),
            (500, 2200),
            (600, 2450),
            (700, 2700),
            (800, 2950),
            (900, 3200),
            (1000, 3450),
            (1250, 3950),
            (1500, 4450),
            (1750, 4950),
            (2000, 5450),
            (2500, 6450),
            (3000, 7450),
            (3500, 8450),
            (4000, 9450),
            (4500, 10450),
            (5000, 11450),
            (6000, 13150),
            (7000, 14850),
            (8000, 16550),
            (9000, 18250),
            (10000, 19950),
            (15000, 28450),
            (20000, 36950),
            (25000, 45450),
            (30000, 53950)
        ]
        for max_w, cost in ems_tiers:
            if weight_grams <= max_w:
                return float(cost)
        return 53950.0 + ((weight_grams - 30000) / 1000.0) * 1700.0
        
    else:  # Airmail / Small Packet Registered
        # Airmail tiers (often capped at 2kg)
        air_tiers = [
            (100, 780),
            (200, 920),
            (300, 1060),
            (400, 1200),
            (500, 1340),
            (600, 1480),
            (700, 1620),
            (800, 1760),
            (900, 1900),
            (1000, 2040),
            (1250, 2440),
            (1500, 2840),
            (1750, 3240),
            (2000, 3640)
        ]
        for max_w, cost in air_tiers:
            if weight_grams <= max_w:
                return float(cost)
        # Surcharges for packages > 2kg on airmail
        return 3640.0 + ((weight_grams - 2000) / 1000.0) * 1500.0

def calculate_landed_cost(
    price_jpy: float,
    weight_grams: float,
    domestic_shipping_jpy: float = 0.0,
    proxy_fee_jpy: float = 300.0,      # E.g. Buyee base service fee
    proxy_plan_fee_jpy: float = 500.0,  # E.g. Buyee standard plan / insurance
    shipping_method: str = "EMS",
    custom_rate: Optional[float] = None
) -> Dict[str, Any]:
    """
    Calculates the exact total landed cost in USD, breakdown of fees, and conversions.
    """
    # Fetch exchange rate
    rate = custom_rate if custom_rate else fetch_live_usd_jpy_rate()
    if rate <= 0:
        rate = Config.DEFAULT_USD_JPY_RATE
        
    # Calculate international shipping
    intl_shipping_jpy = estimate_intl_shipping_jpy(weight_grams, shipping_method)
    
    # Calculate JPY totals
    total_fees_jpy = proxy_fee_jpy + proxy_plan_fee_jpy
    total_jpy = price_jpy + domestic_shipping_jpy + total_fees_jpy + intl_shipping_jpy
    
    # Convert JPY components to USD
    base_price_usd = price_jpy / rate
    domestic_shipping_usd = domestic_shipping_jpy / rate
    proxy_fees_usd = total_fees_jpy / rate
    intl_shipping_usd = intl_shipping_jpy / rate
    total_landed_usd = total_jpy / rate
    
    return {
        "exchange_rate": round(rate, 2),
        "base_price_jpy": price_jpy,
        "base_price_usd": round(base_price_usd, 2),
        "domestic_shipping_jpy": domestic_shipping_jpy,
        "domestic_shipping_usd": round(domestic_shipping_usd, 2),
        "proxy_fees_jpy": total_fees_jpy,
        "proxy_fees_usd": round(proxy_fees_usd, 2),
        "intl_shipping_jpy": intl_shipping_jpy,
        "intl_shipping_usd": round(intl_shipping_usd, 2),
        "total_jpy": total_jpy,
        "total_landed_usd": round(total_landed_usd, 2)
    }
