# FinTrack — Personal Finance Manager

![Python](https://img.shields.io/badge/Python-3.9+-blue) ![Flask](https://img.shields.io/badge/Flask-3.0-lightgrey) ![MySQL](https://img.shields.io/badge/MySQL-8.0-orange) ![JavaScript](https://img.shields.io/badge/JavaScript-ES6-yellow)

> A full-stack personal finance web app where users can track income & expenses, set monthly budgets, and visualize spending trends with interactive Chart.js dashboards.

## 🎬 Screenshots
Dashboard | Transactions | Budget Tracker

## ✨ Features
- 🔐 **User Authentication** — Register/Login with hashed passwords (SHA-256)
- 💸 **Transaction Management** — Add, view, delete income & expense transactions
- 📊 **Interactive Charts** — Monthly trend bar chart + category doughnut chart
- 🎯 **Budget Tracker** — Set monthly budgets per category with progress bars
- 🏷️ **Smart Categories** — 8 default categories auto-seeded on registration
- 📅 **Month Filtering** — View data by any month
- 📱 **Responsive UI** — Works on desktop and mobile

## 🛠 Tech Stack

| Layer      | Technology                          |
|------------|-------------------------------------|
| Backend    | Python 3.9+, Flask 3.0, REST API    |
| Database   | MySQL 8.0 (normalized schema, 4 tables) |
| Frontend   | HTML5, CSS3, Vanilla JavaScript ES6 |
| Charts     | Chart.js 4.4                        |
| Auth       | Session-based + SHA-256 hashing     |

## 🗄️ Database Schema

```
users          — id, name, email, password, currency, created_at
categories     — id, user_id, name, type (income/expense), color
transactions   — id, user_id, category_id, amount, type, description, date
budgets        — id, user_id, category_id, month_year, amount
```

## 🚀 Setup & Run

### 1. Clone the repository
```bash
git clone https://github.com/Pritigirgaonkar/fintrack.git
cd fintrack
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up MySQL database
```sql
CREATE DATABASE fintrack_db;
```

### 4. Configure environment variables (optional)
```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASS=yourpassword
export DB_NAME=fintrack_db
export SECRET_KEY=your-secret-key
```

### 5. Run the app
```bash
python app.py
```

### 6. Open in browser
```
http://localhost:5000
```
Tables are created automatically on first run.

## 📁 Project Structure
```
fintrack/
├── app.py                  # Flask backend — all API routes
├── requirements.txt        # Python dependencies
├── README.md
└── templates/
    └── index.html          # Single-page frontend (HTML + CSS + JS)
```

## 🔌 API Endpoints

| Method | Endpoint                  | Description                  |
|--------|---------------------------|------------------------------|
| POST   | /api/register             | Create new account           |
| POST   | /api/login                | Login                        |
| POST   | /api/logout               | Logout                       |
| GET    | /api/categories           | Get user categories          |
| POST   | /api/categories           | Add category                 |
| GET    | /api/transactions         | Get transactions (filterable)|
| POST   | /api/transactions         | Add transaction              |
| DELETE | /api/transactions/:id     | Delete transaction           |
| GET    | /api/summary              | Dashboard summary + charts   |
| GET    | /api/budgets              | Get budgets with spend data  |
| POST   | /api/budgets              | Set/update budget            |

## 👩‍💻 Author
**Priti Girgaonkar** — [LinkedIn](https://linkedin.com/in/priti-girgaonkar) | [GitHub](https://github.com/Pritigirgaonkar)

---
⭐ Star this repo if you found it useful!
