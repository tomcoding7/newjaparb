import urllib.request
import socket

def test_proxyscrape():
    print("[*] Fetching proxies from ProxyScrape for Japan (JP)...")
    url = "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=JP&ssl=all&anonymity=all"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            proxies_text = response.read().decode("utf-8").strip()
            proxies = [p.strip() for p in proxies_text.split("\n") if p.strip()]
            print(f"[+] Retrieved {len(proxies)} Japanese proxies from ProxyScrape.")
            print(f"Proxies list: {proxies[:10]}")
    except Exception as e:
        print(f"[-] Failed to fetch from ProxyScrape: {e}")
        return
        
    for proxy in proxies[:15]:
        proxy_url = f"http://{proxy}"
        print(f"\n[*] Testing proxy: {proxy_url}...")
        test_url = "https://auctions.yahoo.co.jp/search/search?p=%E3%83%95%E3%83%BC%E3%83%91+xy+p"
        
        try:
            socket.setdefaulttimeout(4)
            proxy_handler = urllib.request.ProxyHandler({
                'http': proxy_url,
                'https': proxy_url
            })
            opener = urllib.request.build_opener(proxy_handler)
            test_req = urllib.request.Request(test_url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            })
            
            with opener.open(test_req, timeout=4) as res:
                code = res.getcode()
                content_len = len(res.read())
                print(f"[SUCCESS] Proxy {proxy_url} returned code {code} | HTML length: {content_len}")
                if code == 200:
                    print(f"[!] WORKING JAPAN PROXY FOUND: {proxy_url}")
                    return
        except Exception as e:
            print(f"[-] Proxy failed: {e}")
            
    print("\n[-] No working proxies in this batch.")

if __name__ == "__main__":
    test_proxyscrape()
