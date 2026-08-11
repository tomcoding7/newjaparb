import asyncio
import urllib.request
import urllib.error
import time
import random
import sys
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from core.config import Config

try:
    from curl_cffi import requests as curl_requests
    HAS_CURL_CFFI = True
except ImportError:
    HAS_CURL_CFFI = False

class BaseScraper(ABC):
    """
    A resilient base scraper class implementing automatic retries, 
    exponential backoff, custom User-Agent rotation, proxy settings,
    and async thread-pool fetching.
    """
    
    def __init__(self):
        self.max_retries = Config.MAX_RETRIES
        self.backoff_factor = Config.BACKOFF_FACTOR
        self.timeout = Config.REQUEST_TIMEOUT
        
        # Rotated standard user agents to mitigate fingerprinting
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15"
        ]

    def _get_headers(self) -> Dict[str, str]:
        """Generates headers with a randomized User-Agent."""
        return {
            "User-Agent": random.choice(self.user_agents),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
            "Connection": "keep-alive"
        }

    def _setup_opener(self, proxy_url: Optional[str] = None) -> urllib.request.OpenerDirector:
        """Sets up the urllib opener with optional proxy configuration."""
        handlers = []
        if proxy_url:
            proxy_handler = urllib.request.ProxyHandler({
                'http': proxy_url,
                'https': proxy_url
            })
            handlers.append(proxy_handler)
        else:
            # Fallback to config level proxy if not overridden
            config_proxy = Config.get_proxy()
            if config_proxy:
                proxy_handler = urllib.request.ProxyHandler(config_proxy)
                handlers.append(proxy_handler)
                
        opener = urllib.request.build_opener(*handlers)
        return opener

    def _fetch_with_free_japan_proxy(self, url: str, method: str = "GET", data: Optional[bytes] = None) -> str:
        """
        Fallback method that queries ProxyScrape for active Japanese proxies 
        and rotates through them until a request successfully bypasses the geoblock.
        """
        print("[Geoblock] Detected Yahoo Auctions geoblock (403). Fetching free Japanese proxies from ProxyScrape...")
        proxy_api_url = "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=JP&ssl=all&anonymity=all"
        req = urllib.request.Request(proxy_api_url, headers={"User-Agent": "Mozilla/5.0"})
        
        try:
            with urllib.request.urlopen(req, timeout=8) as response:
                proxies_text = response.read().decode("utf-8").strip()
                proxies = [p.strip() for p in proxies_text.split("\n") if p.strip()]
        except Exception as e:
            print(f"[Warning] Failed to fetch free proxy list: {e}")
            proxies = []
            
        if not proxies:
            raise RuntimeError("Geoblock active and no fallback Japanese proxies could be retrieved.")
            
        print(f"[Info] Testing {len(proxies)} Japanese proxies for query bypass...")
        for proxy in proxies[:10]:
            proxy_url = f"http://{proxy}"
            try:
                # Custom proxy opener with a short connection timeout
                proxy_handler = urllib.request.ProxyHandler({'http': proxy_url, 'https': proxy_url})
                opener = urllib.request.build_opener(proxy_handler)
                
                headers = self._get_headers()
                req = urllib.request.Request(url, headers=headers, method=method, data=data)
                
                with opener.open(req, timeout=5) as response:
                    if response.getcode() == 200:
                        print(f"[Success] Geoblock bypassed successfully via proxy: {proxy_url}")
                        return response.read().decode("utf-8", errors="replace")
            except Exception:
                # Silently try next proxy in line
                continue
                
        raise RuntimeError("Geoblock active and all fallback Japanese proxies failed to connect.")

    def _fetch_sync(self, url: str, method: str = "GET", data: Optional[bytes] = None) -> str:
        """
        Synchronous URL fetching with retries, proxies, and exponential backoff.
        Utilizes curl_cffi browser impersonation if available to bypass Cloudflare.
        If a 403 geoblock is detected, falls back to dynamic Japanese proxy rotation.
        """
        headers = self._get_headers()
        
        attempt = 0
        while attempt < self.max_retries:
            try:
                is_geoblocked = False
                
                if HAS_CURL_CFFI:
                    # Resolve proxy details
                    config_proxy = Config.get_proxy()
                    proxies = None
                    if config_proxy:
                        proxy_str = config_proxy.get("https") or config_proxy.get("http")
                        if proxy_str:
                            proxies = {"http": proxy_str, "https": proxy_str}
                            
                    if method == "POST":
                        r = curl_requests.post(url, headers=headers, data=data, proxies=proxies, impersonate="chrome110", timeout=self.timeout)
                    else:
                        r = curl_requests.get(url, headers=headers, proxies=proxies, impersonate="chrome110", timeout=self.timeout)
                    
                    if r.status_code == 200:
                        return r.text
                    elif r.status_code == 403 and "auctions.yahoo.co.jp" in url and not config_proxy:
                        is_geoblocked = True
                    else:
                        raise urllib.error.HTTPError(url, r.status_code, f"HTTP Error {r.status_code}", None, None)
                else:
                    opener = self._setup_opener()
                    req = urllib.request.Request(url, headers=headers, method=method, data=data)
                    try:
                        with opener.open(req, timeout=self.timeout) as response:
                            return response.read().decode("utf-8", errors="replace")
                    except urllib.error.HTTPError as he:
                        if he.code == 403 and "auctions.yahoo.co.jp" in url and not Config.get_proxy():
                            is_geoblocked = True
                        else:
                            raise he
                
                if is_geoblocked:
                    try:
                        return self._fetch_with_free_japan_proxy(url, method, data)
                    except Exception as fe:
                        print(f"[Warning] Fallback proxy search failed: {fe}")
                        raise urllib.error.HTTPError(url, 403, "Geoblocked and proxy fallback failed", None, None)
                        
            except Exception as e:
                attempt += 1
                if attempt >= self.max_retries:
                    raise RuntimeError(f"Failed to fetch {url} after {self.max_retries} attempts. Last error: {e}")
                
                sleep_time = (self.backoff_factor ** attempt) + random.uniform(0.5, 1.5)
                print(f"[Warning] Scraper encountered error: {e}. Retrying in {sleep_time:.2f}s (Attempt {attempt}/{self.max_retries})")
                time.sleep(sleep_time)
                
        raise RuntimeError(f"Failed fetching {url} due to unknown error.")

    async def fetch_url(self, url: str, method: str = "GET", data: Optional[bytes] = None) -> str:
        """
        Asynchronously fetches a URL by running the synchronous, 
        resilient fetcher in an executor thread.
        """
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._fetch_sync, url, method, data)

    @abstractmethod
    async def scrape(self, query: str, limit: int = 10) -> list:
        """
        Abstract method defining search query scraping execution.
        """
        pass
