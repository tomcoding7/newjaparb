import re

def check_links():
    try:
        with open("scratch_yahoo_debug.html", "r", encoding="utf-8") as f:
            html = f.read()
            
        blocks = html.split('class="Product"')
        
        output = []
        output.append(f"Total blocks: {len(blocks)}")
        
        if len(blocks) > 1:
            first_block = blocks[1][:2500]
            output.append("\n--- FIRST PRODUCT BLOCK ---")
            output.append(first_block)
            
            # Find any href in this block
            hrefs = re.findall(r'href="([^"]+)"', first_block)
            output.append(f"\nURLs in block: {hrefs}")
            
        with open("scratch_first_block.txt", "w", encoding="utf-8") as out:
            out.write("\n".join(output))
            
        print("[+] Wrote details to scratch_first_block.txt.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_links()
