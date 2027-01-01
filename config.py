"""
Configuration file for Surya OCR Pipeline
"""
import os
from pathlib import Path

# Configure Surya OCR to use llama.cpp backend (runs locally, no Docker/OpenAI needed)
os.environ.setdefault("SURYA_INFERENCE_BACKEND", "llamacpp")

# Base directories
BASE_DIR = Path(__file__).parent
INPUT_DIR = BASE_DIR / "input_pdfs"
OUTPUT_DIR = BASE_DIR / "extracted_texts"
LOGS_DIR = BASE_DIR / "logs"
METADATA_DIR = BASE_DIR / "metadata"

# Create directories if they don't exist
INPUT_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
METADATA_DIR.mkdir(exist_ok=True)

# OCR Configuration
OCR_CONFIG = {
    # Supported languages for Surya OCR
    # Surya supports 90+ languages including Sanskrit, Hindi, English
    "languages": ["en", "hi", "sa"],  # English, Hindi, Sanskrit
    
    # Image preprocessing
    "dpi": 300,  # DPI for PDF to image conversion
    "image_format": "PNG",
    
    # Batch processing
    "batch_size": 4,  # Process N pages at once
    
    # Output format
    "output_format": "txt",  # txt, json, or both
    "include_confidence": True,  # Include confidence scores in JSON output
}

# File naming convention
# Format: {book_id}_{book_name}_{page_num}.txt
NAMING_PATTERN = "{book_id}_{sanitized_name}_page_{page_num:04d}.{ext}"

# Metadata CSV columns
METADATA_COLUMNS = [
    "book_id",
    "book_name",
    "page_number",
    "output_file",
    "extraction_date",
    "languages_detected",
    "page_confidence_score",
    "processing_time_seconds",
    "status"
]

# Logging
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
