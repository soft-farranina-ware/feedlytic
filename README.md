# 🔮 Feedlytic – SME Feedback Analytics System

A web-based feedback analytics platform for Malaysian SMEs built with Python + Streamlit.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- XAMPP with MySQL running on `localhost:3306`
- Internet connection (for Groq AI / LLaMA 3.1)

### 1. Install Dependencies
```bash
cd feedlytic
pip install -r requirements.txt
```

### 2. Start XAMPP MySQL
- Open XAMPP Control Panel
- Start **Apache** and **MySQL**
- The database `feedlytic_db` will be auto-created on first run

### 3. Run the App
```bash
streamlit run app.py
```

Open your browser at **http://localhost:8501**

---

## 📁 Project Structure
```
feedlytic/
├── app.py                  # Main Streamlit entry point
├── requirements.txt        # Python dependencies
├── .streamlit/
│   └── config.toml         # Streamlit theme config
├── database/
│   └── db_connection.py    # MySQL connection + schema init
├── modules/
│   ├── auth.py             # Login, Signup, Logout
│   ├── upload.py           # CSV upload + file management
│   ├── cleaning.py         # Data cleaning utilities
│   ├── analysis.py         # VADER sentiment + aspect detection
│   ├── dashboard.py        # Charts and dashboards
│   ├── insights.py         # Groq AI (LLaMA 3.1) insights
│   └── report.py           # PDF report generation
└── assets/
    └── sample_feedback.csv # Test data for upload
```

---

## 👤 User Roles

| Role     | Features |
|----------|----------|
| **Owner**    | Dashboard (all employees), AI Insights, Manage Employees |
| **Employee** | Dashboard (own data), Upload CSV, Generate PDF Report |

### Creating Accounts
1. **Owner** signs up first → system shows a **Business ID**
2. Owner shares the Business ID with employees
3. **Employees** sign up and enter the Business ID to join

---

## 🧪 Testing with Sample Data
A sample CSV is provided at `assets/sample_feedback.csv`.
Upload it as an Employee to test the full analysis pipeline.

---

## ⚙️ Configuration
| Setting | Value |
|---------|-------|
| MySQL Host | localhost |
| MySQL User | root |
| MySQL Password | *(empty)* |
| Database | feedlytic_db |
| AI Model | llama-3.1-8b-instant (via Groq) |
| Streamlit Port | 8501 |
