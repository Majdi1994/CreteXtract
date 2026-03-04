
import os
import sys
from html2md import html_to_markdown

def main():
    input_path = r"c:\Users\Dhia\Desktop\cretExtract\official\minimal_modular\DUMMY\Untitled-8.html"
    output_path = r"c:\Users\Dhia\Desktop\cretExtract\official\minimal_modular\DUMMY\Untitled-8.md"
    
    print(f"Reading from {input_path}...")
    try:
        with open(input_path, "r", encoding="utf-8") as f:
            html = f.read()
    except Exception as e:
        print(f"Error reading file: {e}")
        return

    print(f"Content length: {len(html)}")
    
    print("Converting to Markdown...")
    try:
        markdown = html_to_markdown(html)
        print(f"Conversion successful. Markdown length: {len(markdown)}")
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(markdown)
        print(f"Written to {output_path}")
        
    except Exception as e:
        print("Error converting to markdown:")
        print(e)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
