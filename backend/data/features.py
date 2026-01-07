import pandas as pd
import numpy as np
import ta
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class FeatureEngineer:
    def __init__(self):
        pass

    def compute_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute all technical indicators and derived features.

        Args:
            df: DataFrame with columns: date, open, high, low, close, volume, symbol

        Returns:
            DataFrame with all computed features
        """
        df = df.copy()
        df = df.sort_values('date').reset_index(drop=True)

        logger.info(f"Computing features for {len(df)} rows")

        # Compute all feature groups
        df = self._compute_moving_averages(df)
        df = self._compute_momentum_indicators(df)
        df = self._compute_volatility_indicators(df)
        df = self._compute_volume_indicators(df)
        df = self._compute_lag_features(df)
        df = self._compute_returns(df)

        logger.info(f"Computed {len(df.columns)} features")

        return df

    def _compute_moving_averages(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute Simple and Exponential Moving Averages."""
        # Simple Moving Averages
        df['sma_5'] = df['close'].rolling(window=5).mean()
        df['sma_10'] = df['close'].rolling(window=10).mean()
        df['sma_20'] = df['close'].rolling(window=20).mean()
        df['sma_50'] = df['close'].rolling(window=50).mean()
        df['sma_200'] = df['close'].rolling(window=200).mean()

        # Exponential Moving Averages
        df['ema_5'] = df['close'].ewm(span=5, adjust=False).mean()
        df['ema_10'] = df['close'].ewm(span=10, adjust=False).mean()
        df['ema_20'] = df['close'].ewm(span=20, adjust=False).mean()

        return df

    def _compute_momentum_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute momentum indicators: RSI, MACD, ROC."""
        # RSI (Relative Strength Index)
        df['rsi_14'] = ta.momentum.RSIIndicator(
            close=df['close'], window=14
        ).rsi()

        # MACD
        macd = ta.trend.MACD(close=df['close'])
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_histogram'] = macd.macd_diff()

        # ROC (Rate of Change)
        df['roc'] = ta.momentum.ROCIndicator(
            close=df['close'], window=10
        ).roc()

        return df

    def _compute_volatility_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute volatility indicators: Bollinger Bands, ATR."""
        # Bollinger Bands
        bb = ta.volatility.BollingerBands(close=df['close'], window=20, window_dev=2)
        df['bb_upper'] = bb.bollinger_hband()
        df['bb_middle'] = bb.bollinger_mavg()
        df['bb_lower'] = bb.bollinger_lband()

        # ATR (Average True Range)
        df['atr'] = ta.volatility.AverageTrueRange(
            high=df['high'], low=df['low'], close=df['close'], window=14
        ).average_true_range()

        return df

    def _compute_volume_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute volume-based indicators."""
        # Volume SMA
        df['volume_sma'] = df['volume'].rolling(window=20).mean()

        # Volume change percentage
        df['volume_change_pct'] = df['volume'].pct_change() * 100

        return df

    def _compute_lag_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute lag features for the closing price."""
        df['close_lag_1'] = df['close'].shift(1)
        df['close_lag_2'] = df['close'].shift(2)
        df['close_lag_3'] = df['close'].shift(3)
        df['close_lag_5'] = df['close'].shift(5)
        df['close_lag_10'] = df['close'].shift(10)

        return df

    def _compute_returns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute daily and rolling returns."""
        # Daily return
        df['daily_return'] = df['close'].pct_change() * 100

        # Rolling returns
        df['rolling_return_5'] = df['close'].pct_change(periods=5) * 100
        df['rolling_return_10'] = df['close'].pct_change(periods=10) * 100
        df['rolling_return_20'] = df['close'].pct_change(periods=20) * 100

        return df

    def prepare_training_data(
        self,
        df: pd.DataFrame,
        horizon: str,
        include_price_data: bool = True
    ) -> tuple[pd.DataFrame, pd.Series]:
        """
        Prepare features and target for model training.

        Args:
            df: DataFrame with all features computed
            horizon: Prediction horizon ('1d', '3d', '7d', 'weekly', 'monthly')
            include_price_data: Whether to include OHLCV in features

        Returns:
            Tuple of (features DataFrame, target Series)
        """
        df = df.copy()

        # Define horizon in trading days
        horizon_days = {
            '1d': 1,
            '3d': 3,
            '7d': 7,
            'weekly': 5,  # Approximately one trading week
            'monthly': 21  # Approximately one trading month
        }

        days = horizon_days.get(horizon, 1)

        # Create target: future closing price
        df['target'] = df['close'].shift(-days)

        # Feature columns
        feature_cols = [
            'sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_200',
            'ema_5', 'ema_10', 'ema_20',
            'rsi_14', 'macd', 'macd_signal', 'macd_histogram', 'roc',
            'bb_upper', 'bb_middle', 'bb_lower', 'atr',
            'volume_sma', 'volume_change_pct',
            'close_lag_1', 'close_lag_2', 'close_lag_3', 'close_lag_5', 'close_lag_10',
            'daily_return', 'rolling_return_5', 'rolling_return_10', 'rolling_return_20'
        ]

        if include_price_data:
            feature_cols = ['open', 'high', 'low', 'close', 'volume'] + feature_cols

        # Filter to available columns
        feature_cols = [col for col in feature_cols if col in df.columns]

        # Remove rows with NaN in features or target
        df_clean = df.dropna(subset=feature_cols + ['target'])

        X = df_clean[feature_cols]
        y = df_clean['target']

        logger.info(f"Prepared {len(X)} samples with {len(feature_cols)} features for horizon {horizon}")

        return X, y

    def get_feature_names(self, include_price_data: bool = True) -> list[str]:
        """Get list of feature names used for training."""
        feature_cols = [
            'sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_200',
            'ema_5', 'ema_10', 'ema_20',
            'rsi_14', 'macd', 'macd_signal', 'macd_histogram', 'roc',
            'bb_upper', 'bb_middle', 'bb_lower', 'atr',
            'volume_sma', 'volume_change_pct',
            'close_lag_1', 'close_lag_2', 'close_lag_3', 'close_lag_5', 'close_lag_10',
            'daily_return', 'rolling_return_5', 'rolling_return_10', 'rolling_return_20'
        ]

        if include_price_data:
            feature_cols = ['open', 'high', 'low', 'close', 'volume'] + feature_cols

        return feature_cols
