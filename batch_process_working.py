"""
Batch processing script using the working Surya OCR setup
"""
import sys
import json
import time
from pathlib import Path
import pandas as pd

# Add the working Surya OCR to path
sys.path.insert(0, r"D:\Surya OCR")

from ocr_worker import process_ocr
from organize_output import organize_ocr_output
from config import INPUT_DIR, METADATA_DIR


def load_book_manifest(manifest_path: str):
    """Load book manifest from JSON file"""
    with open(manifest_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def process_single_book(book_id, book_name, pdf_path):
    """Process a single book"""
    print("\n" + "=" * 80)
    print(f"Processing: {book_name} (ID: {book_id})")
    print("=" * 80)
    
    full_text = None
    error = None
    
    def log_callback(message, msg_type):
        print(f"[{msg_type.upper()}] {message}")
    
    def progress_callback(progress):
        if progress % 20 == 0 or progress == 100:
            print(f"Progress: {progress}%")
    
    def results_callback(text, err=None):
        nonlocal full_text, error
        if err:
            error = err
        else:
            full_text = text
    
    start_time = time.time()
    
    # Run OCR
    process_ocr(
        file_path=str(pdf_path),
        languages=["en", "hi", "sa"],
        progress_callback=progress_callback,
        log_callback=log_callback,
        results_callback=results_callback
    )
    
    processing_time = time.time() - start_time
    
    if error or not full_text:
        print(f"ERROR: Failed to process {book_name}: {error}")
        return {"book_id": book_id, "book_name": book_name, "status": "failed", "error": str(error)}
    
    # Save the full text temporarily
    temp_output = Path(r"D:\Surya OCR\ocr_outputs")
    # Find the most recent output file
    output_files = sorted(temp_output.glob("*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    if output_files:
        latest_output = output_files[0]
        
        # Organize into our structure
        try:
            import shutil
            import re
            
            # Sanitize book name
            def sanitize_filename(filename: str) -> str:
                sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
                sanitized = sanitized.replace(' ', '_')
                return sanitized[:100]
            
            sanitized_name = sanitize_filename(book_name)
            
            # Save combined full file
            from config import OUTPUT_DIR
            book_output_dir = OUTPUT_DIR / f"{book_id}_{sanitized_name}"
            book_output_dir.mkdir(exist_ok=True, parents=True)
            
            combined_filename = f"{book_id}_{sanitized_name}_FULL.txt"
            combined_path = book_output_dir / combined_filename
            
            shutil.copy2(latest_output, combined_path)
            print(f"✓ Saved combined full text: {combined_filename} ({combined_path.stat().st_size} bytes)")
            
            # Then organize into pages
            organize_ocr_output(book_id, book_name, str(latest_output), processing_time)
            print(f"✓ Successfully processed {book_name}")
            return {"book_id": book_id, "book_name": book_name, "status": "success", "error": None}
        except Exception as e:
            print(f"ERROR organizing output: {e}")
            import traceback
            traceback.print_exc()
            return {"book_id": book_id, "book_name": book_name, "status": "failed", "error": str(e)}
    else:
        print("ERROR: Could not find output file")
        return {"book_id": book_id, "book_name": book_name, "status": "failed", "error": "No output file found"}


def process_batch(manifest_path: str):
    """Process multiple PDFs from manifest file"""
    
    print("=" * 80)
    print("BATCH OCR PROCESSING - Using Surya OCR")
    print("=" * 80)
    
    books = load_book_manifest(manifest_path)
    print(f"\nLoaded {len(books)} books from manifest")
    
    results = []
    
    for idx, book in enumerate(books, 1):
        book_id = book["book_id"]
        book_name = book["book_name"]
        pdf_file = book["pdf_file"]
        
        pdf_path = INPUT_DIR / pdf_file
        
        if not pdf_path.exists():
            print(f"\nERROR: PDF not found: {pdf_path}")
            results.append({
                "book_id": book_id,
                "book_name": book_name,
                "status": "failed",
                "error": f"PDF not found: {pdf_file}"
            })
            continue
        
        print(f"\n[{idx}/{len(books)}] Processing: {book_name}")
        result = process_single_book(book_id, book_name, pdf_path)
        results.append(result)
    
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
    if len(sys.argv) != 2:
        print("Usage: python batch_process_working.py <manifest.json>")
        print("Example: python batch_process_working.py books_manifest.json")
        sys.exit(1)
    
    manifest_path = sys.argv[1]
    process_batch(manifest_path)


if __name__ == "__main__":
    main()
