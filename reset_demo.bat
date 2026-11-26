@echo off
cd /d C:\Users\HARSH\Tourist-Safety\backend
call venv\Scripts\activate.bat
if exist tourist_safety.db del /q tourist_safety.db
python seed_demo.py
