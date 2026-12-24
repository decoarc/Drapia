@echo off
cd /d "%~dp0"
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 60;$i++){try{Invoke-WebRequest http://127.0.0.1:8420 -UseBasicParsing|Out-Null;Start-Process http://127.0.0.1:8420;break}catch{Start-Sleep 1}}"
"%LOCALAPPDATA%\drapia\venv-fashn\Scripts\python.exe" app\server.py
pause
