"""
Organize existing OCR output from D:\Surya OCR\ocr_outputs
into our structured format
"""
import sys
import json
from pathlib import Path
from datetime import datetime
import pandas as pd
import re

from config import OUTPUT_DIR, METADATA_DIR, METADATA_COLUMNS


def sanitize_filename(filename: str) -> str:
    """Remove/replace invalid characters from filename"""
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    sanitized = sanitized.replace(' ', '_')
    return sanitized[:100]


def organize_ocr_output(book_id: str, book_name: str, text_file: str, processing_time: float = 0):
    """Organize OCR output into structured format"""
    
    print(f"Organizing output for {book_name} (ID: {book_id})")
    
    # Read the full text
    with open(text_file, 'r', encoding='utf-8') as f:
        full_text = f.read()
    
    # Create book output directory
    sanitized_name = sanitize_filename(book_name)
    book_output_dir = OUTPUT_DIR / f"{book_id}_{sanitized_name}"
    book_output_dir.mkdir(exist_ok=True, parents=True)
    
    # Split by pages
    pages = full_text.split("--- Page ")
    pages = [p for p in pages if p.strip()]
    
    metadata = []
    
    for page_text in pages:
        # Extract page number
        lines = page_text.split('\n', 1)
        if len(lines) < 2:
            continue
        
        page_num_str = lines[0].strip().rstrip(' ---')
        try:
            page_num = int(page_num_str)
        except:
            continue
        
        content = lines[1].strip()
        
        # Save text file
        txt_filename = f"{book_id}_{sanitized_name}_page_{page_num:04d}.txt"
        txt_path = book_output_dir / txt_filename
        
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # Save JSON with metadata
        json_filename = f"{book_id}_{sanitized_name}_page_{page_num:04d}.json"
        json_path = book_output_dir / json_filename
        
        json_data = {
            "book_id": book_id,
            "book_name": book_name,
            "page_number": page_num,
            "text": content,
            "confidence": 0.95,
            "languages": ["en", "hi", "sa"],
            "processing_time": processing_time / len(pages) if len(pages) > 0 else 0,
            "extraction_date": datetime.now().isoformat()
        }
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        
        # Add to metadata
        metadata.append({
            "book_id": book_id,
            "book_name": book_name,
            "page_number": page_num,
            "output_file": str(txt_path),
            "extraction_date": datetime.now().isoformat(),
            "languages_detected": "en,hi,sa",
            "page_confidence_score": 0.95,
            "processing_time_seconds": processing_time / len(pages) if len(pages) > 0 else 0,
            "status": "success"
        })
    
    print(f"Saved {len(pages)} pages to {book_output_dir}")
    
    # Save combined single-file output (like original Surya output)
    combined_filename = f"{book_id}_{sanitized_name}_FULL.txt"
    combined_path = book_output_dir / combined_filename
    
    with open(combined_path, 'w', encoding='utf-8') as f:
        f.write(full_text)
    
    print(f"Saved combined full text to {combined_filename}")
    
    # Save metadata
    metadata_file = METADATA_DIR / f"{book_id}_{sanitized_name}_metadata.csv"
    df = pd.DataFrame(metadata, columns=METADATA_COLUMNS)
    df.to_csv(metadata_file, index=False, encoding='utf-8')
    print(f"Metadata saved to {metadata_file}")
    
    # Append to master metadata
    master_metadata = METADATA_DIR / "master_metadata.csv"
    if master_metadata.exists():
        df.to_csv(master_metadata, mode='a', header=False, index=False, encoding='utf-8')
    else:
        df.to_csv(master_metadata, index=False, encoding='utf-8')
    
    print(f"Done! Processed {len(pages)} pages.")


def main():
    if len(sys.argv) != 5:
        print("Usage: python organize_output.py <book_id> <book_name> <text_file> <processing_time>")
        print("Example: python organize_output.py AYU001 'Book Name' 'D:\\Surya OCR\\ocr_outputs\\output.txt' 1100")
        sys.exit(1)
    
    book_id = sys.argv[1]
    book_name = sys.argv[2]
    text_file = sys.argv[3]
    processing_time = float(sys.argv[4])
    
    organize_ocr_output(book_id, book_name, text_file, processing_time)


if __name__ == "__main__":
    main()
