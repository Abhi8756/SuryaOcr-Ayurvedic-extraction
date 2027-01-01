# Quick Start Guide

## ✅ First Book Successfully Processed!

You have 10 PDFs ready to go in `input_pdfs/`.

## Process All 10 Books

### Option 1: Batch Process All 10 at Once

```bash
python batch_process_working.py books_manifest.json
```

This will:
- Process all 10 PDFs automatically
- Save organized output to `extracted_texts/`
- Generate metadata CSV files
- Take approximately 3-4 hours total (depends on page counts)

### Option 2: Process One at a Time

```bash
python ocr_simple.py "AYU002" "A Short History of Aryan Medical Science" "input_pdfs/A short history of aryan medical science.pdf"
```

Then organize the output:
```bash
# Find the latest file in D:\Surya OCR\ocr_outputs\
python organize_output.py "AYU002" "A Short History of Aryan Medical Science" "D:\Surya OCR\ocr_outputs\<filename>.txt" <time_in_seconds>
```

## Your 10 Books (Already in Manifest)

1. AYU001 - A Handbook of Ayurveda Materia Medica ✅ **DONE**
2. AYU002 - A Short History of Aryan Medical Science
3. AYU003 - A History of Indian Medical Literature Vol 1A
4. AYU004 - A History of Indian Medical Literature Vol 1B
5. AYU005 - A History of Indian Medical Literature Vol IIA
6. AYU006 - A History of Indian Medical Literature Vol IIB
7. AYU007 - A History of Indian Medical Literature Vol III
8. AYU008 - Antiquity of Hindoo Medicine
9. AYU009 - History of Hindu Chemistry Part 2
10. AYU010 - History of Indian Medicine Part 1

## After Processing

### Check Your Output

```bash
# View extracted text structure
dir extracted_texts\

# Check metadata
type metadata\master_metadata.csv
```

### Clean Up for Next Batch

```bash
# Delete processed PDFs from input_pdfs (keep them backed up elsewhere!)
del input_pdfs\*.pdf

# Add next 10 PDFs
# Update books_manifest.json with new books
# Run batch processing again
```

## Expected Performance

- **Small PDF (50-100 pages)**: ~5-10 minutes
- **Medium PDF (200-300 pages)**: ~15-25 minutes  
- **Large PDF (400-500 pages)**: ~25-35 minutes

## Troubleshooting

### If processing stops/crashes:
1. Note which book failed from the console output
2. Process remaining books manually one by one
3. Skip the problematic PDF and investigate separately

### Out of memory:
- Close other applications
- Process books one at a time instead of batch

### Check if it's working:
- Watch console for progress updates (10%, 20%, etc.)
- Monitor `D:\Surya OCR\ocr_outputs\` for new files appearing
- Each page takes ~3-5 seconds to process

## Ready?

```bash
python batch_process_working.py books_manifest.json
```

Sit back and let it run! 🚀
