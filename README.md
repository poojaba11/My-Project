# Smart Agri Portal – Smart Crop & Fertilizer Recommendation System

A full-stack Streamlit and Machine Learning agricultural technology web platform featuring a public landing website, secure SQLite authentication, a 12-item Farmer Panel sidebar, full multilingual support (English, Gujarati, Hindi), Random Forest crop & fertilizer recommendations, live Open-Meteo weather integration, irrigation advice, dedicated Yield & Cost Estimation tools, Recommendation History, Profile management, and Settings.

## Website Structure

### A. Public Website (Before Login)
- **Home Landing Page** (`landing_page.py`): Navigation Bar, Hero Section, About Smart Agri Portal, Website Features (7 modules), How It Works (4 steps), Benefits for Farmers, Why Choose Smart Agri Portal, Call To Action, and Footer.
- **Login, Registration & Password Reset** (`app.py`, `auth.py`): Split-screen SaaS cards backed by SQLite (`smart_agri.db`) with PBKDF2-HMAC-SHA256 salted password hashing and Remember-Me session tokens.

### B. Farmer Panel (After Login)
Sidebar navigation (12 items):
1. **Home** (returns to Public Home Page)
2. **Dashboard** (welcome banner, 22 supported crops KPI, recent recommendations, weather summary, quick actions, recent activity, seasonal & soil tips)
3. **Crop Recommendation** (Random Forest Classifier on 22 Indian crop varieties)
4. **Fertilizer Recommendation** (Random Forest Regressor for dosage + NPK balance)
5. **Live Weather** (Open-Meteo Geocoding + Forecast APIs)
6. **Irrigation Advice** (rule-based soil moisture & weather guidance)
7. **Yield Estimation** (dedicated gross/net production & market value calculator)
8. **Cost Estimation** (dedicated expense, revenue, profit, ROI & chart breakdown)
9. **Recommendation History** (filterable SQLite activity log with CSV export)
10. **My Profile** (account overview, edit name, change password)
11. **Settings** (language preference EN/GU/HI, default weather city, clear history)
12. **Logout** (clears session and redirects to Home Page)

> **Note on Datasets**: `datasets/Crop_recommendation.csv` (standardized into `datasets/crop_data.csv`) contains 2,200 samples across 22 crop varieties (`N, P, K, temperature, humidity, ph, rainfall`). `datasets/fertilizer_data.csv` is a synthetic dataset generated for academic demonstration by `train_fertilizer_model.py`.

## Installation & Execution

```powershell
cd Smart_Agri_Portal
pip install -r requirements.txt

# Optional (models are already trained in models/)
python train_crop_model.py
python train_fertilizer_model.py

# Run the application
streamlit run app.py --server.port 8502
```

Open `http://localhost:8502` in your browser.

## Email Configuration (Forgot Password)

Copy `.env.example` to `.env` inside `Smart_Agri_Portal/` and configure your SMTP credentials:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-16-char-app-password
SMTP_FROM=your-email@gmail.com
APP_BASE_URL=http://localhost:8502
```

- For Gmail, enable 2-Step Verification and generate an **App Password** for `SMTP_PASSWORD`.
- Reset links expire after **15 minutes**, are **single-use**, and only their SHA-256 hash is stored in SQLite (`password_resets`).
