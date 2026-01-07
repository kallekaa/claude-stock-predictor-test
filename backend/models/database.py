from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, Date, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from backend.config import settings

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}  # SQLite specific
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class StockPrice(Base):
    __tablename__ = "stock_prices"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    date = Column(Date, index=True, nullable=False)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint('symbol', 'date', name='uix_symbol_date'),
    )


class Feature(Base):
    __tablename__ = "features"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    date = Column(Date, index=True, nullable=False)

    # Moving Averages
    sma_5 = Column(Float)
    sma_10 = Column(Float)
    sma_20 = Column(Float)
    sma_50 = Column(Float)
    sma_200 = Column(Float)
    ema_5 = Column(Float)
    ema_10 = Column(Float)
    ema_20 = Column(Float)

    # Momentum
    rsi_14 = Column(Float)
    macd = Column(Float)
    macd_signal = Column(Float)
    macd_histogram = Column(Float)
    roc = Column(Float)

    # Volatility
    bb_upper = Column(Float)
    bb_middle = Column(Float)
    bb_lower = Column(Float)
    atr = Column(Float)

    # Volume
    volume_sma = Column(Float)
    volume_change_pct = Column(Float)

    # Lag features
    close_lag_1 = Column(Float)
    close_lag_2 = Column(Float)
    close_lag_3 = Column(Float)
    close_lag_5 = Column(Float)
    close_lag_10 = Column(Float)

    # Returns
    daily_return = Column(Float)
    rolling_return_5 = Column(Float)
    rolling_return_10 = Column(Float)
    rolling_return_20 = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint('symbol', 'date', name='uix_feature_symbol_date'),
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    prediction_date = Column(Date, index=True, nullable=False)  # Date when prediction was made
    target_date = Column(Date, nullable=False)  # Date being predicted
    horizon = Column(String, nullable=False)  # '1d', '3d', '7d', 'weekly', 'monthly'
    predicted_close = Column(Float, nullable=False)
    actual_close = Column(Float)  # Filled in later when actual value is known
    model_name = Column(String, nullable=False)
    model_version = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint('symbol', 'prediction_date', 'horizon', name='uix_prediction'),
    )


class ModelPerformance(Base):
    __tablename__ = "model_performance"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    horizon = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    model_version = Column(String)

    # Metrics
    mae = Column(Float)
    rmse = Column(Float)
    mape = Column(Float)
    directional_accuracy = Column(Float)

    # Metadata
    training_start_date = Column(Date)
    training_end_date = Column(Date)
    test_start_date = Column(Date)
    test_end_date = Column(Date)
    is_production = Column(Integer, default=0)  # 1 if this is the production model

    created_at = Column(DateTime, default=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
