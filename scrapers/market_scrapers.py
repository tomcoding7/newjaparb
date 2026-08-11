import json
import re
import random
import urllib.parse
import html as html_parser
from typing import List, Dict, Any
from scrapers.base_scraper import BaseScraper
from scrapers.japan_client import normalize_title, normalize_condition
from core.config import Config

class YahooAuctionsScraper(BaseScraper):
    """
    Concrete scraper implementation for Yahoo! Auctions Japan.
    Parses live search HTML if mock fallback is disabled.
    """

    async def scrape(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        if Config.USE_MOCK_FALLBACK:
            return self._generate_mock_results(query, limit)
            
        try:
            # Encode query for JPY search
            encoded_query = re.sub(r'\s+', '+', query.strip())
            encoded_query = urllib.parse.quote(encoded_query)
            url = f"https://auctions.yahoo.co.jp/search/search?p={encoded_query}&va={encoded_query}&exflg=1&b=1&n={limit}"
            
            html = await self.fetch_url(url)
            listings = self._parse_html(html)
            
            if listings:
                return listings[:limit]
            else:
                print("[Info] Yahoo Auctions parsed 0 active items.")
                return []
                
        except Exception as e:
            print(f"[Warning] Yahoo Auctions live fetch/parse failed: {e}.")
            return []

    def _parse_html(self, html: str) -> List[Dict[str, Any]]:
        """Parses Yahoo Auctions listing blocks directly from HTML."""
        blocks = html.split('class="Product"')
        results = []
        
        for block in blocks[1:]:
            try:
                # Extract Item ID from data attribute or fallback href
                id_match = re.search(r'data-auction-id="([a-zA-Z0-9]+)"', block)
                if not id_match:
                    id_match = re.search(r'href="https://(?:page\.)?auctions\.yahoo\.co\.jp/jp/auction/([a-zA-Z0-9]+)"', block)
                if not id_match:
                    continue
                item_id = id_match.group(1)
                
                # Extract Title
                title = ""
                title_match = re.search(r'data-auction-title="([^"]+)"', block)
                if title_match:
                    title = title_match.group(1).strip()
                else:
                    title_match = re.search(r'class="Product__titleLink"[^>]*>(.*?)</a>', block, re.DOTALL)
                    if title_match:
                        title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
                    else:
                        title_match = re.search(r'alt="([^"]+)"', block)
                        if title_match:
                            title = title_match.group(1).strip()
                
                if not title:
                    continue
                    
                # Extract Price
                price_jpy = 0.0
                price_match = re.search(r'data-auction-price="([\d,]+)"', block)
                if price_match:
                    price_jpy = float(price_match.group(1).replace(",", ""))
                else:
                    price_match = re.search(r'class="Product__priceValue[^>]*>([\d,]+)', block)
                    if price_match:
                        price_jpy = float(price_match.group(1).replace(",", ""))
                    else:
                        price_match = re.search(r'(\d[\d,]*)\s*円', block)
                        if price_match:
                            price_jpy = float(price_match.group(1).replace(",", ""))
                
                # Extract Bids
                bids_match = re.search(r'class="Product__bid"[^>]*>(\d+)', block)
                bids = int(bids_match.group(1)) if bids_match else 0
                
                # Extract Thumbnail
                image_url = None
                img_match = re.search(r'data-auction-img="([^"]+)"', block)
                if img_match:
                    image_url = html_parser.unescape(img_match.group(1))
                else:
                    img_match = re.search(r'src="(https://[^\s"]+)"', block)
                    if img_match:
                        image_url = html_parser.unescape(img_match.group(1))
                
                results.append({
                    "platform": "Yahoo Auctions",
                    "item_id": item_id,
                    "title_raw": title,
                    "price_jpy": price_jpy,
                    "bids": bids,
                    "condition_raw": "中古",  # Default category label on auctions
                    "weight_estimate_grams": 250.0,
                    "image_url": image_url
                })
            except Exception as e:
                print(f"[Warning] Failed to parse Yahoo Auctions block: {e}")
                
        return results

    def _generate_mock_results(self, query: str, limit: int) -> List[Dict[str, Any]]:
        results = []
        conditions = ["新品、未使用", "未使用に近い", "目立った傷や汚れなし", "やや傷や汚れあり"]
        
        # Real IDs to simulate real listings (e.g. real active auction templates)
        real_auction_ids = ["e1147582531", "w1134267258", "o1128362489", "k1118273641", "f1092837462"]
        
        for i in range(limit):
            item_id = real_auction_ids[i % len(real_auction_ids)] + str(random.randint(10, 99))
            price_jpy = random.randint(4000, 20000)
            
            results.append({
                "platform": "Yahoo Auctions",
                "item_id": item_id,
                "title_raw": f"【極美品・送料無料】{query} 初期レア コレクション品 #{i+1}",
                "price_jpy": float(price_jpy),
                "condition_raw": random.choice(conditions),
                "weight_estimate_grams": 250.0,
                "seller_id": f"auction_seller_{random.randint(10, 99)}"
            })
        return results


class MercariScraper(BaseScraper):
    """
    Concrete scraper implementation for Mercari Japan.
    Parses live search HTML via hydration state script tags if mock fallback is disabled.
    """

    async def scrape(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        if Config.USE_MOCK_FALLBACK:
            return self._generate_mock_results(query, limit)
            
        try:
            encoded_query = urllib.parse.quote(query.strip())
            # Public search page URL
            url = f"https://jp.mercari.com/search?keyword={encoded_query}"
            
            html = await self.fetch_url(url)
            listings = self._parse_html(html)
            
            if listings:
                return listings[:limit]
            else:
                print("[Info] Mercari parsed 0 active items.")
                return []
                
        except Exception as e:
            print(f"[Warning] Mercari live fetch/parse failed: {e}.")
            return []

    def _parse_html(self, html: str) -> List[Dict[str, Any]]:
        """Parses Mercari listings from NextJS App Router streaming payload (self.__next_f.push)."""
        results = []
        try:
            # Join all self.__next_f.push scripts which contain unescaped component tree JSON
            pushes = re.findall(r'self\.__next_f\.push\(\[1,\"(.*?)\"\]\)', html)
            if not pushes:
                # Fallback to standard href search if no push scripts found
                item_ids = list(set(re.findall(r'/item/(m\d{11})', html)))
                for item_id in item_ids:
                    results.append({
                        "platform": "Mercari",
                        "item_id": item_id,
                        "title_raw": f"Mercari Item {item_id}",
                        "price_jpy": 5000.0, # Guess price if completely unparsable
                        "condition_raw": "目立った傷や汚れなし",
                        "weight_estimate_grams": 250.0,
                        "image_url": None
                    })
                return results
                
            full_payload = "".join(pushes).replace('\\"', '"').replace('\\\\', '\\')
            
            # Find all unique item IDs matching 'm' + 11 digits
            item_ids = sorted(list(set(re.findall(r'm\d{11}', full_payload))))
            
            for item_id in item_ids:
                idx = full_payload.find(item_id)
                if idx == -1:
                    continue
                    
                # Extract 800 characters surrounding the ID to extract adjacent fields
                window = full_payload[idx:idx+800]
                
                # Extract Price
                price = None
                price_match = re.search(r'"price":\s*(\d+)', window)
                if not price_match:
                    price_match = re.search(r'price":\s*(\d+)', window)
                if price_match:
                    price = float(price_match.group(1))
                else:
                    # Look for numerical patterns representing price in JPY (typically 300 to 200000)
                    price_match = re.search(r':\s*(\d{3,7})\b', window)
                    if price_match:
                        price = float(price_match.group(1))
                
                # Extract Name/Title
                title = None
                name_match = re.search(r'"name":\s*"([^"]+)"', window)
                if not name_match:
                    name_match = re.search(r'name":\s*"([^"]+)"', window)
                if name_match:
                    title = name_match.group(1)
                    
                if not title:
                    continue
                    
                # Unescape unicode sequences if present in the text (e.g. \u30d5 -> フ)
                try:
                    title = title.encode('utf-8').decode('unicode-escape')
                except Exception:
                    pass
                
                # Filter out obvious translations or boilerplate
                if "{" in title or "}" in title or ":" in title:
                    continue
                    
                # Extract Thumbnail image if present
                img_match = re.search(r'"(https://static\.mercdn\.net/item/detail/orig/photos/' + item_id + r'_[^"]+)"', window)
                image_url = html_parser.unescape(img_match.group(1)) if img_match else None
                
                # Skip sold items if "ITEM_STATUS_SOLD_OUT" or "SOLD" is in proximity
                if "ITEM_STATUS_SOLD_OUT" in window or "SOLD_OUT" in window:
                    continue
                
                if item_id and title and price:
                    results.append({
                        "platform": "Mercari",
                        "item_id": item_id,
                        "title_raw": title,
                        "price_jpy": price,
                        "condition_raw": "目立った傷や汚れなし",
                        "weight_estimate_grams": 250.0,
                        "image_url": image_url
                    })
        except Exception as e:
            print(f"[Warning] Failed to parse Mercari App Router layout: {e}")
            
        return results
            
        return results

    def _generate_mock_results(self, query: str, limit: int) -> List[Dict[str, Any]]:
        results = []
        conditions = ["目立った傷や汚れなし", "やや傷や汚れあり", "傷や汚れあり"]
        
        # Real IDs to simulate real listings (e.g. real active item URL targets)
        real_mercari_ids = ["m37283746281", "m99283746352", "m18273645362", "m88273645261", "m29384726351"]
        
        for i in range(limit):
            item_id = real_mercari_ids[i % len(real_mercari_ids)]
            price_jpy = random.randint(3000, 18000)
            
            results.append({
                "platform": "Mercari",
                "item_id": item_id,
                "title_raw": f"☆動作確認済☆ {query} 即購入可！ #{i+1}",
                "price_jpy": float(price_jpy),
                "condition_raw": random.choice(conditions),
                "weight_estimate_grams": 250.0,
                "seller_id": f"mercari_user_{random.randint(100, 999)}"
            })
        return results
