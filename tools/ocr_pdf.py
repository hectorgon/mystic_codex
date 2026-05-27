import os
import sys
import re
import cv2
import numpy as np
import fitz  # PyMuPDF
from paddleocr import PaddleOCR
from tqdm import tqdm

def main():
    # Set environment variables to disable oneDNN/MKLDNN globally for CPU stability
    os.environ['FLAGS_use_mkldnn'] = '0'
    os.environ['FLAGS_use_onednn'] = '0'
    
    # Use relative paths from the repository root
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pdf_path = os.path.join(base_dir, "corpus", "Xiangpu- notes on fragrance.pdf")
    output_path = os.path.join(base_dir, "corpus", "Xiangpu- notes on fragrance_raw.md")
    
    if not os.path.exists(pdf_path):
        print(f"Error: Could not find PDF at {pdf_path}")
        sys.exit(1)
        
    print("Checking for already processed pages in output file...")
    processed_pages = set()
    if os.path.exists(output_path):
        try:
            with open(output_path, "r", encoding="utf-8") as f:
                content = f.read()
                matches = re.findall(r"^## Page (\d+)", content, re.MULTILINE)
                for m in matches:
                    processed_pages.add(int(m))
            print(f"Found {len(processed_pages)} pages already processed in {output_path}")
        except Exception as e:
            print(f"Warning: Could not read existing output file: {e}")

    # Open PDF
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    print(f"PDF opened. Total pages: {total_pages}")
    
    # Check if there are pages left to process
    pages_to_process = [p for p in range(total_pages) if (p + 1) not in processed_pages]
    if not pages_to_process:
        print("All pages have already been processed! Nothing to do.")
        sys.exit(0)
        
    print(f"Pages remaining to process: {len(pages_to_process)}")
    print("Initializing PaddleOCR for Chinese and English...")
    
    try:
        # Initializing PaddleOCR. Disabling GPU and MKLDNN to ensure stable execution on CPU.
        ocr = PaddleOCR(use_angle_cls=True, lang="ch", use_gpu=False, enable_mkldnn=False)
    except Exception as e:
        print(f"Error initializing PaddleOCR: {e}")
        sys.exit(1)

    print("\nStarting OCR processing...")
    
    # Process remaining pages
    for page_idx in tqdm(pages_to_process, desc="OCR Progress"):
        page_num = page_idx + 1
        try:
            # Load page and convert to image
            page = doc[page_idx]
            # Use 1.5x zoom matrix for clear resolution
            matrix = fitz.Matrix(1.5, 1.5)
            pix = page.get_pixmap(matrix=matrix)
            
            # Convert PyMuPDF pixmap to numpy array in BGR format for PaddleOCR
            img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            if pix.n == 4:
                img = cv2.cvtColor(img_np, cv2.COLOR_RGBA2BGR)
            else:
                img = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
            
            # Run PaddleOCR
            result = ocr.ocr(img, cls=True)
            
            page_lines = []
            if result and result[0]:
                for line in result[0]:
                    text = line[1][0]
                    page_lines.append(text)
            
            # Format text: join lines with newlines
            ocr_text = "\n".join(page_lines)
            
            # Append page results to output file immediately to save progress
            with open(output_path, "a", encoding="utf-8") as f:
                f.write(f"\n## Page {page_num}\n\n")
                f.write(ocr_text)
                f.write("\n")
                
        except Exception as e:
            print(f"\nError processing Page {page_num}: {e}")
            print("Stopping. You can run the script again to resume from this page.")
            sys.exit(1)

    print(f"\nSuccess! OCR text extraction completed.")
    print(f"Output saved to:\n{output_path}")

if __name__ == "__main__":
    main()
