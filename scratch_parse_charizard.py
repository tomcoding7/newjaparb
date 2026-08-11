import urllib.request
import re

def debug_charizard():
    url = "https://jp.mercari.com/search?keyword=%E3%83%AA%E3%82%B6%E3%83%BC%E3%83%89%E3%83%B3"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })
    
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            html = response.read().decode("utf-8")
            
        pushes = re.findall(r'self\.__next_f\.push\(\[1,\"(.*?)\"\]\)', html, re.DOTALL)
        full_payload = "".join(pushes).replace('\\"', '"').replace('\\\\', '\\')
        
        # Check if the unescaped payload contains any item IDs matching 'm' + 11 digits
        item_ids = list(set(re.findall(r'm\d{11}', full_payload)))
        print(f"Pushes count: {len(pushes)}")
        print(f"Payload length: {len(full_payload)}")
        print(f"Found item IDs: {len(item_ids)}")
        if item_ids:
            print(f"Sample IDs: {item_ids[:10]}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_charizard()
