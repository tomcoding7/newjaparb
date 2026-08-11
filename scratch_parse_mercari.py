import urllib.request
import re

def debug_mercari():
    url = "https://jp.mercari.com/search?keyword=%E3%83%9D%E3%82%B1%E3%83%A2%E3%83%B3"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })
    
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            html = response.read().decode("utf-8")
            
        pushes = re.findall(r'self\.__next_f\.push\(\[1,\"(.*?)\"\]\)', html)
        full_payload = "".join(pushes).replace('\\"', '"').replace('\\\\', '\\')
        
        with open("scratch_payload.txt", "w", encoding="utf-8") as f:
            f.write(full_payload)
            
        print("[+] Wrote Pokemon payload to scratch_payload.txt.")
            
    except Exception as e:
        print(f"[-] Error: {e}")

if __name__ == "__main__":
    debug_mercari()
