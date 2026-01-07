# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build & Run Commands

### Backend (Python/FastAPI)
```bash
# Install dependencies (uv recommended)
uv sync
# OR: pip install -e .

# Start development server
uv run python main.py serve
# OR: uv run uvicorn backend.api.main:app --reload

# API at http://localhost:8000, Swagger docs at http://localhost:8000/docs
```

### Frontend (React/Vite)
```bash
cd frontend
npm install
npm run dev      # Dev server at http://localhost:3000
npm run build    # Production build
```

### Testing
```bash
pytest                           # Run all tests
pytest -xvs tests/test_file.py  # Run single test file
```

## Architecture Overview

**Full-stack ML application for stock price prediction across multiple time horizons.**

### Data Flow
1. **Fetch**: `backend/data/fetcher.py` pulls 2 years of OHLCV data via yfinance
2. **Features**: `backend/data/features.py` computes 30+ technical indicators (SMA, EMA, RSI, MACD, Bollinger Bands, ATR, lag features, returns)
3. **Storage**: SQLAlchemy ORM (`backend/models/database.py`) persists to SQLite (`database.db`)
4. **Training**: `backend/ml/training.py` trains 6 models per horizon with time-based splits (75%/12.5%/12.5%)
5. **Registry**: Best model per horizon saved to `models_registry/` with joblib serialization
6. **Inference**: `backend/ml/inference.py` loads production models for predictions

### ML Models (compared per horizon)
- Prophet, Linear Regression, Ridge, Random Forest, XGBoost, LightGBM
- **Horizons**: 1d, 3d, 7d, weekly (5 days), monthly (21 days)
- **Selection**: Best model chosen by lowest validation MAE, then retrained on train+val

### API Routes (`backend/api/routes/`)
- `/api/stocks/{symbol}/refresh` - Fetch & compute features
- `/api/models/{symbol}/train/sync` - Train all models (blocking)
- `/api/predictions/{symbol}` - Get predictions for all horizons
- `/api/models/performance` - View model metrics

### Frontend Pages (`frontend/src/pages/`)
- Dashboard, History (price charts), Predictions, Models (performance metrics)
- Uses Recharts for visualization, Tailwind for styling, dark mode support

## Key Implementation Details

- **Time-based data splitting** prevents look-ahead bias (never use future data for training)
- **Feature scaling**: StandardScaler fit on training data only, saved with model
- **Prophet special handling**: No scaler needed, uses different prediction interface
- **MLflow**: Experiment tracking in `mlruns.db`
- **Vite proxy**: Dev server proxies `/api` requests to backend port 8000
