import urllib.request
import json
import socket

def test_proxies():
    print("[*] Fetching free Japanese proxies from Geonode...")
    # Get active proxies in Japan (JP)
    url = "https://proxylist.geonode.com/api/proxy-list?country=JP&limit=15&page=1&sort_by=lastChecked&sort_type=desc"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
            proxies = data.get("data", [])
            print(f"[+] Retrieved {len(proxies)} Japanese proxies.")
    except Exception as e:
        print(f"[-] Failed to fetch proxy list: {e}")
        return
        
    for p in proxies:
        ip = p["ip"]
        port = p["port"]
        p_type = p["protocols"][0] if p["protocols"] else "http"
        proxy_url = f"{p_type}://{ip}:{port}"
        
        print(f"\n[*] Testing proxy: {proxy_url}...")
        
        # Test request to Yahoo Auctions through proxy
        test_url = "https://auctions.yahoo.co.jp/search/search?p=%E3%83%95%E3%83%BC%E3%83%91+xy+p"
        
        try:
            # Set socket timeout
            socket.setdefaulttimeout(5)
            
            proxy_handler = urllib.request.ProxyHandler({
                'http': proxy_url,
                'https': proxy_url
            })
            opener = urllib.request.build_opener(proxy_handler)
            
            test_req = urllib.request.Request(test_url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            })
            
            with opener.open(test_req, timeout=5) as res:
                code = res.getcode()
                content_len = len(res.read())
                print(f"[SUCCESS] Proxy {proxy_url} returned code {code} | HTML length: {content_len}")
                if code == 200:
                    print(f"[!] FOUND A WORKING JAPANESE PROXY: {proxy_url}")
                    return proxy_url
        except Exception as e:
            print(f"[-] Proxy failed: {e}")
            
    print("\n[-] No working free Japanese proxies found in this batch.")
    return None

if __name__ == "__main__":
    test_proxies()
