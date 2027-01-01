# Process Remaining 9 Books - Step by Step

## Current Status
✅ **Book 1 Done:** AYU001 - A Handbook of Ayurveda Materia Medica (377 pages)
⏳ **9 Books Remaining:** AYU002 through AYU010

## The Working Solution

The command-line batch processing hits a Windows bug in Surya's llama.cpp. But **the Surya OCR GUI works perfectly** on your system.

## Step-by-Step Process

### For Each Book (Repeat 9 times):

#### Step 1: Run Surya OCR GUI
```
1. Open: D:\Surya OCR\app.py (or the GUI executable)
2. Upload PDF from: d:\ayurveda extracted texts\input_pdfs\
3. Click "Start OCR" / "Process"
4. Wait for completion (10-30 minutes depending on page count)
5. Output saves to: D:\Surya OCR\ocr_outputs\
```

#### Step 2: Organize the Output
After OCR completes, run this command (replace `<OUTPUT_FILE>` with actual filename):

```powershell
cd "d:\ayurveda extracted texts"

# Find the latest output file
dir "D:\Surya OCR\ocr_outputs" | Sort-Object LastWriteTime -Descending | Select-Object -First 1

# Then run organize (copy-paste the right command for each book)
```

---

## Book 2: AYU002
**PDF:** `A short history of aryan medical science.pdf` (312 pages)

**After OCR completes:**
```powershell
python organize_output.py "AYU002" "A Short History of Aryan Medical Science" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Book 3: AYU003
**PDF:** `A_History_of_Indian_Medical_Literature_Vol-1A.pdf`

**After OCR completes:**
```powershell
python organize_output.py "AYU003" "A History of Indian Medical Literature Vol 1A" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Book 4: AYU004
**PDF:** `A-History-of-Indian-Medical-Literature-Vol-1B.pdf`

**After OCR completes:**
```powershell
python organize_output.py "AYU004" "A History of Indian Medical Literature Vol 1B" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Book 5: AYU005
**PDF:** `A-History-of-Indian-Medical-Literature-Vol-IIA.pdf`

**After OCR completes:**
```powershell
python organize_output.py "AYU005" "A History of Indian Medical Literature Vol IIA" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Book 6: AYU006
**PDF:** `A-History-of-Indian-Medical-Literature-Vol-IIB.pdf`

**After OCR completes:**
```powershell
python organize_output.py "AYU006" "A History of Indian Medical Literature Vol IIB" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Book 7: AYU007
**PDF:** `A-History-of-Indian-Medical-Literature-Vol-III.pdf`

**After OCR completes:**
```powershell
python organize_output.py "AYU007" "A History of Indian Medical Literature Vol III" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Book 8: AYU008
**PDF:** `Antiquity of Hindoo medicine.pdf`

**After OCR completes:**
```powershell
python organize_output.py "AYU008" "Antiquity of Hindoo Medicine" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Book 9: AYU009
**PDF:** `History of Hindu Chemistry Part 2.pdf`

**After OCR completes:**
```powershell
python organize_output.py "AYU009" "History of Hindu Chemistry Part 2" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Book 10: AYU010
**PDF:** `History of Indian Medicine Part 1.pdf`

**After OCR completes:**
```powershell
python organize_output.py "AYU010" "History of Indian Medicine Part 1" "D:\Surya OCR\ocr_outputs\<OUTPUT_FILE>.txt" 900
```

---

## Verification After Each Book

```powershell
# Check if organized correctly
dir "extracted_texts\AYU00X_*"

# Should see:
# - AYU00X_..._FULL.txt (complete book)
# - AYU00X_..._page_0001.txt, page_0002.txt, etc.
# - AYU00X_..._page_0001.json, page_0002.json, etc.
```

---

## Final Check After All 10 Books

```powershell
# Count completed books
dir extracted_texts | Measure-Object

# Should show: Count = 10

# Check master metadata
type metadata\master_metadata.csv
```

---

## Time Estimate
- **Small books (100-200 pages):** ~8-12 minutes each
- **Medium books (300-400 pages):** ~15-20 minutes each  
- **Large books (500+ pages):** ~25-35 minutes each
- **Total for 9 books:** Approximately 2.5-4 hours of OCR time

---

## Troubleshooting

**Q: GUI won't open?**
- Check if `D:\Surya OCR\app.py` exists
- Run: `cd "D:\Surya OCR" ; python app.py`

**Q: OCR fails in GUI?**
- Restart the GUI app
- Try a smaller PDF first to test

**Q: Can't find output file?**
- Check: `dir "D:\Surya OCR\ocr_outputs" | Sort-Object LastWriteTime`
- Use the most recent .txt file

**Q: Organize script fails?**
- Double-check the book ID and name match exactly
- Make sure the output file path is correct with quotes

---

## What You Get

After processing all 10 books:

```
extracted_texts/
├── AYU001_A_Handbook_of_Ayurveda_Materia_Medica/ ✅
├── AYU002_A_Short_History_of_Aryan_Medical_Science/
├── AYU003_A_History_of_Indian_Medical_Literature_Vol_1A/
├── ... (AYU004-AYU010)

Each folder contains:
- {BOOK_ID}_{NAME}_FULL.txt → Complete book in one file
- {BOOK_ID}_{NAME}_page_XXXX.txt → Individual pages
- {BOOK_ID}_{NAME}_page_XXXX.json → Pages with metadata

metadata/
├── master_metadata.csv → All books combined
├── AYU001_..._metadata.csv → Per-book metadata
├── ... (AYU002-AYU010)
```

---

## Ready?

1. Open Surya OCR GUI
2. Load first PDF (AYU002)  
3. Process
4. Run organize command
5. Repeat for remaining 8 books

🚀 **Let's get these books processed!**
