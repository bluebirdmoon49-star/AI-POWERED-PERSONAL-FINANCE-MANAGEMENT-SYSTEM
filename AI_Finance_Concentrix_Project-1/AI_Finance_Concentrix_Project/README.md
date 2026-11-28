# AI-Powered Personal Finance Management System
## Company context: Concentrix (academic prototype)

This is a student-built demonstration website created for an AI in Finance project. It uses a fictional sample dataset and is **not an official Concentrix system**, does not connect to Concentrix systems, and does not use confidential company information.

## Features (4 modules)
1. Income and Expense Management
2. AI-style Financial Analysis (rule-based insights and visual charts)
3. Budget and Savings Planner
4. Financial Assistant (rule-based chatbot)

## Requirements
- Python 3.9 or later
- Visual Studio Code
- Internet connection for the Chart.js CDN used by the analytics page

## Run in VS Code
1. Extract the ZIP file.
2. Open the `AI_Finance_Concentrix_Project` folder in VS Code.
3. Open **Terminal > New Terminal**.
4. Create a virtual environment (recommended):
   - Windows: `py -m venv .venv`
   - If `py` is unavailable: `python -m venv .venv`
5. Activate it:
   - PowerShell: `.venv\\Scripts\\Activate.ps1`
   - Command Prompt: `.venv\\Scripts\\activate.bat`
6. Install packages:
   `python -m pip install -r requirements.txt`
   (If `python` does not work, use `py -m pip install -r requirements.txt`.)
7. Run:
   `python app.py`
   (or `py app.py`)
8. Open the local address shown in Terminal, usually `http://127.0.0.1:5000`.

## Important
- The SQLite database `finance.db` is created automatically the first time you run the app.
- Sample transactions are inserted only when the database is empty.
- To reset the demo data, stop the app and delete `finance.db`; it will be recreated on the next run.
- The chatbot and analysis are educational rule-based demonstrations, not a real trained AI model or professional financial advice.
- Do not enter real passwords, bank details, card numbers or sensitive personal financial data.
