"""
Direct OCR processing with Windows error handling
"""
import sys
import os
import time

# FORCE llamacpp backend BEFORE any Surya imports
os.environ['SURYA_INFERENCE_BACKEND'] = 'llamacpp'

sys.path.insert(0, r"D:\Surya OCR")

# Monkey patch os.WNOHANG for Windows compatibility
if not hasattr(os, 'WNOHANG'):
    os.WNOHANG = 1

from pathlib import Path
from PIL import Image
import pymupdf as fitz
from bs4 import BeautifulSoup

# Now import Surya after patch
from surya.inference import SuryaInferenceManager
from surya.recognition import RecognitionPredictor

def process_pdf_direct(pdf_path, book_id, book_name):
    """Process PDF directly with Surya"""
    
    print(f"Processing: {book_name} (ID: {book_id})")
    print(f"PDF: {pdf_path}")
    print("=" * 80)
    
    start_time = time.time()
    
    # Step 1: Convert PDF to images
    print("Converting PDF to images...")
    images = []
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    
    for i in range(total_pages):
        page = doc[i]
        pix = page.get_pixmap(dpi=150)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        images.append(img)
        if (i + 1) % 50 == 0:
            print(f"Loaded {i+1}/{total_pages} pages...")
    
    doc.close()
    print(f"Loaded all {total_pages} pages")
    
    # Step 2: Initialize Surya
    print("Loading Surya models...")
    manager = SuryaInferenceManager()
    predictor = RecognitionPredictor(manager)
    print("Models loaded")
    
    # Step 3: Run OCR
    print("Running OCR...")
    page_results = predictor(images, full_page=True)
    
    # Step 4: Extract text
    print("Extracting text...")
    all_text = []
    for idx, page in enumerate(page_results):
        page_text = []
        for block in page.blocks:
            if block.skipped:
                continue
            soup = BeautifulSoup(block.html or "", "html.parser")
            text = soup.get_text().strip()
            if text:
                page_text.append(text)
        
        page_content = "\n\n".join(page_text)
        all_text.append(f"--- Page {idx + 1} ---\n{page_content}")
        
        if (idx + 1) % 50 == 0:
            print(f"Processed {idx+1}/{total_pages} pages...")
    
    full_text = "\n\n".join(all_text)
    
    # Step 5: Save output
    output_dir = Path(r"D:\Surya OCR\ocr_outputs")
    output_file = output_dir / f"{book_id}_{book_name.replace(' ', '_')}_{int(time.time())}.txt"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(full_text)
    
    elapsed = time.time() - start_time
    
    print("=" * 80)
    print(f"SUCCESS! Processed {total_pages} pages in {elapsed:.1f} seconds")
    print(f"Output: {output_file}")
    print("=" * 80)
    
    return str(output_file), elapsed


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python ocr_direct.py <book_id> <book_name> <pdf_path>")
        sys.exit(1)
    
    book_id = sys.argv[1]
    book_name = sys.argv[2]
    pdf_path = sys.argv[3]
    
    try:
        output_file, elapsed = process_pdf_direct(pdf_path, book_id, book_name)
        
        # Auto-organize
        print("\nOrganizing output...")
        from organize_output import organize_ocr_output
        organize_ocr_output(book_id, book_name, output_file, elapsed)
        
        print("\n✓ COMPLETE!")
        
    except Exception as e:
        print(f"\n✗ FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
