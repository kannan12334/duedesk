@echo off
cd /d "%~dp0"
call venv\Scripts\activate
python manage.py send_reminders
