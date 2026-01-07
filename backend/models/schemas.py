from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, List
from enum import Enum


class PredictionHorizon(str, Enum):
    DAY_1 = "1d"
    DAY_3 = "3d"
    DAY_7 = "7d"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


# Request schemas
class StockPriceCreate(BaseModel):
    symbol: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float


class ConfigUpdate(BaseModel):
    symbol: str


# Response schemas
class StockPriceResponse(BaseModel):
    symbol: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float

    class Config:
        from_attributes = True


class FeatureResponse(BaseModel):
    symbol: str
    date: date
    sma_5: Optional[float] = None
    sma_10: Optional[float] = None
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    sma_200: Optional[float] = None
    ema_5: Optional[float] = None
    ema_10: Optional[float] = None
    ema_20: Optional[float] = None
    rsi_14: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    roc: Optional[float] = None
    bb_upper: Optional[float] = None
    bb_middle: Optional[float] = None
    bb_lower: Optional[float] = None
    atr: Optional[float] = None
    volume_sma: Optional[float] = None
    volume_change_pct: Optional[float] = None
    close_lag_1: Optional[float] = None
    close_lag_2: Optional[float] = None
    close_lag_3: Optional[float] = None
    close_lag_5: Optional[float] = None
    close_lag_10: Optional[float] = None
    daily_return: Optional[float] = None
    rolling_return_5: Optional[float] = None
    rolling_return_10: Optional[float] = None
    rolling_return_20: Optional[float] = None

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    prices: List[StockPriceResponse]
    features: Optional[List[FeatureResponse]] = None


class PredictionResponse(BaseModel):
    symbol: str
    prediction_date: date
    target_date: date
    horizon: str
    predicted_close: float
    actual_close: Optional[float] = None
    model_name: str
    model_version: Optional[str] = None
    current_price: Optional[float] = None
    price_change: Optional[float] = None
    price_change_pct: Optional[float] = None

    class Config:
        from_attributes = True


class AllPredictionsResponse(BaseModel):
    symbol: str
    current_price: float
    predictions: List[PredictionResponse]


class ModelPerformanceResponse(BaseModel):
    symbol: str
    horizon: str
    model_name: str
    model_version: Optional[str] = None
    mae: Optional[float] = None
    rmse: Optional[float] = None
    mape: Optional[float] = None
    directional_accuracy: Optional[float] = None
    training_start_date: Optional[date] = None
    training_end_date: Optional[date] = None
    test_start_date: Optional[date] = None
    test_end_date: Optional[date] = None
    is_production: bool = False

    class Config:
        from_attributes = True


class ConfigResponse(BaseModel):
    symbol: str
    data_history_years: int
    available_horizons: List[str]
