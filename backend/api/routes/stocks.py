from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
from typing import Optional, List

from backend.models.database import get_db, init_db
from backend.models.schemas import (
    StockPriceResponse,
    FeatureResponse,
    HistoryResponse,
    ConfigResponse,
    ConfigUpdate,
    PredictionHorizon
)
from backend.data.fetcher import StockDataFetcher
from backend.data.storage import StockDataStorage
from backend.data.features import FeatureEngineer
from backend.config import settings

router = APIRouter(prefix="/stocks", tags=["stocks"])

# In-memory config (in production, use database or file)
current_config = {
    'symbol': settings.default_stock_symbol
}


@router.get("/{symbol}/history", response_model=HistoryResponse)
async def get_stock_history(
    symbol: str,
    start_date: Optional[date] = Query(None, description="Start date for history"),
    end_date: Optional[date] = Query(None, description="End date for history"),
    include_features: bool = Query(False, description="Include technical indicators"),
    db: Session = Depends(get_db)
):
    """
    Get historical stock price data with optional technical indicators.
    """
    symbol = symbol.upper()
    storage = StockDataStorage(db)

    # Get prices
    prices_df = storage.get_stock_prices(symbol, start_date, end_date)

    if prices_df.empty:
        # Try to fetch data if not in database
        fetcher = StockDataFetcher()
        try:
            prices_df = fetcher.fetch_historical_data(symbol, years=settings.data_history_years)
            storage.save_stock_prices(prices_df)

            # Compute and save features
            feature_engineer = FeatureEngineer()
            features_df = feature_engineer.compute_all_features(prices_df)
            features_df['symbol'] = symbol
            storage.save_features(features_df)

            # Re-query with date filters
            prices_df = storage.get_stock_prices(symbol, start_date, end_date)
        except Exception as e:
            raise HTTPException(status_code=404, detail=f"Could not fetch data for symbol: {symbol}")

    # Convert to response format
    prices = [
        StockPriceResponse(
            symbol=row['symbol'],
            date=row['date'],
            open=row['open'],
            high=row['high'],
            low=row['low'],
            close=row['close'],
            volume=row['volume']
        )
        for _, row in prices_df.iterrows()
    ]

    features = None
    if include_features:
        features_df = storage.get_features(symbol, start_date, end_date)
        if not features_df.empty:
            features = [
                FeatureResponse(**row.to_dict())
                for _, row in features_df.iterrows()
            ]

    return HistoryResponse(prices=prices, features=features)


@router.post("/{symbol}/refresh")
async def refresh_stock_data(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Fetch latest data for a stock and update the database.
    """
    symbol = symbol.upper()
    fetcher = StockDataFetcher()
    storage = StockDataStorage(db)
    feature_engineer = FeatureEngineer()

    try:
        # Fetch all historical data
        df = fetcher.fetch_historical_data(symbol, years=settings.data_history_years)

        # Save to database
        saved_count = storage.save_stock_prices(df)

        # Compute and save features
        features_df = feature_engineer.compute_all_features(df)
        features_df['symbol'] = symbol
        features_saved = storage.save_features(features_df)

        return {
            "message": f"Data refreshed for {symbol}",
            "prices_added": saved_count,
            "features_computed": features_saved,
            "total_records": len(df)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{symbol}/current")
async def get_current_price(symbol: str):
    """
    Get the current/latest price for a stock.
    """
    symbol = symbol.upper()
    fetcher = StockDataFetcher()

    try:
        price_info = fetcher.get_current_price(symbol)
        return price_info
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Could not get current price for {symbol}")


@router.get("/{symbol}/validate")
async def validate_symbol(symbol: str):
    """
    Check if a stock symbol is valid.
    """
    symbol = symbol.upper()
    fetcher = StockDataFetcher()

    is_valid = fetcher.validate_symbol(symbol)
    return {"symbol": symbol, "valid": is_valid}


@router.get("/config", response_model=ConfigResponse)
async def get_config():
    """
    Get current configuration.
    """
    return ConfigResponse(
        symbol=current_config['symbol'],
        data_history_years=settings.data_history_years,
        available_horizons=[h.value for h in PredictionHorizon]
    )


@router.put("/config", response_model=ConfigResponse)
async def update_config(config: ConfigUpdate):
    """
    Update configuration (e.g., change stock symbol).
    """
    symbol = config.symbol.upper()

    # Validate symbol
    fetcher = StockDataFetcher()
    if not fetcher.validate_symbol(symbol):
        raise HTTPException(status_code=400, detail=f"Invalid stock symbol: {symbol}")

    current_config['symbol'] = symbol

    return ConfigResponse(
        symbol=current_config['symbol'],
        data_history_years=settings.data_history_years,
        available_horizons=[h.value for h in PredictionHorizon]
    )
