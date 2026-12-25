# CivicPulse AI

Intelligent City Operations and Incident Management Platform built progressively on AWS.

## Current Phase
- **Step 1 (Done):** Project scaffold, Git repository, and `.gitignore`
- **Step 2 (Next):** Minimal FastAPI backend (`/health`, `/incidents`) running locally
- **Step 3:** Deploy backend to Amazon EC2

## Structure
```text
civicpulse-ai/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   └── models.py
│   └── requirements.txt
├── docs/
│   └── architecture.md
├── .env.example
├── .gitignore
└── README.md
```

## Local Setup (used in Step 2)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
