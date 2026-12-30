@echo off
rem Sets the app up on the first run, then starts it. Double-click to use.
cd /d "%~dp0"
title Incident upload app

if exist ".venv\ready.txt" goto password
echo Step 1 of 3: Installing what the app needs. This can take a minute or two...
py -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
echo ready> ".venv\ready.txt"

:password
if not exist ".env" copy ".env.example" ".env" >nul
findstr /c:"your_password_here" ".env" >nul
if errorlevel 1 goto run
echo.
echo Step 2 of 3: Notepad is opening. Replace your_password_here with your
echo Postgres password, save the file, and close Notepad.
start "" notepad ".env"
echo Then come back to this window.
pause
goto password

:run
echo.
echo Step 3 of 3: Starting the app. Keep this window open while you use it.
echo Open http://localhost:8000 in your browser.
echo.
".venv\Scripts\python.exe" -m uvicorn main:app
echo.
echo The app has stopped. If you didn't stop it, the reason is in the lines above.
pause
exit /b

:failed
echo.
echo Setup didn't finish. The reason is in the lines above.
pause
exit /b 1
