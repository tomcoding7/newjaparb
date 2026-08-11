import json

def prioritize():
    target_file = "search_terms.json"
    try:
        # Load from the file (we'll reload it from current state)
        with open(target_file, "r", encoding="utf-8") as f:
            terms = json.load(f)
            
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
                
        # Reconstruct list: High priority first, then normal priority
        reordered_terms = high_priority_list + normal_priority_list
        
        # Save back to file
        with open(target_file, "w", encoding="utf-8") as f:
            json.dump(reordered_terms, f, indent=2, ensure_ascii=False)
            
        print(f"[+] Reordered terms. Marked {len(high_priority_list)} items as HIGH priority.")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    prioritize()
