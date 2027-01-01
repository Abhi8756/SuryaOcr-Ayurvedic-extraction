"""
Batch processing script for multiple PDFs
"""

import sys
import json
from pathlib import Path
from typing import List, Dict
import pandas as pd

from ocr_pipeline import SuryaOCRPipeline
from config import INPUT_DIR, METADATA_DIR


def load_book_manifest(manifest_path: str) -> List[Dict]:
    """
    Load book manifest from JSON file
    
    Expected format:
    [
        {
            "book_id": "BK001",
            "book_name": "Charaka Samhita",
            "pdf_file": "charaka_samhita.pdf"
        },
        ...
    ]
    """
    with open(manifest_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def process_batch(manifest_path: str):
    """Process multiple PDFs from manifest file"""
    
    print("=" * 80)
    print("BATCH OCR PROCESSING")
    print("=" * 80)
    
    # Load manifest
    books = load_book_manifest(manifest_path)
    print(f"\nLoaded {len(books)} books from manifest")
    
    results = []
    
    for idx, book in enumerate(books, 1):
        book_id = book["book_id"]
        book_name = book["book_name"]
        pdf_file = book["pdf_file"]
        
        # Construct PDF path
        pdf_path = INPUT_DIR / pdf_file
        
        print(f"\n[{idx}/{len(books)}] Processing: {book_name} (ID: {book_id})")
        print("-" * 80)
        
        try:
            pipeline = SuryaOCRPipeline(book_id, book_name, str(pdf_path))
            success = pipeline.process()
            
            results.append({
                "book_id": book_id,
                "book_name": book_name,
                "status": "success" if success else "failed",
                "error": None
            })
            
        except Exception as e:
            print(f"ERROR: Failed to process {book_name}: {e}")
            results.append({
                "book_id": book_id,
                "book_name": book_name,
                "status": "failed",
                "error": str(e)
            })
    
    # Save batch summary
    summary_file = METADATA_DIR / "batch_summary.csv"
    df = pd.DataFrame(results)
    df.to_csv(summary_file, index=False, encoding='utf-8')
    
    print("\n" + "=" * 80)
    print("BATCH PROCESSING COMPLETE")
    print("=" * 80)
    print(f"\nTotal books: {len(books)}")
    print(f"Successful: {sum(1 for r in results if r['status'] == 'success')}")
    print(f"Failed: {sum(1 for r in results if r['status'] == 'failed')}")
    print(f"\nSummary saved to: {summary_file}")


def main():
    """
    Main entry point for batch processing
    Usage: python batch_process.py <manifest.json>
    """
    if len(sys.argv) != 2:
        print("Usage: python batch_process.py <manifest.json>")
        print("Example: python batch_process.py books_manifest.json")
        sys.exit(1)
    
    manifest_path = sys.argv[1]
    process_batch(manifest_path)


if __name__ == "__main__":
    main()
