@echo off
echo Membangun Auto Clicker...
pip install -r requirements.txt
python -m PyInstaller --onefile --windowed --name "AutoClicker" --icon=NONE auto_clicker.py
echo.
echo Build selesai! File executable ada di folder dist/
pause

