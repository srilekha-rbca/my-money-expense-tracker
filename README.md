My Money – Personal Finance Explainer

A full-stack web application that helps students understand and manage their pocket money and daily expenses.

Features

- Add, edit and delete expenses
- Interactive dashboard with charts
- Expense history with filters
- Detailed spending analytics
- CSV import and export using Pandas
- Spending reports (Rule-based or Claude AI)
- Category-wise budgets with warning notifications
- Savings goal tracking
- User settings
- Welcome and landing page

Technology Stack

- Frontend: HTML, CSS, JavaScript
- Charts: Chart.js
- Backend: Python, Flask
- Database: SQLite
- Data Processing: Pandas
- AI Integration: Claude AI (Optional)

Installation and Setup (Windows)

1. Extract the project folder.
2. Open the project folder containing "backend" and "frontend" in VS Code.
3. Open the terminal.
4. Create a virtual environment:

python -m venv venv

5. Activate the virtual environment:

venv\Scripts\activate

6. Install the required packages:

pip install -r requirements.txt

7. Run the application:

python backend/app.py

Alternatively, double-click "run.bat" to start the application.

Access the Application

Main Application:

http://127.0.0.1:5000

Welcome Page:

http://127.0.0.1:5000/welcome

Optional: Claude AI Spending Report

The application supports AI-powered spending reports using Claude AI.

To enable this feature, set your Anthropic API key in PowerShell:

$env:ANTHROPIC_API_KEY="your-api-key"
python backend/app.py

Note: Keep your API key private. Never hardcode it into the source code or upload it to GitHub.

Without an API key, the application generates spending reports using rule-based logic.

Project Structure

my-money-final/
│
├── backend/
│   ├── app.py
│   ├── ai_report.py
│   ├── csv_processing.py
│   ├── database.py
│   └── insights.py
│
├── frontend/
│   ├── index.html
│   ├── landing.html
│   └── static/
│       ├── app.js
│       └── style.css
│
├── database/
├── uploads/
├── analytics.png
├── history.png
├── import csv.png
├── saving goal.png
├── setting.png
├── requirements.txt
├── run.bat
└── README.md

Project Objective

My Money aims to help students develop better financial habits by tracking expenses, understanding spending patterns, setting budgets and achieving savings goals.