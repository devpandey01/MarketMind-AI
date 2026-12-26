# MarketMind AI

**Global Equity Research & Intelligence Platform**

MarketMind AI is a multi-user stock research platform built with Python. It combines live market data, fundamental analysis, technical indicators, AI-assisted research, watchlists, and automated stock monitoring.

## Features

- **Dashboard:** Overview of the stock research platform.
- **Stock Explorer:** Explore individual stocks and market data.
- **Stock Comparison:** Compare multiple stocks.
- **Fundamental Analysis:** Review financial metrics and company fundamentals.
- **AI Research:** Generate AI-assisted research using available financial data.
- **Watchlist:** Maintain individual user watchlists.
- **Fundamental Comparison:** Compare companies using fundamental metrics.
- **Monitoring Dashboard:** Review stock monitoring results and history.
- **User Accounts:** Registration, login, and user-specific watchlists.
- **Monitoring API:** FastAPI endpoints for stock monitoring.
- **Automation:** n8n workflow for scheduled stock monitoring and email reporting.

## Technology Stack

- Python 3.9.6
- Streamlit
- FastAPI
- SQLite
- Pandas and NumPy
- Plotly
- IndianAPI
- OpenAI API
- n8n Community Edition
- Docker

## Project Structure

```text
MarketMind-AI/
├── app.py
├── marketmind/
├── pages/
├── tests/
├── data/
├── backup/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup

### 1. Clone the repository

```bash
git clone <repository-url>
cd MarketMind-AI
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

Add your own API keys and service configuration. Never commit `.env` or expose credentials.

## Run the Application

### Streamlit

```bash
streamlit run app.py
```

### FastAPI

```bash
uvicorn marketmind.api:app --reload --host 127.0.0.1 --port 8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

Health check:

```text
http://127.0.0.1:8000/health
```

## API Endpoints

| Method | Endpoint |
|---