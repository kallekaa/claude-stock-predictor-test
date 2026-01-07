# Stock Price Predictor

A full-stack application that uses machine learning to predict stock prices across multiple time horizons.

## Features

- **Multiple Prediction Horizons**: 1-day, 3-day, 7-day, weekly, and monthly predictions
- **ML Model Comparison**: Automatically trains and compares Prophet, Linear Regression, Ridge, Random Forest, XGBoost, and LightGBM
- **Experiment Tracking**: MLflow integration for tracking all experiments
- **Technical Indicators**: Moving averages, RSI, MACD, Bollinger Bands, and more
- **Interactive Dashboard**: React frontend with charts and data visualization
- **REST API**: FastAPI backend with comprehensive endpoints

## Tech Stack

### Backend
- Python 3.11+
- FastAPI
- SQLite
- scikit-learn, XGBoost, LightGBM, Prophet
- MLflow
- yfinance

### Frontend
- React 18 + TypeScript
- Vite
- Tailwind CSS
- Recharts

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- uv (Python package manager) or pip

### Backend Setup

1. Install Python dependencies:
```bash
# Using uv (recommended)
uv sync

# Or using pip
pip install -e .
```

2. Start the backend server:
```bash
python main.py serve
# Or
uvicorn backend.api.main:app --reload
```

The API will be available at http://localhost:8000

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:3000

## Usage

### 1. Refresh Stock Data
First, fetch historical data for a stock symbol:
```bash
curl -X POST http://localhost:8000/api/stocks/AAPL/refresh
```

### 2. Train Models
Train ML models for all prediction horizons:
```bash
curl -X POST http://localhost:8000/api/models/AAPL/train/sync
```

### 3. Get Predictions
Retrieve predictions for all horizons:
```bash
curl http://localhost:8000/api/predictions/AAPL
```

## API Endpoints

### Stocks
- `GET /api/stocks/{symbol}/history` - Historical price data with features
- `POST /api/stocks/{symbol}/refresh` - Fetch latest data
- `GET /api/stocks/{symbol}/current` - Current price
- `GET /api/stocks/config` - Get configuration
- `PUT /api/stocks/config` - Update stock symbol

### Predictions
- `GET /api/predictions/{symbol}` - All horizon predictions
- `GET /api/predictions/{symbol}/{horizon}` - Specific horizon
- `POST /api/predictions/{symbol}/refresh` - Generate fresh predictions

### Models
- `POST /api/models/{symbol}/train` - Train models (background)
- `POST /api/models/{symbol}/train/sync` - Train models (synchronous)
- `GET /api/models/performance` - Model performance metrics
- `GET /api/models/registry` - List registered models

## Project Structure

```
claude-stock-predictor/
├── backend/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── stocks.py
│   │   │   ├── predictions.py
│   │   │   └── models.py
│   │   └── main.py
│   ├── data/
│   │   ├── fetcher.py
│   │   ├── storage.py
│   │   └── features.py
│   ├── ml/
│   │   ├── training.py
│   │   ├── experiments.py
│   │   ├── registry.py
│   │   └── inference.py
│   ├── models/
│   │   ├── database.py
│   │   └── schemas.py
│   └── config.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── types/
│   └── package.json
├── pyproject.toml
└── README.md
```

## Data Splitting

The ML pipeline uses proper time-based splitting to prevent data leakage:
- **Training**: 18 months (~375 trading days)
- **Validation**: 3 months (~63 trading days)
- **Test**: 3 months (~63 trading days)

## Models Evaluated

1. **Facebook Prophet** - Time-series model with seasonality
2. **Linear Regression** - Baseline
3. **Ridge Regression** - Regularized linear model
4. **Random Forest** - Ensemble tree method
5. **XGBoost** - Gradient boosting
6. **LightGBM** - Fast gradient boosting

## Technical Indicators

- Moving Averages: SMA(5, 10, 20, 50, 200), EMA(5, 10, 20)
- Momentum: RSI(14), MACD, ROC
- Volatility: Bollinger Bands, ATR
- Volume: Volume SMA, Volume change %
- Lag features: Close price lags (1, 2, 3, 5, 10 days)
- Returns: Daily and rolling returns (5, 10, 20 days)

## License

MIT
