# DueDesk

A Django web app to track recurring payments (subscriptions, rent, insurance, EMIs) with due-date alerts, payment history, a cost summary and email reminders.

## Requirements
- Python 3.10+
- MySQL

## Setup
1. Create a virtual environment and install packages:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Create the database in MySQL:
   ```
   CREATE DATABASE duedesk CHARACTER SET utf8mb4;
   ```
3. Copy `.env.example` to `.env` and fill in your own MySQL password and Gmail details (use a Gmail app password; email is only needed for reminders).
4. Create the tables (default categories are added automatically):
   ```
   python manage.py migrate
   ```
5. Run the server and open http://127.0.0.1:8000 :
   ```
   python manage.py runserver
   ```
6. Register an account and add your first expense.

## Reminder emails
Click the send reminders button in the app, or run `python manage.py send_reminders` (`run_reminders.bat` does the same and can be scheduled in Windows Task Scheduler).