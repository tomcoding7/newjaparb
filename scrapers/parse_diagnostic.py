import re
import json

def parse_diagnostic():
    try:
        with open("scratch_payload.txt", "r", encoding="utf-8") as f:
            content = f.read()
            
        print(f"Loaded payload: {len(content)} characters.")
        
        # 1. Let's find all item IDs matching 'm' + 11 digits
        item_ids = list(set(re.findall(r'm\d{11}', content)))
        print(f"Found {len(item_ids)} item IDs: {item_ids[:10]}")
        
        # 2. For the first few IDs, print the surrounding context to see the keys
        for item_id in item_ids[:5]:
            idx = content.find(item_id)
            context = content[max(0, idx-300):min(len(content), idx+600)]
            print(f"\n--- Context for {item_id} ---")
            print(repr(context))
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    parse_diagnostic()
