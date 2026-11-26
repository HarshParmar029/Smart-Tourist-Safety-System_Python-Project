@echo off
cd /d C:\Users\HARSH\Tourist-Safety\backend
call venv\Scripts\activate.bat
if exist ..\.env (
  for /f "usebackq eol=# tokens=1,* delims==" %%A in ("..\.env") do (
    if not "%%A"=="" if not "%%B"=="" set "%%A=%%B"
  )
)
set APP_ENV=development
set JWT_SECRET_KEY=%JWT_SECRET_KEY%
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
