import json
import urllib.parse

def add_lob_term():
    target_file = "search_terms.json"
    try:
        with open(target_file, "r", encoding="utf-8") as f:
            terms = json.load(f)
            
        # Check if already exists
        exists = any(t["japanese_query"] == "遊戯王 lob" for t in terms)
        
        if not exists:
            # Create the new term
            query = "遊戯王 lob"
            encoded = urllib.parse.quote(query)
            buyee_url = f"https://buyee.jp/item/search/query/{encoded}/?translationType=1"
            
            new_term = {
                "english_label": "Yu-Gi-Oh! LOB",
                "japanese_query": query,
                "buyee_url": buyee_url,
                "params": {
                    "translationType": "1"
                },
                "priority": "high"
            }
            
            terms.append(new_term)
            print("[+] Added 'Yu-Gi-Oh! LOB' to terms list.")
        else:
            print("[*] 'Yu-Gi-Oh! LOB' already exists in terms list.")
            
        # Run prioritization sort again to put high priority at the top
        high_priority_list = []
        normal_priority_list = []
        
        for term in terms:
            label_lower = term["english_label"].lower()
            query_lower = term["japanese_query"].lower()
            
            is_high = False
            # 1. Hoopa 155 matches (must contain 155)
            if ("155" in label_lower or "155" in query_lower) and ("hoopa" in label_lower or "フーパ" in query_lower):
                is_high = True
            # 2. Yu-Gi-Oh! English matches
            elif "english" in label_lower and ("yu-gi-oh" in label_lower or "yugioh" in label_lower or "遊戯王" in query_lower):
                is_high = True
            # 3. Yu-Gi-Oh! Asia matches
            elif "asia" in label_lower and ("yu-gi-oh" in label_lower or "yugioh" in label_lower or "遊戯王" in query_lower):
                is_high = True
            # 4. LOB, MRD, MRL, Blue Eyes matches
            elif any(x in label_lower or x in query_lower for x in ["lob", "mrd", "mrl", "blue eyes"]):
                is_high = True
                
            if is_high:
                term["priority"] = "high"
                high_priority_list.append(term)
            else:
                term["priority"] = "normal"
                normal_priority_list.append(term)
                
        # Reconstruct list: High priority first, then normal
        reordered_terms = high_priority_list + normal_priority_list
        
        # Save back to file
        with open(target_file, "w", encoding="utf-8") as f:
            json.dump(reordered_terms, f, indent=2, ensure_ascii=False)
            
        print(f"[+] Reordered terms. Marked {len(high_priority_list)} items as HIGH priority.")
        print("High priority queue:")
        for t in high_priority_list:
            print(f" - {t['english_label']}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    add_lob_term()
