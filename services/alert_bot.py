import os
import json
import urllib.request
import sys
from typing import Dict, Any, Optional

# Load .env so DISCORD_WEBHOOK_URL is available even if Config wasn't imported first
_ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(_ENV_PATH):
    try:
        with open(_ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ.setdefault(key.strip(), val.strip())
    except Exception as e:
        print(f"[Warning] Failed to parse .env in alert_bot: {e}")

# Attempt to import requests for standard API calls, fallback to urllib if not installed
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


def get_buyee_url(platform: str, item_id: str) -> str:
    """Build a direct Buyee link for a Yahoo Auctions or Mercari listing."""
    if platform == "Yahoo Auctions":
        return f"https://buyee.jp/item/jdirectitems/auction/{item_id}"
    return f"https://buyee.jp/mercari/item/{item_id}"


def send_deal_alert(deal_data: Dict[str, Any], webhook_url: Optional[str] = None) -> bool:
    """
    Formats deal information into a rich Discord embed payload and dispatches it
    to a Discord channel via Webhook.
    
    Parameters:
    - deal_data: Dictionary containing:
        - title: Cleaned item title
        - url: Direct Buyee link for the listing
        - platform: Mercari or Yahoo Auctions
        - price_jpy: Price in Yen
        - landed_cost_usd: Combined local + international cost in USD
        - net_profit: Estimated net profit in USD
        - margin: Profit margin percentage
        - recommendation: STRONG BUY, BUY, CONSIDER, or PASS
        - image_url: Optional thumbnail image link
    - webhook_url: Optional override for the Discord Webhook URL.
    
    Returns:
        bool: True if the alert was successfully sent, False otherwise.
    """
    # Load webhook URL from parameter or environment variable
    url = webhook_url or os.getenv("DISCORD_WEBHOOK_URL")
    if not url:
        print("[Error] Discord Webhook URL is missing. Set DISCORD_WEBHOOK_URL in environment or pass it to function.")
        return False
        
    recommendation = deal_data.get("recommendation", "CONSIDER").upper()
    
    # Select color code based on recommendation (Decimal color values)
    # GREEN: STRONG BUY, ORANGE/GOLD: BUY, BLUE: CONSIDER, GREY: default/PASS
    color_map = {
        "STRONG BUY": 3066993,   # Hex: 0x2ECC71 (Green)
        "BUY": 15857167,         # Hex: 0xF1C40F (Gold/Orange)
        "CONSIDER": 3447003,     # Hex: 0x3498DB (Blue)
        "PASS": 9807270          # Hex: 0x95A5A6 (Grey)
    }
    embed_color = color_map.get(recommendation, 9807270)
    
    # Format field values
    title = deal_data.get("title", "Unknown Listing")
    platform = deal_data.get("platform", "Unknown Platform")
    price_jpy = deal_data.get("price_jpy", 0.0)
    landed_usd = deal_data.get("landed_cost_usd", 0.0)
    net_profit = deal_data.get("net_profit", 0.0)
    margin = deal_data.get("margin", 0.0)
    item_url = deal_data.get("url", get_buyee_url(platform, deal_data.get("item_id", "")))
    image_url = deal_data.get("image_url")
    
    # Construct the Discord Embed structure
    embed = {
        "title": f"🔥 New Sourcing Opportunity: {title}",
        "description": (
            "Detected high-margin lead from Japanese marketplace.\n"
            f"[Open on Buyee]({item_url})"
        ),
        "url": item_url,
        "color": embed_color,
        "fields": [
            {
                "name": "Market Recommendation",
                "value": f"**`{recommendation}`**",
                "inline": True
            },
            {
                "name": "Platform Source",
                "value": platform,
                "inline": True
            },
            {
                "name": "Buy JPY Price",
                "value": f"¥{price_jpy:,.0f} JPY",
                "inline": True
            },
            {
                "name": "Resale Net Profit",
                "value": f"**${net_profit:,.2f} USD**",
                "inline": True
            },
            {
                "name": "Profit Margin",
                "value": f"{margin:.1f}%",
                "inline": True
            },
            {
                "name": "Landed Cost (USD)",
                "value": f"${landed_usd:,.2f} USD",
                "inline": True
            }
        ],
        "footer": {
            "text": "Cross-Border Arbitrage Sourcing Bot | Developed with Google Antigravity"
        }
    }
    
    # Add full-size image block if provided
    if image_url:
        embed["image"] = {"url": image_url}
        
    payload = {"embeds": [embed]}
    
    # Dispatch using requests (or urllib fallback)
    try:
        if HAS_REQUESTS:
            response = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=8)
            if response.status_code in [200, 204]:
                return True
            else:
                print(f"[Error] Discord API returned code {response.status_code}: {response.text}")
                return False
        else:
            # Urllib Fallback if requests is not installed
            data_bytes = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url, 
                data=data_bytes, 
                headers={"Content-Type": "application/json", "User-Agent": "DiscordBot"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=8) as response:
                status = response.status
                if status in [200, 204]:
                    return True
                return False
    except Exception as e:
        print(f"[Error] Failed to dispatch Discord webhook: {e}")
        return False

# =====================================================================
# TEST BLOCK
# =====================================================================
if __name__ == "__main__":
    # Ensure stdout handles UTF-8 on Windows
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        
    # Dynamically inject root path to import core config and parse the local .env file
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        from core.config import Config
    except ImportError:
        pass
        
    print("=" * 60)
    print(" DISCORD Deal Webhook Sourcing Alert Test ")
    print("=" * 60)
    
    # Mocking dummy high-profit deal parameters
    dummy_deal = {
        "title": "Pokemon Card Charizard Web Promo Edition",
        "url": get_buyee_url("Yahoo Auctions", "p1240184191"),
        "platform": "Yahoo Auctions",
        "price_jpy": 8500.0,
        "landed_cost_usd": 76.50,
        "net_profit": 73.50,
        "margin": 49.0,
        "recommendation": "STRONG BUY",
        "image_url": "https://images.unsplash.com/photo-1607604276583-eef5d076aa5f?w=150" # Sample cards art style thumbnail
    }
    
    test_webhook = os.getenv("DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/dummy_webhook_url")
    
    print("[*] Simulating dispatch of STRONG BUY alert...")
    print(f"[*] Target Webhook URL: {test_webhook}")
    print(f"[*] Webhook client requests helper availability: {HAS_REQUESTS}")
    
    success = send_deal_alert(dummy_deal, webhook_url=test_webhook)
    if success:
        print("[+] Webhook test sent successfully!")
    else:
        print("[-] Webhook test failed (expected if dummy URL used without valid environment key).")
    print("=" * 60)
