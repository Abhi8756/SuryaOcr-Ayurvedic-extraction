"""
Simple OCR script using the existing working Surya OCR setup
"""
import sys
import os
import json
from pathlib import Path
from datetime import datetime
import pandas as pd

# Add the working Surya OCR to path
sys.path.insert(0, r"D:\Surya OCR")

from ocr_worker import process_ocr

# Import our config
from config import OUTPUT_DIR, METADATA_DIR, NAMING_PATTERN, METADATA_COLUMNS


def simple_log_callback(message, msg_type):
    """Simple logging callback"""
    print(f"[{msg_type.upper()}] {message}")


def simple_progress_callback(progress):
    """Simple progress callback"""
    if progress % 10 == 0:
        print(f"Progress: {progress}%")


def simple_results_callback(text, error=None):
    """Results callback - stores results"""
    if error:
        print(f"ERROR: {error}")
    else:
        print(f"OCR completed! Extracted {len(text)} characters")


def sanitize_filename(filename: str) -> str:
    """Remove/replace invalid characters from filename"""
    import re
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    sanitized = sanitized.replace(' ', '_')
    return sanitized[:100]


def process_single_pdf(book_id: str, book_name: str, pdf_path: str, languages: list = None):
    """Process a single PDF using the existing Surya OCR worker"""
    
    if languages is None:
        languages = ["en", "hi", "sa"]
    
    print("=" * 80)
    print(f"Processing: {book_name} (ID: {book_id})")
    print(f"PDF: {pdf_path}")
    print("=" * 80)
    
    # Create book output directory
    sanitized_name = sanitize_filename(book_name)
    book_output_dir = OUTPUT_DIR / f"{book_id}_{sanitized_name}"
    book_output_dir.mkdir(exist_ok=True, parents=True)
    
    # Process the PDF
    start_time = datetime.now()
    
    # We'll capture the output by modifying the worker's output location
    # For now, let's just call it
    process_ocr(
        file_path=pdf_path,
        languages=languages,
        progress_callback=simple_progress_callback,
        log_callback=simple_log_callback,
        results_callback=simple_results_callback
    )
    
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    print("=" * 80)
    print(f"Processing completed in {duration:.2f} seconds")
    print(f"Check output in: D:\\Surya OCR\\ocr_outputs\\")
    print("=" * 80)
    
    # Note: The existing worker saves to D:\Surya OCR\ocr_outputs\
    # We would need to move/copy files to our structured output
    print("\nNote: Output is in D:\\Surya OCR\\ocr_outputs\\")
    print("You may want to organize it into the book structure manually or we can enhance this script.")


def main():
    """Main entry point"""
    if len(sys.argv) != 4:
        print("Usage: python ocr_simple.py <book_id> <book_name> <pdf_path>")
        print("Example: python ocr_simple.py AYU001 'Charaka Samhita' 'input_pdfs/charaka.pdf'")
        sys.exit(1)
    
    book_id = sys.argv[1]
    book_name = sys.argv[2]
    pdf_path = sys.argv[3]
    
    process_single_pdf(book_id, book_name, pdf_path)


if __name__ == "__main__":
    main()
