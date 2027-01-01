"""
Working OCR Pipeline using the existing D:\Surya OCR setup
Processes PDFs and organizes output with book IDs and metadata
"""
import sys
import os
import json
import shutil
from pathlib import Path
from datetime import datetime
import pandas as pd
import re

# Add the working Surya OCR to path
sys.path.insert(0, r"D:\Surya OCR")

from ocr_worker import process_ocr

# Import our config
from config import OUTPUT_DIR, METADATA_DIR, NAMING_PATTERN, METADATA_COLUMNS


class OCRPipeline:
    def __init__(self, book_id: str, book_name: str, pdf_path: str):
        self.book_id = book_id
        self.book_name = book_name
        self.pdf_path = Path(pdf_path)
        self.sanitized_name = self._sanitize_filename(book_name)
        
        # Create book output directory
        self.book_output_dir = OUTPUT_DIR / f"{self.book_id}_{self.sanitized_name}"
        self.book_output_dir.mkdir(exist_ok=True, parents=True)
        
        # Metadata
        self.metadata = []
        self.full_text = None
        self.processing_time = 0
        
        print(f"Initialized pipeline for Book ID: {book_id}, Name: {book_name}")
    
    def _sanitize_filename(self, filename: str) -> str:
        """Remove/replace invalid characters from filename"""
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
        sanitized = sanitized.replace(' ', '_')
        return sanitized[:100]
    
    def _log_callback(self, message, msg_type):
        """Logging callback"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [{msg_type.upper()}] {message}")
    
    def _progress_callback(self, progress):
        """Progress callback"""
        if progress % 20 == 0 or progress == 100:
            print(f"Progress: {progress}%")
    
    def _results_callback(self, text, error=None):
        """Results callback"""
        if error:
            print(f"ERROR: {error}")
            self.full_text = None
        else:
            self.full_text = text
            print(f"OCR completed! Extracted {len(text)} characters from {len(text.split('--- Page'))-1} pages")
    
    def process(self):
        """Main processing method"""
        print("=" * 80)
        print(f"Starting OCR Pipeline for {self.book_name} (ID: {self.book_id})")
        print("=" * 80)
        
        start_time = datetime.now()
        
        # Run OCR using the working Surya setup
        process_ocr(
            file_path=str(self.pdf_path),
            languages=["en", "hi", "sa"],  # English, Hindi, Sanskrit
            progress_callback=self._progress_callback,
            log_callback=self._log_callback,
            results_callback=self._results_callback
        )
        
        end_time = datetime.now()
        self.processing_time = (end_time - start_time).total_seconds()
        
        if self.full_text is None:
            print("ERROR: OCR failed!")
            return False
        
        # Save organized output
        self._save_organized_output()
        
        # Save metadata
        self._save_metadata()
        
        print("=" * 80)
        print(f"Pipeline completed successfully in {self.processing_time:.2f} seconds")
        print(f"Output directory: {self.book_output_dir}")
        print("=" * 80)
        
        return True
    
    def _save_organized_output(self):
        """Save output in organized structure"""
        print("Organizing output files...")
        
        # Split by pages
        pages = self.full_text.split("--- Page ")
        pages = [p for p in pages if p.strip()]  # Remove empty
        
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
            txt_filename = f"{self.book_id}_{self.sanitized_name}_page_{page_num:04d}.txt"
            txt_path = self.book_output_dir / txt_filename
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Save JSON with metadata
            json_filename = f"{self.book_id}_{self.sanitized_name}_page_{page_num:04d}.json"
            json_path = self.book_output_dir / json_filename
            
            json_data = {
                "book_id": self.book_id,
                "book_name": self.book_name,
                "page_number": page_num,
                "text": content,
                "confidence": 0.95,  # Surya doesn't provide per-page confidence
                "languages": ["en", "hi", "sa"],
                "processing_time": self.processing_time / len(pages),
                "extraction_date": datetime.now().isoformat()
            }
            
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            
            # Add to metadata
            self.metadata.append({
                "book_id": self.book_id,
                "book_name": self.book_name,
                "page_number": page_num,
                "output_file": str(txt_path),
                "extraction_date": datetime.now().isoformat(),
                "languages_detected": "en,hi,sa",
                "page_confidence_score": 0.95,
                "processing_time_seconds": self.processing_time / len(pages),
                "status": "success"
            })
        
        print(f"Saved {len(pages)} pages to {self.book_output_dir}")
    
    def _save_metadata(self):
        """Save metadata to CSV"""
        metadata_file = METADATA_DIR / f"{self.book_id}_{self.sanitized_name}_metadata.csv"
        
        df = pd.DataFrame(self.metadata, columns=METADATA_COLUMNS)
        df.to_csv(metadata_file, index=False, encoding='utf-8')
        print(f"Metadata saved to {metadata_file}")
        
        # Append to master metadata
        master_metadata = METADATA_DIR / "master_metadata.csv"
        if master_metadata.exists():
            df.to_csv(master_metadata, mode='a', header=False, index=False, encoding='utf-8')
        else:
            df.to_csv(master_metadata, index=False, encoding='utf-8')


def main():
    """Main entry point"""
    if len(sys.argv) != 4:
        print("Usage: python ocr_pipeline_working.py <book_id> <book_name> <pdf_path>")
        print("Example: python ocr_pipeline_working.py AYU001 'Charaka Samhita' 'input_pdfs/charaka.pdf'")
        sys.exit(1)
    
    book_id = sys.argv[1]
    book_name = sys.argv[2]
    pdf_path = sys.argv[3]
    
    pipeline = OCRPipeline(book_id, book_name, pdf_path)
    success = pipeline.process()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
