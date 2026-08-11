import re

def check_numbers():
    try:
        with open("scratch_payload.txt", "r", encoding="utf-8") as f:
            content = f.read()
            
        print(f"Content length: {len(content)}")
        
        # 1. Let's find any 11-digit numbers (like 12345678901)
        numbers = list(set(re.findall(r'\b\d{11}\b', content)))
        print(f"Found {len(numbers)} 11-digit numbers: {numbers[:10]}")
        
        # Let's check if the word "price" exists in the text
        prices_found = re.findall(r'"price":\s*(\d+)', content)
        print(f"Found {len(prices_found)} price patterns: {prices_found[:10]}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_numbers()
