import pandas as pd
import numpy as np
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any
import logging

from backend.ml.registry import ModelRegistry
from backend.data.features import FeatureEngineer
from prophet import Prophet

logger = logging.getLogger(__name__)


class PredictionEngine:
    HORIZON_DAYS = {
        '1d': 1,
        '3d': 3,
        '7d': 7,
        'weekly': 5,
        'monthly': 21
    }

    def __init__(self):
        self.registry = ModelRegistry()
        self.feature_engineer = FeatureEngineer()

    def _add_business_days(self, start_date: date, days: int) -> date:
        """Add business days to a date."""
        current = start_date
        added = 0
        while added < days:
            current += timedelta(days=1)
            if current.weekday() < 5:  # Monday = 0, Friday = 4
                added += 1
        return current

    def predict(
        self,
        symbol: str,
        horizon: str,
        df: pd.DataFrame,
        features_df: pd.DataFrame
    ) -> Optional[Dict]:
        """
        Generate a prediction for a specific horizon.

        Args:
            symbol: Stock symbol
            horizon: Prediction horizon ('1d', '3d', '7d', 'weekly', 'monthly')
            df: DataFrame with recent OHLCV data
            features_df: DataFrame with computed features

        Returns:
            Dict with prediction info or None if model not available
        """
        # Load model from registry
        result = self.registry.get_production_model(symbol, horizon)
        if result is None:
            logger.warning(f"No production model for {symbol}/{horizon}")
            return None

        model, scaler, feature_cols, model_info = result

        # Get the latest data point
        full_df = df.merge(features_df, on=['date', 'symbol'], how='inner')
        full_df = full_df.sort_values('date').reset_index(drop=True)

        if full_df.empty:
            logger.error("No data available for prediction")
            return None

        latest_row = full_df.iloc[-1]
        latest_date = latest_row['date']

        # Check if this is a Prophet model
        if model_info['model_name'] == 'prophet':
            return self._predict_prophet(
                model, symbol, horizon, latest_date, latest_row['close']
            )

        # Prepare features for sklearn models
        if 'close' not in feature_cols:
            # Add OHLCV columns if not in feature_cols
            feature_cols = ['open', 'high', 'low', 'close', 'volume'] + [
                c for c in feature_cols if c not in ['open', 'high', 'low', 'close', 'volume']
            ]

        # Filter to available columns
        available_cols = [c for c in feature_cols if c in full_df.columns]

        X = full_df[available_cols].iloc[[-1]]

        # Handle any missing columns
        for col in feature_cols:
            if col not in X.columns:
                X[col] = 0

        X = X[feature_cols]

        # Scale features
        if scaler is not None:
            X_scaled = scaler.transform(X)
        else:
            X_scaled = X.values

        # Make prediction
        predicted_close = model.predict(X_scaled)[0]

        # Calculate target date
        days = self.HORIZON_DAYS[horizon]
        if isinstance(latest_date, str):
            latest_date = datetime.strptime(latest_date, '%Y-%m-%d').date()
        target_date = self._add_business_days(latest_date, days)

        current_price = latest_row['close']
        price_change = predicted_close - current_price
        price_change_pct = (price_change / current_price) * 100

        return {
            'symbol': symbol,
            'horizon': horizon,
            'prediction_date': latest_date,
            'target_date': target_date,
            'predicted_close': round(predicted_close, 2),
            'current_price': round(current_price, 2),
            'price_change': round(price_change, 2),
            'price_change_pct': round(price_change_pct, 2),
            'model_name': model_info['model_name'],
            'model_version': model_info['version']
        }

    def _predict_prophet(
        self,
        model: Prophet,
        symbol: str,
        horizon: str,
        latest_date: date,
        current_price: float
    ) -> Dict:
        """Generate prediction using Prophet model."""
        days = self.HORIZON_DAYS[horizon]

        # Create future dataframe
        if isinstance(latest_date, str):
            latest_date = datetime.strptime(latest_date, '%Y-%m-%d').date()

        future = model.make_future_dataframe(periods=days + 10)  # Extra buffer
        forecast = model.predict(future)

        # Get prediction for target date
        target_date = self._add_business_days(latest_date, days)

        # Find closest forecast date
        forecast['ds'] = pd.to_datetime(forecast['ds']).dt.date
        target_forecast = forecast[forecast['ds'] >= target_date].iloc[0]

        predicted_close = target_forecast['yhat']
        price_change = predicted_close - current_price
        price_change_pct = (price_change / current_price) * 100

        model_info = self.registry.get_model_info(symbol, horizon)

        return {
            'symbol': symbol,
            'horizon': horizon,
            'prediction_date': latest_date,
            'target_date': target_date,
            'predicted_close': round(predicted_close, 2),
            'current_price': round(current_price, 2),
            'price_change': round(price_change, 2),
            'price_change_pct': round(price_change_pct, 2),
            'model_name': 'prophet',
            'model_version': model_info['version'] if model_info else None
        }

    def predict_all_horizons(
        self,
        symbol: str,
        df: pd.DataFrame,
        features_df: pd.DataFrame
    ) -> List[Dict]:
        """
        Generate predictions for all available horizons.

        Returns:
            List of prediction dicts
        """
        predictions = []

        for horizon in self.HORIZON_DAYS.keys():
            prediction = self.predict(symbol, horizon, df, features_df)
            if prediction:
                predictions.append(prediction)

        logger.info(f"Generated {len(predictions)} predictions for {symbol}")
        return predictions

    def get_model_status(self, symbol: str) -> Dict[str, Any]:
        """
        Get status of models for a symbol.

        Returns:
            Dict mapping horizons to model status
        """
        status = {}

        for horizon in self.HORIZON_DAYS.keys():
            model_info = self.registry.get_model_info(symbol, horizon)
            if model_info:
                status[horizon] = {
                    'available': True,
                    'model_name': model_info['model_name'],
                    'version': model_info['version'],
                    'metrics': model_info['metrics'],
                    'registered_at': model_info['registered_at']
                }
            else:
                status[horizon] = {
                    'available': False
                }

        return status
