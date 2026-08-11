import urllib.parse
from curl_cffi import requests as curl_requests

def test_buyee():
    keyword = "リザードン"
    encoded_query = urllib.parse.quote(keyword)
    url = f"https://buyee.jp/item/search/query/{encoded_query}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0"
    }
    
    try:
        r = curl_requests.get(url, headers=headers, impersonate="chrome110", timeout=10)
        print(f"Status Code: {r.status_code}")
        print(f"Content Length: {len(r.text)}")
        if r.status_code == 200:
            print("Successfully bypassed Buyee block!")
            # Save snippet to verify content
            with open("scratch_buyee_success.html", "w", encoding="utf-8") as f:
                f.write(r.text[:5000])
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_buyee()
