"""
Surya OCR Pipeline for Multi-language Text Extraction
Supports Sanskrit, Hindi, English, and other languages
"""

import os
import sys
import json
import logging
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional
import re

import pymupdf as fitz  # PyMuPDF
from PIL import Image
import pandas as pd
from tqdm import tqdm
from bs4 import BeautifulSoup

# Surya OCR imports
from surya.inference import SuryaInferenceManager
from surya.recognition import RecognitionPredictor

from config import (
    INPUT_DIR, OUTPUT_DIR, LOGS_DIR, METADATA_DIR,
    OCR_CONFIG, NAMING_PATTERN, METADATA_COLUMNS,
    LOG_LEVEL, LOG_FORMAT
)


class SuryaOCRPipeline:
    """
    OCR Pipeline for extracting text from multi-language PDFs
    """
    
    def __init__(self, book_id: str, book_name: str, pdf_path: str):
        """
        Initialize the OCR pipeline
        
        Args:
            book_id: Unique identifier for the book
            book_name: Name of the book
            pdf_path: Path to the PDF file
        """
        self.book_id = book_id
        self.book_name = book_name
        self.pdf_path = Path(pdf_path)
        self.sanitized_name = self._sanitize_filename(book_name)
        
        # Setup logging
        self.logger = self._setup_logging()
        
        # Validate PDF exists
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")
        
        # Create book-specific output directory
        self.book_output_dir = OUTPUT_DIR / f"{self.book_id}_{self.sanitized_name}"
        self.book_output_dir.mkdir(exist_ok=True)
        
        # Metadata tracking
        self.metadata_records = []
        
        # Load Surya models (lazy loading)
        self.inference_manager = None
        self.rec_predictor = None
        
        self.logger.info(f"Initialized pipeline for Book ID: {book_id}, Name: {book_name}")
    
    def _sanitize_filename(self, filename: str) -> str:
        """Remove/replace invalid characters from filename"""
        # Remove invalid characters
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
        # Replace spaces with underscores
        sanitized = sanitized.replace(' ', '_')
        # Limit length
        return sanitized[:100]
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        log_file = LOGS_DIR / f"{self.book_id}_{self.sanitized_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logger = logging.getLogger(f"OCR_{self.book_id}")
        logger.setLevel(LOG_LEVEL)
        
        # File handler
        fh = logging.FileHandler(log_file, encoding='utf-8')
        fh.setLevel(LOG_LEVEL)
        fh.setFormatter(logging.Formatter(LOG_FORMAT))
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(LOG_LEVEL)
        ch.setFormatter(logging.Formatter(LOG_FORMAT))
        
        logger.addHandler(fh)
        logger.addHandler(ch)
        
        return logger
    
    def _load_models(self):
        """Load Surya OCR models (inference manager and recognition predictor)"""
        if self.inference_manager is None:
            self.logger.info("Loading Surya Inference Manager...")
            self.inference_manager = SuryaInferenceManager()
        
        if self.rec_predictor is None:
            self.logger.info("Loading Surya Recognition Predictor...")
            self.rec_predictor = RecognitionPredictor(self.inference_manager)
        
        self.logger.info("Models loaded successfully")
    
    def _pdf_to_images(self, pdf_path: Path) -> List[Tuple[int, Image.Image]]:
        """
        Convert PDF pages to images
        
        Returns:
            List of tuples (page_number, PIL.Image)
        """
        self.logger.info(f"Converting PDF to images: {pdf_path}")
        images = []
        
        try:
            pdf_document = fitz.open(pdf_path)
            total_pages = len(pdf_document)
            
            self.logger.info(f"Total pages: {total_pages}")
            
            for page_num in range(total_pages):
                page = pdf_document[page_num]
                
                # Render page to image at specified DPI
                mat = fitz.Matrix(OCR_CONFIG["dpi"] / 72, OCR_CONFIG["dpi"] / 72)
                pix = page.get_pixmap(matrix=mat)
                
                # Convert to PIL Image
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                images.append((page_num + 1, img))  # 1-indexed page numbers
            
            pdf_document.close()
            self.logger.info(f"Converted {total_pages} pages to images")
            
        except Exception as e:
            self.logger.error(f"Error converting PDF to images: {e}")
            raise
        
        return images
    
    def _run_ocr_on_images(self, images: List[Tuple[int, Image.Image]]) -> List[Dict]:
        """
        Run Surya OCR on images
        
        Returns:
            List of OCR results with metadata
        """
        self.logger.info(f"Running OCR on {len(images)} pages...")
        self._load_models()
        
        results = []
        
        # Process in batches
        batch_size = OCR_CONFIG["batch_size"]
        
        for i in tqdm(range(0, len(images), batch_size), desc="OCR Processing"):
            batch = images[i:i + batch_size]
            page_numbers = [page_num for page_num, _ in batch]
            batch_images = [img for _, img in batch]
            
            start_time = time.time()
            
            try:
                # Run Surya OCR with Recognition Predictor
                page_results = self.rec_predictor(batch_images, full_page=True)
                
                processing_time = time.time() - start_time
                
                # Process results
                for page_num, page in zip(page_numbers, page_results):
                    # Extract text from all blocks
                    page_text = []
                    total_confidence = 0
                    block_count = 0
                    
                    for block in page.blocks:
                        if block.skipped:
                            continue
                        # block.html contains the HTML output. Clean it to plain text.
                        soup = BeautifulSoup(block.html or "", "html.parser")
                        text = soup.get_text().strip()
                        if text:
                            page_text.append(text)
                        
                        # Track confidence if available
                        if hasattr(block, 'confidence') and block.confidence is not None:
                            total_confidence += block.confidence
                            block_count += 1
                    
                    full_text = "\n\n".join(page_text)
                    avg_confidence = total_confidence / block_count if block_count > 0 else 0.95
                    
                    results.append({
                        "page_number": page_num,
                        "text": full_text,
                        "confidence": avg_confidence,
                        "languages": OCR_CONFIG["languages"],
                        "processing_time": processing_time / len(batch),
                        "status": "success"
                    })
                    
                    self.logger.info(f"Page {page_num}: Extracted {len(page_text)} blocks, confidence: {avg_confidence:.2f}")
                
            except Exception as e:
                self.logger.error(f"Error processing batch starting at page {page_numbers[0]}: {e}")
                # Add error records for failed pages
                for page_num in page_numbers:
                    results.append({
                        "page_number": page_num,
                        "text": "",
                        "confidence": 0.0,
                        "languages": OCR_CONFIG["languages"],
                        "processing_time": 0.0,
                        "status": f"error: {str(e)}"
                    })
        
        return results
    
    def _save_results(self, results: List[Dict]):
        """Save OCR results to files"""
        self.logger.info("Saving OCR results...")
        
        for result in results:
            page_num = result["page_number"]
            text = result["text"]
            
            # Generate filename
            output_filename = NAMING_PATTERN.format(
                book_id=self.book_id,
                sanitized_name=self.sanitized_name,
                page_num=page_num,
                ext="txt"
            )
            output_path = self.book_output_dir / output_filename
            
            # Save text file
            try:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                
                # Save JSON if configured
                if OCR_CONFIG["include_confidence"]:
                    json_filename = output_filename.replace('.txt', '.json')
                    json_path = self.book_output_dir / json_filename
                    
                    with open(json_path, 'w', encoding='utf-8') as f:
                        json.dump({
                            "book_id": self.book_id,
                            "book_name": self.book_name,
                            "page_number": page_num,
                            "text": text,
                            "confidence": result["confidence"],
                            "languages": result["languages"],
                            "processing_time": result["processing_time"],
                            "extraction_date": datetime.now().isoformat()
                        }, f, ensure_ascii=False, indent=2)
                
                # Add to metadata
                self.metadata_records.append({
                    "book_id": self.book_id,
                    "book_name": self.book_name,
                    "page_number": page_num,
                    "output_file": str(output_path),
                    "extraction_date": datetime.now().isoformat(),
                    "languages_detected": ",".join(result["languages"]),
                    "page_confidence_score": result["confidence"],
                    "processing_time_seconds": result["processing_time"],
                    "status": result["status"]
                })
                
            except Exception as e:
                self.logger.error(f"Error saving page {page_num}: {e}")
        
        self.logger.info(f"Saved {len(results)} pages to {self.book_output_dir}")
    
    def _save_metadata(self):
        """Save metadata to CSV"""
        metadata_file = METADATA_DIR / f"{self.book_id}_{self.sanitized_name}_metadata.csv"
        
        try:
            df = pd.DataFrame(self.metadata_records, columns=METADATA_COLUMNS)
            df.to_csv(metadata_file, index=False, encoding='utf-8')
            self.logger.info(f"Metadata saved to {metadata_file}")
            
            # Also append to master metadata file
            master_metadata = METADATA_DIR / "master_metadata.csv"
            if master_metadata.exists():
                df.to_csv(master_metadata, mode='a', header=False, index=False, encoding='utf-8')
            else:
                df.to_csv(master_metadata, index=False, encoding='utf-8')
            
        except Exception as e:
            self.logger.error(f"Error saving metadata: {e}")
    
    def process(self):
        """Main processing pipeline"""
        self.logger.info("=" * 80)
        self.logger.info(f"Starting OCR Pipeline for {self.book_name} (ID: {self.book_id})")
        self.logger.info("=" * 80)
        
        start_time = time.time()
        
        try:
            # Step 1: Convert PDF to images
            images = self._pdf_to_images(self.pdf_path)
            
            # Step 2: Run OCR
            results = self._run_ocr_on_images(images)
            
            # Step 3: Save results
            self._save_results(results)
            
            # Step 4: Save metadata
            self._save_metadata()
            
            total_time = time.time() - start_time
            
            self.logger.info("=" * 80)
            self.logger.info(f"Pipeline completed successfully in {total_time:.2f} seconds")
            self.logger.info(f"Total pages processed: {len(results)}")
            self.logger.info(f"Output directory: {self.book_output_dir}")
            self.logger.info("=" * 80)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Pipeline failed: {e}")
            raise
        
        finally:
            # Cleanup if needed
            pass


def main():
    """
    Main entry point for the OCR pipeline
    Usage: python ocr_pipeline.py <book_id> <book_name> <pdf_path>
    """
    if len(sys.argv) != 4:
        print("Usage: python ocr_pipeline.py <book_id> <book_name> <pdf_path>")
        print("Example: python ocr_pipeline.py BK001 'Charaka Samhita' './input_pdfs/charaka.pdf'")
        sys.exit(1)
    
    book_id = sys.argv[1]
    book_name = sys.argv[2]
    pdf_path = sys.argv[3]
    
    # Create and run pipeline
    pipeline = SuryaOCRPipeline(book_id, book_name, pdf_path)
    pipeline.process()


if __name__ == "__main__":
    main()
