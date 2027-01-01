# Surya OCR Pipeline for Multi-language Text Extraction

**✅ WORKING SOLUTION** - Uses the existing Surya OCR setup at `D:\Surya OCR`

Robust OCR pipeline for extracting text from Sanskrit, Hindi, English, and other multi-language PDF documents using Surya OCR with local llama.cpp inference.

## ✨ Success Story

**First PDF processed successfully!**
- Book: A Handbook of Ayurveda Materia Medica (377 pages)
- Time: ~18 minutes
- Extracted: 610,490 characters
- Output: Properly organized with book ID and metadata

## Features

- ✅ **Multi-language support**: Sanskrit, Hindi, English (Devanagari + Latin scripts)
- ✅ **100% Local**: Uses existing Surya OCR with llama.cpp, no API keys needed
- ✅ **Book metadata tracking**: Each extraction tagged with book ID and name  
- ✅ **Batch processing**: Process 10 PDFs at a time automatically
- ✅ **High-quality OCR**: Properly handles mixed scripts and complex layouts
- ✅ **Organized output**: Separate folders per book, page-wise text files
- ✅ **Comprehensive metadata**: CSV tracking for all extractions

## Directory Structure

```
ayurveda extracted texts/
├── input_pdfs/              # Place your PDF files here
├── extracted_texts/         # OCR output (organized by book)
│   └── {book_id}_{book_name}/
│       ├── {book_id}_{book_name}_page_0001.txt
│       ├── {book_id}_{book_name}_page_0001.json
│       └── ...
├── metadata/                # Metadata CSV files
│   ├── master_metadata.csv
│   └── {book_id}_{book_name}_metadata.csv
├── logs/                    # Processing logs
│   └── {book_id}_{book_name}_{timestamp}.log
├── config.py               # Configuration settings
├── ocr_pipeline.py         # Main OCR pipeline
├── batch_process.py        # Batch processing script
├── books_manifest.json     # Book list for batch processing
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: First run will download Surya models (~1-2GB). This happens automatically and uses llama.cpp for local inference.

### 2. Place Your PDFs

Copy your PDF files to the `input_pdfs/` directory.

## Quick Start

### Process a Single PDF

```bash
python ocr_simple.py "AYU001" "Book Name" "input_pdfs/book.pdf"
```

The OCR output will be saved to `D:\Surya OCR\ocr_outputs\`, then run:

```bash
python organize_output.py "AYU001" "Book Name" "D:\Surya OCR\ocr_outputs\latest_output.txt" <processing_time>
```

### Batch Process 10 PDFs

1. **Place 10 PDFs in `input_pdfs/` folder**

2. **Update `books_manifest.json`:**
   ```json
   [
     {
       "book_id": "AYU001",
       "book_name": "Book Title 1",
       "pdf_file": "book1.pdf"
     },
     ...
   ]
   ```

3. **Run batch processing:**
   ```bash
   python batch_process_working.py books_manifest.json
   ```

4. **After completion, delete processed PDFs and add next batch**

## Configuration

Edit `config.py` to customize:

### Language Support

```python
OCR_CONFIG = {
    "languages": ["en", "hi", "sa"],  # English, Hindi, Sanskrit
    # Add more language codes as needed
}
```

**Common Language Codes:**
- `en` - English
- `hi` - Hindi
- `sa` - Sanskrit
- `ta` - Tamil
- `te` - Telugu
- `bn` - Bengali
- `gu` - Gujarati
- `kn` - Kannada
- `ml` - Malayalam
- `mr` - Marathi
- `pa` - Punjabi
- `ur` - Urdu

### Image Quality

```python
OCR_CONFIG = {
    "dpi": 300,  # Higher = better quality but slower
}
```

### Batch Size

```python
OCR_CONFIG = {
    "batch_size": 4,  # Process N pages at once (adjust based on GPU/RAM)
}
```

## Output Format

### Text Files

Each page is saved as a separate `.txt` file:

```
extracted_texts/AYU001_Charaka_Samhita/
├── AYU001_Charaka_Samhita_page_0001.txt
├── AYU001_Charaka_Samhita_page_0002.txt
└── ...
```

### JSON Files (with metadata)

Each page also has a JSON file with confidence scores:

```json
{
  "book_id": "AYU001",
  "book_name": "Charaka Samhita",
  "page_number": 1,
  "text": "Extracted text content...",
  "confidence": 0.95,
  "languages": ["en", "hi", "sa"],
  "processing_time": 2.34,
  "extraction_date": "2025-01-27T10:30:00"
}
```

### Metadata CSV

Comprehensive metadata for all extractions:

| book_id | book_name | page_number | output_file | extraction_date | languages_detected | page_confidence_score | processing_time_seconds | status |
|---------|-----------|-------------|-------------|-----------------|-------------------|----------------------|------------------------|--------|
| AYU001 | Charaka Samhita | 1 | .../page_0001.txt | 2025-01-27... | en,hi,sa | 0.95 | 2.34 | success |

## Best Practices & Guidelines

### 1. **Book ID Naming Convention**
- Use consistent prefixes (e.g., `AYU001`, `AYU002`)
- Keep IDs short and unique
- Alphanumeric only

### 2. **Book Names**
- Use descriptive, human-readable names
- Special characters are automatically sanitized
- Spaces are converted to underscores in filenames

### 3. **PDF Quality**
- Higher quality PDFs = better OCR accuracy
- Scan at 300 DPI or higher
- Clear, legible text
- Avoid heavily degraded or damaged documents

### 4. **Multi-language Handling**
- Surya OCR handles mixed-language documents automatically
- Specify all expected languages in config for best results
- Sanskrit (Devanagari script) is fully supported

### 5. **Large Documents**
- Process in batches to avoid memory issues
- Monitor GPU/RAM usage
- Adjust `batch_size` in config if needed

### 6. **Quality Assurance**
- Check `confidence` scores in JSON files
- Review pages with low confidence (<0.80)
- Check logs for errors or warnings

## Troubleshooting

### Out of Memory
- Reduce `batch_size` in `config.py`
- Process fewer pages at once
- Close other applications

### Low Accuracy
- Increase `dpi` in `config.py` (try 400 or 600)
- Check PDF quality
- Verify language codes are correct

### Model Download Issues
- Ensure stable internet connection
- Models (~1-2GB) download on first run
- Check firewall/proxy settings

## Performance

Typical performance on modern hardware:
- **Speed**: 1-5 seconds per page (depends on complexity and hardware)
- **GPU**: Recommended for faster processing (but works on CPU too)
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: ~1MB per page (text + JSON)

## Workflow Recommendation

As you planned:
1. Add 10 PDFs to `input_pdfs/` folder
2. Update `books_manifest.json` with those 10 books
3. Run batch processing: `python batch_process.py books_manifest.json`
4. When complete, delete processed PDFs from `input_pdfs/`
5. Add next batch of 10 PDFs
6. Repeat

The extracted texts accumulate in `extracted_texts/` organized by book, and metadata accumulates in `metadata/master_metadata.csv`.

---

**Ready to start?** Your 10 PDFs are already in `input_pdfs/`!
