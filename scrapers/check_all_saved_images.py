import re

def check_saved_images():
    try:
        with open("scratch_yahoo_debug.html", "r", encoding="utf-8") as f:
            html = f.read()
            
        blocks = html.split('class="Product"')
        
        output = []
        output.append(f"Total blocks in file: {len(blocks)-1}")
        
        for i, block in enumerate(blocks[1:], 1):
            title_match = re.search(r'data-auction-title="([^"]+)"', block)
            title = title_match.group(1) if title_match else "Unknown title"
            
            data_img = re.search(r'data-auction-img="([^"]+)"', block)
            img_src = re.search(r'src="([^"]+)"', block)
            img_tag = re.search(r'<img[^>]+>', block)
            
            output.append(f"\nListing #{i}: {title[:50]}...")
            output.append(f"  data-auction-img: {data_img.group(1) if data_img else 'NONE'}")
            output.append(f"  src: {img_src.group(1) if img_src else 'NONE'}")
            if img_tag:
                output.append(f"  raw img tag: {img_tag.group(0)}")
                
        with open("scratch_images_report.txt", "w", encoding="utf-8") as out:
            out.write("\n".join(output))
            
        print("[+] Wrote image report to scratch_images_report.txt.")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_saved_images()
