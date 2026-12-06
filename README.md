# SaaS Subscription Management System

A web-based SaaS Subscription Management System built with **FastAPI, PostgreSQL, and Streamlit**. It allows customers to register, log in, view subscription plans, subscribe to a plan, and manage their subscriptions.

## Features

- Customer registration and login
- JWT-based authentication
- Subscription plan management
- Customer subscription creation
- Automatic subscription activation
- Subscription history and status tracking
- Subscription cancellation
- Optional Paystack test-mode payment integration
- Streamlit customer dashboard

## Technologies Used

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Streamlit
- JWT Authentication
- Paystack API (optional)

## Available Subscription Plans

| Plan | Price | Billing Cycle | Duration |
|---|---:|---|---:|
| Basic | ₦5,000 | Monthly | 30 days |
| Pro | ₦15,000 | Monthly | 30 days |
| Enterprise | ₦30,000 | Monthly | 30 days |

## Project Structure

```text
saas_subscription_system/
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   ├── auth.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── security.py
│   └── requirements.txt
├── frontend/
│   ├── app.py
│   ├── app.js
│   ├── dashboard.html
│   ├── index.html
│   ├── register.html
│   └── style.css
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Jesse123-Engr/saas_subscription_system.git
cd saas_subscription_system
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate
```

### 4. Install dependencies

```bash
pip install -r backend/requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root and configure your PostgreSQL database connection and authentication settings.

Do not upload your `.env` file or secret keys to GitHub.

### 6. Start the FastAPI backend

```bash
python -m uvicorn backend.app.main:app --reload
```

Backend: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### 7. Start the Streamlit frontend

Open another terminal, activate the virtual environment, and run:

```bash
python -m streamlit run frontend/app.py
```

Frontend: `http://localhost:8501`

## Security

- Password hashing
- JWT authentication
- Protected customer routes
- Environment variables for sensitive configuration
- Paystack webhook signature verification

## Project Objective

The objective of this project is to develop a subscription management platform that simplifies customer registration, subscription plan selection, subscription activation, and subscription management.

## Author

**Jesse123-Engr**