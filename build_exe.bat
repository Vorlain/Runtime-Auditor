@echo off
pip install pyinstaller
pyinstaller --onefile --windowed --name RuntimeAuditor runtime_auditor.py
echo Built dist\RuntimeAuditor.exe
pause
