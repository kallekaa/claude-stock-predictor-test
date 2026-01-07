import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from datetime import date, datetime
from typing import Optional, List
import logging

from backend.models.database import StockPrice, Feature, Prediction, ModelPerformance

logger = logging.getLogger(__name__)


class StockDataStorage:
    def __init__(self, db: Session):
        self.db = db

    def save_stock_prices(self, df: pd.DataFrame) -> int:
        """
        Save stock price data to database, updating existing records.

        Returns:
            Number of records saved/updated
        """
        count = 0
        for _, row in df.iterrows():
            existing = self.db.query(StockPrice).filter(
                and_(
                    StockPrice.symbol == row['symbol'],
                    StockPrice.date == row['date']
                )
            ).first()

            if existing:
                existing.open = row['open']
                existing.high = row['high']
                existing.low = row['low']
                existing.close = row['close']
                existing.volume = row['volume']
            else:
                price = StockPrice(
                    symbol=row['symbol'],
                    date=row['date'],
                    open=row['open'],
                    high=row['high'],
                    low=row['low'],
                    close=row['close'],
                    volume=row['volume']
                )
                self.db.add(price)
                count += 1

        self.db.commit()
        logger.info(f"Saved {count} new price records")
        return count

    def save_features(self, df: pd.DataFrame) -> int:
        """
        Save computed features to database.
        """
        count = 0
        feature_columns = [
            'sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_200',
            'ema_5', 'ema_10', 'ema_20',
            'rsi_14', 'macd', 'macd_signal', 'macd_histogram', 'roc',
            'bb_upper', 'bb_middle', 'bb_lower', 'atr',
            'volume_sma', 'volume_change_pct',
            'close_lag_1', 'close_lag_2', 'close_lag_3', 'close_lag_5', 'close_lag_10',
            'daily_return', 'rolling_return_5', 'rolling_return_10', 'rolling_return_20'
        ]

        for _, row in df.iterrows():
            existing = self.db.query(Feature).filter(
                and_(
                    Feature.symbol == row['symbol'],
                    Feature.date == row['date']
                )
            ).first()

            feature_data = {col: row.get(col) for col in feature_columns if col in row.index}

            if existing:
                for key, value in feature_data.items():
                    if pd.notna(value):
                        setattr(existing, key, value)
            else:
                feature = Feature(
                    symbol=row['symbol'],
                    date=row['date'],
                    **{k: v for k, v in feature_data.items() if pd.notna(v)}
                )
                self.db.add(feature)
                count += 1

        self.db.commit()
        logger.info(f"Saved {count} new feature records")
        return count

    def get_stock_prices(
        self,
        symbol: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> pd.DataFrame:
        """
        Retrieve stock prices from database.
        """
        query = self.db.query(StockPrice).filter(StockPrice.symbol == symbol)

        if start_date:
            query = query.filter(StockPrice.date >= start_date)
        if end_date:
            query = query.filter(StockPrice.date <= end_date)

        query = query.order_by(StockPrice.date)
        records = query.all()

        if not records:
            return pd.DataFrame()

        data = [{
            'date': r.date,
            'symbol': r.symbol,
            'open': r.open,
            'high': r.high,
            'low': r.low,
            'close': r.close,
            'volume': r.volume
        } for r in records]

        return pd.DataFrame(data)

    def get_features(
        self,
        symbol: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> pd.DataFrame:
        """
        Retrieve computed features from database.
        """
        query = self.db.query(Feature).filter(Feature.symbol == symbol)

        if start_date:
            query = query.filter(Feature.date >= start_date)
        if end_date:
            query = query.filter(Feature.date <= end_date)

        query = query.order_by(Feature.date)
        records = query.all()

        if not records:
            return pd.DataFrame()

        data = []
        for r in records:
            row = {
                'date': r.date,
                'symbol': r.symbol,
                'sma_5': r.sma_5, 'sma_10': r.sma_10, 'sma_20': r.sma_20,
                'sma_50': r.sma_50, 'sma_200': r.sma_200,
                'ema_5': r.ema_5, 'ema_10': r.ema_10, 'ema_20': r.ema_20,
                'rsi_14': r.rsi_14, 'macd': r.macd, 'macd_signal': r.macd_signal,
                'macd_histogram': r.macd_histogram, 'roc': r.roc,
                'bb_upper': r.bb_upper, 'bb_middle': r.bb_middle, 'bb_lower': r.bb_lower,
                'atr': r.atr, 'volume_sma': r.volume_sma, 'volume_change_pct': r.volume_change_pct,
                'close_lag_1': r.close_lag_1, 'close_lag_2': r.close_lag_2,
                'close_lag_3': r.close_lag_3, 'close_lag_5': r.close_lag_5,
                'close_lag_10': r.close_lag_10, 'daily_return': r.daily_return,
                'rolling_return_5': r.rolling_return_5, 'rolling_return_10': r.rolling_return_10,
                'rolling_return_20': r.rolling_return_20
            }
            data.append(row)

        return pd.DataFrame(data)

    def get_latest_price(self, symbol: str) -> Optional[StockPrice]:
        """
        Get the most recent price record for a symbol.
        """
        return self.db.query(StockPrice).filter(
            StockPrice.symbol == symbol
        ).order_by(StockPrice.date.desc()).first()

    def save_prediction(
        self,
        symbol: str,
        prediction_date: date,
        target_date: date,
        horizon: str,
        predicted_close: float,
        model_name: str,
        model_version: Optional[str] = None
    ) -> Prediction:
        """
        Save a prediction to database.
        """
        existing = self.db.query(Prediction).filter(
            and_(
                Prediction.symbol == symbol,
                Prediction.prediction_date == prediction_date,
                Prediction.horizon == horizon
            )
        ).first()

        if existing:
            existing.target_date = target_date
            existing.predicted_close = predicted_close
            existing.model_name = model_name
            existing.model_version = model_version
            self.db.commit()
            return existing

        prediction = Prediction(
            symbol=symbol,
            prediction_date=prediction_date,
            target_date=target_date,
            horizon=horizon,
            predicted_close=predicted_close,
            model_name=model_name,
            model_version=model_version
        )
        self.db.add(prediction)
        self.db.commit()
        return prediction

    def get_predictions(
        self,
        symbol: str,
        horizon: Optional[str] = None,
        prediction_date: Optional[date] = None
    ) -> List[Prediction]:
        """
        Retrieve predictions from database.
        """
        query = self.db.query(Prediction).filter(Prediction.symbol == symbol)

        if horizon:
            query = query.filter(Prediction.horizon == horizon)
        if prediction_date:
            query = query.filter(Prediction.prediction_date == prediction_date)

        return query.order_by(Prediction.prediction_date.desc()).all()

    def get_latest_predictions(self, symbol: str) -> List[Prediction]:
        """
        Get the most recent predictions for all horizons.
        """
        subquery = self.db.query(
            Prediction.horizon,
            func.max(Prediction.prediction_date).label('max_date')
        ).filter(
            Prediction.symbol == symbol
        ).group_by(Prediction.horizon).subquery()

        return self.db.query(Prediction).join(
            subquery,
            and_(
                Prediction.horizon == subquery.c.horizon,
                Prediction.prediction_date == subquery.c.max_date
            )
        ).filter(Prediction.symbol == symbol).all()

    def save_model_performance(
        self,
        symbol: str,
        horizon: str,
        model_name: str,
        mae: float,
        rmse: float,
        mape: float,
        directional_accuracy: float,
        training_start_date: date,
        training_end_date: date,
        test_start_date: date,
        test_end_date: date,
        model_version: Optional[str] = None,
        is_production: bool = False
    ) -> ModelPerformance:
        """
        Save model performance metrics.
        """
        if is_production:
            self.db.query(ModelPerformance).filter(
                and_(
                    ModelPerformance.symbol == symbol,
                    ModelPerformance.horizon == horizon,
                    ModelPerformance.is_production == 1
                )
            ).update({ModelPerformance.is_production: 0})

        performance = ModelPerformance(
            symbol=symbol,
            horizon=horizon,
            model_name=model_name,
            model_version=model_version,
            mae=mae,
            rmse=rmse,
            mape=mape,
            directional_accuracy=directional_accuracy,
            training_start_date=training_start_date,
            training_end_date=training_end_date,
            test_start_date=test_start_date,
            test_end_date=test_end_date,
            is_production=1 if is_production else 0
        )
        self.db.add(performance)
        self.db.commit()
        return performance

    def get_model_performance(
        self,
        symbol: Optional[str] = None,
        horizon: Optional[str] = None,
        production_only: bool = False
    ) -> List[ModelPerformance]:
        """
        Retrieve model performance records.
        """
        query = self.db.query(ModelPerformance)

        if symbol:
            query = query.filter(ModelPerformance.symbol == symbol)
        if horizon:
            query = query.filter(ModelPerformance.horizon == horizon)
        if production_only:
            query = query.filter(ModelPerformance.is_production == 1)

        return query.order_by(ModelPerformance.created_at.desc()).all()
