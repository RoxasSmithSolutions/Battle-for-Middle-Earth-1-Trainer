@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --onefile --windowed --uac-admin --exclude-module numpy --icon "ring_icon.ico" --add-data "bg_ring.jpg;." --add-data "ring_icon.ico;." --name "BFME1_Trainer_v1.03" bfme1_trainer.py
echo Build complete! Output is in dist\BFME1_Trainer_v1.03.exe
pause
