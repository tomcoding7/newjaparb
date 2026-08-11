import os
from typing import List, Optional

# Automatically parse and load a local .env file if it exists in the project root
ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(ENV_PATH):
    try:
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip()
    except Exception as e:
        print(f"[Warning] Failed to parse .env file: {e}")

class Config:
    # Profit & Arbitrage Thresholds
    MIN_PROFIT_MARGIN: float = float(os.getenv("MIN_PROFIT_MARGIN", "0.20"))  # 20% margin
    MIN_PROFIT_USD: float = float(os.getenv("MIN_PROFIT_USD", "15.00"))        # $15 USD minimum net profit
    
    # Financial Settings
    DEFAULT_USD_JPY_RATE: float = float(os.getenv("DEFAULT_USD_JPY_RATE", "145.8"))
    
    # Proxy Settings
    # Proxy specific for Japanese sites (important for bypassing regional blocks or Cloudflare geoblocks)
    JAPAN_PROXY: Optional[str] = os.getenv("JAPAN_PROXY", None)
    
    # A list of rotated proxies for general scraping
    PROXY_ROTATION_LIST: List[str] = [
        p.strip() for p in os.getenv("PROXY_ROTATION_LIST", "").split(",") if p.strip()
    ]
    
    # Request & Resiliency Settings
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    BACKOFF_FACTOR: float = float(os.getenv("BACKOFF_FACTOR", "2.0"))
    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "10"))
    
    # Debug / Mock Mode
    USE_MOCK_FALLBACK: bool = os.getenv("USE_MOCK_FALLBACK", "True").lower() == "true"

    @classmethod
    def get_proxy(cls) -> Optional[dict]:
        """
        Returns a requests/aiohttp compatible proxy dictionary 
        utilizing the specialized JAPAN_PROXY or rotating proxies.
        """
        proxy_str = cls.JAPAN_PROXY
        if not proxy_str and cls.PROXY_ROTATION_LIST:
            import random
            proxy_str = random.choice(cls.PROXY_ROTATION_LIST)
            
        if proxy_str:
            return {
                "http": proxy_str,
                "https": proxy_str
            }
        return None
