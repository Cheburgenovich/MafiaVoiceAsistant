@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m pip install pyinstaller || exit /b 1
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onedir --collect-all vosk --name MafiaVoiceAssistant main.py || exit /b 1
xcopy models dist\MafiaVoiceAssistant\models /E /I /Y
pause
