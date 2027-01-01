# Process remaining books one by one with restarts
$books = @(
    @{id="AYU003"; name="A History of Indian Medical Literature Vol 1A"; file="A_History_of_Indian_Medical_Literature_Vol-1A.pdf"}
    @{id="AYU004"; name="A History of Indian Medical Literature Vol 1B"; file="A-History-of-Indian-Medical-Literature-Vol-1B.pdf"}
    @{id="AYU005"; name="A History of Indian Medical Literature Vol IIA"; file="A-History-of-Indian-Medical-Literature-Vol-IIA.pdf"}
    @{id="AYU006"; name="A History of Indian Medical Literature Vol IIB"; file="A-History-of-Indian-Medical-Literature-Vol-IIB.pdf"}
    @{id="AYU007"; name="A History of Indian Medical Literature Vol III"; file="A-History-of-Indian-Medical-Literature-Vol-III.pdf"}
    @{id="AYU008"; name="Antiquity of Hindoo Medicine"; file="Antiquity of Hindoo medicine.pdf"}
    @{id="AYU009"; name="History of Hindu Chemistry Part 2"; file="History of Hindu Chemistry Part 2.pdf"}
    @{id="AYU010"; name="History of Indian Medicine Part 1"; file="History of Indian Medicine Part 1.pdf"}
)

foreach ($book in $books) {
    Write-Host "=" -NoNewline; for($i=0; $i -lt 79; $i++) { Write-Host "=" -NoNewline }; Write-Host ""
    Write-Host "Processing: $($book.name) (ID: $($book.id))"
    Write-Host "=" -NoNewline; for($i=0; $i -lt 79; $i++) { Write-Host "=" -NoNewline }; Write-Host ""
    
    # Kill any hanging processes
    Stop-Process -Name python -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    
    # Process this book
    python ocr_simple.py $book.id $book.name "input_pdfs\$($book.file)"
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "`n✓ SUCCESS: $($book.name)" -ForegroundColor Green
        
        # Find and organize output
        $latest = Get-ChildItem "D:\Surya OCR\ocr_outputs\*.txt" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if ($latest) {
            Write-Host "Organizing output..."
            python organize_output.py $book.id $book.name $latest.FullName 1800
            Write-Host "✓ Organized: $($book.id)" -ForegroundColor Green
        }
    } else {
        Write-Host "`n✗ FAILED: $($book.name)" -ForegroundColor Red
        Write-Host "Press any key to continue with next book..."
        $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    }
    
    Write-Host "`n"
}

Write-Host "=" -NoNewline; for($i=0; $i -lt 79; $i++) { Write-Host "=" -NoNewline }; Write-Host ""
Write-Host "ALL BOOKS PROCESSED!" -ForegroundColor Green
Write-Host "=" -NoNewline; for($i=0; $i -lt 79; $i++) { Write-Host "=" -NoNewline }; Write-Host ""
