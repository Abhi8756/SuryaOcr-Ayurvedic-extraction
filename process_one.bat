@echo off
REM Process one book at a time
REM Usage: process_one.bat AYU002 "Book Name" "pdf_file.pdf"

echo ================================================================================
echo Processing: %2
echo ================================================================================

python ocr_simple.py %1 %2 "input_pdfs\%~3"

if %ERRORLEVEL% NEQ 0 (
    echo ERROR: OCR failed for %2
    pause
    exit /b 1
)

REM Find the latest output file
for /f "delims=" %%i in ('dir /b /od "D:\Surya OCR\ocr_outputs\*.txt"') do set LATEST=%%i

echo.
echo Latest output: %LATEST%
echo Organizing...

python organize_output.py %1 %2 "D:\Surya OCR\ocr_outputs\%LATEST%" 1

echo.
echo ================================================================================
echo COMPLETED: %2
echo ================================================================================
echo.
