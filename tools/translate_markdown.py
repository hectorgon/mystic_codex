import os
import sys
import re
import time
from google import genai
from google.genai import types
from tqdm import tqdm

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is not set.")
        print("Please set it by running: $env:GEMINI_API_KEY='your_api_key'")
        sys.exit(1)

    # Initialize Gemini client
    client = genai.Client()
    
    # Use relative paths from the repository root
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    input_path = os.path.join(base_dir, "corpus", "Xiangpu- notes on fragrance_raw.md")
    output_path = os.path.join(base_dir, "corpus", "Xiangpu- notes on fragrance_translated.md")
    
    if not os.path.exists(input_path):
        print(f"Error: Could not find raw OCR file at {input_path}")
        sys.exit(1)
        
    print("Reading raw Chinese OCR file...")
    with open(input_path, "r", encoding="utf-8") as f:
        raw_content = f.read()
        
    # Split content by Page marker (e.g. ## Page X)
    parts = re.split(r"^## Page (\d+)", raw_content, flags=re.MULTILINE)
    pages = {}
    if len(parts) > 1:
        for i in range(1, len(parts), 2):
            page_num = int(parts[i])
            page_text = parts[i+1].strip()
            pages[page_num] = page_text
            
    print(f"Parsed {len(pages)} pages from the raw OCR file.")
    
    if not pages:
        print("Error: No pages found in raw file. Make sure they are marked with '## Page X'.")
        sys.exit(1)
        
    # Check for already completed translated pages
    completed_pages = set()
    if os.path.exists(output_path):
        try:
            with open(output_path, "r", encoding="utf-8") as f:
                translated_content = f.read()
                matches = re.findall(r"^## Page (\d+)", translated_content, re.MULTILINE)
                for m in matches:
                    completed_pages.add(int(m))
            print(f"Found {len(completed_pages)} pages already translated in {output_path}")
        except Exception as e:
            print(f"Warning: Could not read existing translation file: {e}")
            
    # Filter pages to process
    pages_to_translate = sorted([p for p in pages.keys() if p not in completed_pages])
    
    if not pages_to_translate:
        print("All pages have already been translated! Nothing to do.")
        sys.exit(0)
        
    print(f"Pages remaining to translate: {len(pages_to_translate)}")
    print("Starting page-by-page translation using gemini-2.5-pro...")
    
    # Initialize the output file with a header if it doesn't exist
    if not os.path.exists(output_path):
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("# Xiangpu - Notes on Fragrance (English Translation)\n\n")
            f.write("Translated from classical Chinese OCR text page-by-page using Gemini 2.5 Pro.\n")
            
    # Loop and translate
    for page_num in tqdm(pages_to_translate, desc="Translating Pages"):
        page_text = pages[page_num]
        
        # Skip empty pages
        if not page_text:
            print(f"\nSkipping Page {page_num} (Empty)")
            with open(output_path, "a", encoding="utf-8") as f:
                f.write(f"\n## Page {page_num}\n\n[Empty Page]\n")
            continue
            
        prompt = f"""
You are an expert translator specializing in classical Chinese literature, history, and classical botanical/fragrance terminology.
Please translate the following raw OCR text (from Page {page_num} of a historical Chinese book on fragrance called "Xiangpu" 香谱) into high-quality, readable English.

Follow these rules:
1. Translate classical terms, ingredients (like 沉香 - agarwood, 麝香 - musk, 檀香 - sandalwood, 乳香 - frankincense, 丁香 - clove, etc.), and recipes accurately, preserving their meaningful context.
2. If some words are OCR typos or illegible, translate them to the best of your ability, or represent them as [illegible/typo] if they make no sense.
3. Preserve any structural layout (like lists, headings, or recipes) in clear English Markdown.
4. Output ONLY the translated English text. Do not include any translator notes, intro text, or outro text.

Raw Chinese OCR Text for Page {page_num}:
---
{page_text}
---
"""
        try:
            # We use gemini-2.5-pro as requested
            response = client.models.generate_content(
                model="gemini-2.5-pro",
                contents=[prompt]
            )
            
            translation = response.text.strip()
            
            # Append translated page results to output file
            with open(output_path, "a", encoding="utf-8") as f:
                f.write(f"\n## Page {page_num}\n\n")
                f.write(translation)
                f.write("\n")
                
            # Add a slight delay to respect rate limits
            time.sleep(1)
            
        except Exception as e:
            print(f"\nError translating Page {page_num}: {e}")
            print("Stopping. You can run the script again to resume from this page.")
            sys.exit(1)
            
    print(f"\nSuccess! All pages translated successfully.")
    print(f"English translation saved to:\n{output_path}")

if __name__ == "__main__":
    main()
