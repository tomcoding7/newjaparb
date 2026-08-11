import urllib.request
import urllib.parse
import re

def check_neo_images():
    query = "ネオプレミアムファイル2"
    encoded_query = urllib.parse.quote(query)
    # We will use our ProxyScrape API to get a working proxy to bypass block
    print("[*] Fetching proxies from ProxyScrape...")
    proxy_api_url = "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=JP&ssl=all&anonymity=all"
    req = urllib.request.Request(proxy_api_url, headers={"User-Agent": "Mozilla/5.0"})
    
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            proxies_text = response.read().decode("utf-8").strip()
            proxies = [p.strip() for p in proxies_text.split("\n") if p.strip()]
    except Exception as e:
        print(f"[-] Failed to fetch proxies: {e}")
        return
        
    html = ""
    for proxy in proxies[:10]:
        proxy_url = f"http://{proxy}"
        print(f"[*] Trying proxy {proxy_url} to fetch search page...")
        url = f"https://auctions.yahoo.co.jp/search/search?p={encoded_query}&va={encoded_query}&exflg=1&b=1&n=20"
        try:
            proxy_handler = urllib.request.ProxyHandler({'http': proxy_url, 'https': proxy_url})
            opener = urllib.request.build_opener(proxy_handler)
            req_url = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with opener.open(req_url, timeout=5) as res:
                if res.getcode() == 200:
                    html = res.read().decode("utf-8", errors="replace")
                    print("[+] Search page loaded successfully.")
                    break
        except Exception:
            continue
            
    if not html:
        print("[-] Could not fetch page.")
        return
        
    blocks = html.split('class="Product"')
    print(f"Found {len(blocks)-1} product blocks.")
    
    for i, block in enumerate(blocks[1:5], 1):
        print(f"\n--- Block #{i} ---")
        # Let's search for image matches
        data_img = re.search(r'data-auction-img="([^"]+)"', block)
        src_img = re.search(r'src="([^"]+)"', block)
        img_tag = re.search(r'<img[^>]+>', block)
        
        print(f"data-auction-img match: {data_img.group(1)[:120] if data_img else 'NONE'}")
        print(f"src match: {src_img.group(1)[:120] if src_img else 'NONE'}")
        print(f"Raw img tag: {img_tag.group(0) if img_tag else 'NONE'}")

if __name__ == "__main__":
    check_neo_images()
