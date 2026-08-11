import urllib.request
import re

def check_raw_html():
    url = "https://jp.mercari.com/search?keyword=%E3%83%AA%E3%82%B6%E3%83%BC%E3%83%89%E3%83%B3"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })
    
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            html = response.read().decode("utf-8")
            
        print(f"HTML length: {len(html)}")
        
        # 1. Search for any m\d{11} in the raw HTML
        all_ids = re.findall(r'm\d{11}', html)
        print(f"Total matching IDs in raw HTML: {len(all_ids)}")
        print(f"Unique matching IDs in raw HTML: {len(set(all_ids))}")
        if all_ids:
            print(f"Sample IDs: {list(set(all_ids))[:10]}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_raw_html()
