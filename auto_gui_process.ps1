# Automated GUI-based OCR processing
$books = @(
    @{id="AYU003"; name="A History of Indian Medical Literature Vol 1A"; file="A_History_of_Indian_Medical_Literature_Vol-1A.pdf"},
    @{id="AYU004"; name="A History of Indian Medical Literature Vol 1B"; file="A-History-of-Indian-Medical-Literature-Vol-1B.pdf"},
    @{id="AYU005"; name="A History of Indian Medical Literature Vol IIA"; file="A-History-of-Indian-Medical-Literature-Vol-IIA.pdf"},
    @{id="AYU006"; name="A History of Indian Medical Literature Vol IIB"; file="A-History-of-Indian-Medical-Literature-Vol-IIB.pdf"},
    @{id="AYU007"; name="A History of Indian Medical Literature Vol III"; file="A-History-of-Indian-Medical-Literature-Vol-III.pdf"},
    @{id="AYU008"; name="Antiquity of Hindoo Medicine"; file="Antiquity of Hindoo medicine.pdf"},
    @{id="AYU009"; name="History of Hindu Chemistry Part 2"; file="History of Hindu Chemistry Part 2.pdf"},
    @{id="AYU010"; name="History of Indian Medicine Part 1"; file="History of Indian Medicine Part 1.pdf"}
)

foreach ($book in $books) {
    Write-Host "========================================"
    Write-Host "Processing: $($book.name)"
    Write-Host "Book ID: $($book.id)"
    Write-Host "========================================"
    
    $pdfPath = "input_pdfs\$($book.file)"
    
    # Use curl to upload to GUI
    Write-Host "Uploading to Surya GUI..."
    $result = curl.exe -X POST "http://127.0.0.1:5000/api/start_ocr" -F "file=@$pdfPath" -F 'languages=["en","hi","sa"]' 2>&1
    Write-Host $result
    
    # Wait for completion (poll status)
    Write-Host "Waiting for OCR to complete (this may take 20-40 minutes)..."
    $completed = $false
    $attempts = 0
    $maxAttempts = 720  # 2 hours max (720 * 10 seconds)
    
    while (-not $completed -and $attempts -lt $maxAttempts) {
        Start-Sleep -Seconds 10
        $attempts++
        
        try {
            $status = curl.exe -s "http://127.0.0.1:5000/api/status" | ConvertFrom-Json
            
            if ($status.progress -ne $null) {
                Write-Host "Progress: $($status.progress)% (Attempt $attempts)" -NoNewline
                Write-Host "`r" -NoNewline
            }
            
            if ($status.status -eq "success") {
                Write-Host "`nOCR completed!"
                $completed = $true
            } elseif ($status.status -eq "failed") {
                Write-Host "`nOCR failed: $($status.error)"
                break
            }
        } catch {
            # Continue polling
        }
    }
    
    if ($completed) {
        # Organize output
        Write-Host "Finding output file..."
        Start-Sleep -Seconds 3
        
        $latest = Get-ChildItem "D:\Surya OCR\ocr_outputs\*.txt" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        
        if ($latest) {
            Write-Host "Organizing: $($latest.Name)"
            python organize_output.py "$($book.id)" "$($book.name)" "$($latest.FullName)" 1800
            Write-Host "COMPLETED: $($book.id)" -ForegroundColor Green
        }
    } else {
        Write-Host "TIMEOUT/ERROR for $($book.id)" -ForegroundColor Red
    }
    
    Write-Host ""
}

Write-Host "========================================"
Write-Host "ALL BOOKS PROCESSED"
Write-Host "========================================"
