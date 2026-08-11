import urllib.request
import urllib.parse
import re

def debug_yahoo():
    query = "フーパ xy p"
    encoded_query = urllib.parse.quote(query)
    url = f"https://auctions.yahoo.co.jp/search/search?p={encoded_query}&va={encoded_query}&exflg=1&b=1&n=20"
    
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })
    
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            html = response.read().decode("utf-8")
            
        print(f"Fetch succeeded. HTML length: {len(html)}")
        
        # Write first 5000 chars to verify
        with open("scratch_yahoo_debug.html", "w", encoding="utf-8") as f:
            f.write(html)
            
        # Check if Product class exists
        product_classes = re.findall(r'class="[^"]*Product[^"]*"', html)
        print(f"Product class matches found: {len(product_classes)}")
        
        # Check if any auction URLs exist
        auction_urls = re.findall(r'href="https://page\.auctions\.yahoo\.co\.jp/jp/auction/([a-zA-Z0-9]+)"', html)
        print(f"Auction URL matches found: {len(auction_urls)}")
        if auction_urls:
            print(f"Sample auction IDs: {auction_urls[:5]}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_yahoo()
