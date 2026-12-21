@echo off
choice /m "Remove the USC Practice Loop helper and its settings for this account?"
if not "%errorlevel%"=="1" exit /b 0
"%~dp0USC-Practice.exe" --uninstall
if errorlevel 1 (
    pause
    exit /b 1
)
echo Helper removed. Remove USC Practice Loop from your browser, then delete the extracted folder.
pause
exit /b 0
