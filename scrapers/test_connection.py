import urllib.request
import sys
import os

try:
    from curl_cffi import requests as curl_requests
    HAS_CURL_CFFI = True
except ImportError:
    HAS_CURL_CFFI = False

def test_connection():
    # Ensure stdout handles UTF-8 on Windows
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        
    print("=" * 65)
    print(" JAPAN SOURCING CONNECTION DIAGNOSTIC RUN (WITH TLS CFFI) ")
    print("=" * 65)
    print(f"[*] curl_cffi browser impersonator status: {'INSTALLED' if HAS_CURL_CFFI else 'NOT INSTALLED'}")
    print("-" * 65)
    
    targets = {
        "Yahoo! Auctions Japan": "https://auctions.yahoo.co.jp/search/search?p=%E3%83%9D%E3%82%B1%E3%83%A2%E3%83%B3",
        "Buyee Search": "https://buyee.jp/item/search/query/%E3%83%9D%E3%82%B1%E3%83%A2%E3%83%B3",
        "Mercari JP Search": "https://jp.mercari.com/search?keyword=%E3%83%9D%E3%82%B1%E3%83%A2%E3%83%B3"
    }
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5"
    }
    
    for name, url in targets.items():
        print(f"[*] Testing {name}...")
        
        # Test 1: Standard urllib (Python default TLS)
        print("  -> Testing with Default Python client (urllib):")
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=6) as response:
                print(f"     [+] SUCCESS: Code {response.getcode()} | Retrieved {len(response.read()):,} bytes.")
        except Exception as e:
            print(f"     [-] BLOCKED: {e}")
            
        # Test 2: curl_cffi (Mimicking real Chrome browser TLS JA3 fingerprint)
        if HAS_CURL_CFFI:
            print("  -> Testing with Chrome Impersonator (curl_cffi):")
            try:
                # impersonate='chrome110' mimics a real Chrome browser handshake
                r = curl_requests.get(url, headers=headers, impersonate="chrome110", timeout=6)
                if r.status_code == 200:
                    print(f"     [+] SUCCESS: Code {r.status_code} | Retrieved {len(r.text):,} bytes.")
                else:
                    print(f"     [-] BLOCKED: Code {r.status_code}")
            except Exception as e:
                print(f"     [-] FAILED: {e}")
        else:
            print("  -> Skipping Chrome Impersonation (curl_cffi not installed).")
            
        print("-" * 65)

if __name__ == "__main__":
    test_connection()
