import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import xgboost as xgb
import lightgbm as lgb
from prophet import Prophet
from typing import Dict, Any, Tuple, Optional
import logging
from datetime import datetime, timedelta
import joblib
import os

from backend.ml.experiments import ExperimentTracker
from backend.config import settings

logger = logging.getLogger(__name__)


class ModelTrainer:
    HORIZONS = ['1d', '3d', '7d', 'weekly', 'monthly']
    HORIZON_DAYS = {
        '1d': 1,
        '3d': 3,
        '7d': 7,
        'weekly': 5,
        'monthly': 21
    }

    MODEL_CONFIGS = {
        'linear_regression': {
            'class': LinearRegression,
            'params': {},
            'type': 'sklearn'
        },
        'ridge': {
            'class': Ridge,
            'params': {'alpha': 1.0},
            'type': 'sklearn'
        },
        'random_forest': {
            'class': RandomForestRegressor,
            'params': {
                'n_estimators': 100,
                'max_depth': 10,
                'min_samples_split': 5,
                'random_state': 42,
                'n_jobs': -1
            },
            'type': 'sklearn'
        },
        'xgboost': {
            'class': xgb.XGBRegressor,
            'params': {
                'n_estimators': 100,
                'max_depth': 6,
                'learning_rate': 0.1,
                'random_state': 42
            },
            'type': 'xgboost'
        },
        'lightgbm': {
            'class': lgb.LGBMRegressor,
            'params': {
                'n_estimators': 100,
                'max_depth': 6,
                'learning_rate': 0.1,
                'random_state': 42,
                'verbose': -1
            },
            'type': 'lightgbm'
        }
    }

    def __init__(self):
        self.tracker = ExperimentTracker()
        self.scaler = StandardScaler()

    def split_data_temporal(
        self,
        df: pd.DataFrame,
        train_ratio: float = 0.75,
        val_ratio: float = 0.125
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Split data temporally (time-based split).

        Args:
            df: DataFrame sorted by date
            train_ratio: Proportion for training (default 75% = 18 months of 24)
            val_ratio: Proportion for validation (default 12.5% = 3 months of 24)

        Returns:
            Tuple of (train_df, val_df, test_df)
        """
        n = len(df)
        train_end = int(n * train_ratio)
        val_end = int(n * (train_ratio + val_ratio))

        train_df = df.iloc[:train_end].copy()
        val_df = df.iloc[train_end:val_end].copy()
        test_df = df.iloc[val_end:].copy()

        logger.info(f"Data split - Train: {len(train_df)}, Val: {len(val_df)}, Test: {len(test_df)}")

        return train_df, val_df, test_df

    def _calculate_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_prev: Optional[np.ndarray] = None
    ) -> Dict[str, float]:
        """Calculate evaluation metrics."""
        mae = mean_absolute_error(y_true, y_pred)
        rmse = np.sqrt(mean_squared_error(y_true, y_pred))

        # MAPE (Mean Absolute Percentage Error)
        mask = y_true != 0
        mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100

        # Directional accuracy
        if y_prev is not None and len(y_prev) == len(y_true):
            actual_direction = np.sign(y_true - y_prev)
            pred_direction = np.sign(y_pred - y_prev)
            directional_accuracy = np.mean(actual_direction == pred_direction) * 100
        else:
            directional_accuracy = None

        return {
            'mae': mae,
            'rmse': rmse,
            'mape': mape,
            'directional_accuracy': directional_accuracy
        }

    def train_sklearn_model(
        self,
        model_name: str,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
        symbol: str,
        horizon: str
    ) -> Tuple[Any, Dict[str, float], StandardScaler]:
        """
        Train a scikit-learn compatible model.

        Returns:
            Tuple of (trained_model, metrics_dict, scaler)
        """
        config = self.MODEL_CONFIGS[model_name]

        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_val_scaled = scaler.transform(X_val)

        # Create and train model
        model = config['class'](**config['params'])
        model.fit(X_train_scaled, y_train)

        # Predict on validation set
        y_pred = model.predict(X_val_scaled)

        # Get previous values for directional accuracy
        y_prev = X_val['close'].values if 'close' in X_val.columns else None

        # Calculate metrics
        metrics = self._calculate_metrics(y_val.values, y_pred, y_prev)

        logger.info(f"{model_name} - MAE: {metrics['mae']:.4f}, RMSE: {metrics['rmse']:.4f}")

        return model, metrics, scaler

    def train_prophet_model(
        self,
        df: pd.DataFrame,
        symbol: str,
        horizon: str,
        train_end_idx: int,
        val_end_idx: int
    ) -> Tuple[Any, Dict[str, float]]:
        """
        Train a Prophet model.

        Prophet requires a different data format (ds, y columns).
        """
        # Prepare data for Prophet
        prophet_df = df[['date', 'close']].copy()
        prophet_df.columns = ['ds', 'y']
        prophet_df['ds'] = pd.to_datetime(prophet_df['ds'])

        train_df = prophet_df.iloc[:train_end_idx]
        val_df = prophet_df.iloc[train_end_idx:val_end_idx]

        # Train Prophet
        model = Prophet(
            daily_seasonality=False,
            weekly_seasonality=True,
            yearly_seasonality=True,
            changepoint_prior_scale=0.05
        )
        model.fit(train_df)

        # Predict on validation dates
        future = model.make_future_dataframe(periods=len(val_df))
        forecast = model.predict(future)

        # Get predictions for validation period
        y_pred = forecast.iloc[train_end_idx:val_end_idx]['yhat'].values
        y_true = val_df['y'].values

        # Get previous values for directional accuracy
        y_prev = prophet_df.iloc[train_end_idx - 1:val_end_idx - 1]['y'].values

        metrics = self._calculate_metrics(y_true, y_pred, y_prev)

        logger.info(f"Prophet - MAE: {metrics['mae']:.4f}, RMSE: {metrics['rmse']:.4f}")

        return model, metrics

    def train_all_models(
        self,
        df: pd.DataFrame,
        features_df: pd.DataFrame,
        symbol: str,
        horizon: str
    ) -> Dict[str, Dict]:
        """
        Train all models for a given horizon and compare performance.

        Args:
            df: DataFrame with OHLCV data
            features_df: DataFrame with computed features
            symbol: Stock symbol
            horizon: Prediction horizon

        Returns:
            Dict mapping model names to their results
        """
        logger.info(f"Training all models for {symbol} - {horizon}")

        # Merge price data with features
        full_df = df.merge(features_df, on=['date', 'symbol'], how='inner')
        full_df = full_df.sort_values('date').reset_index(drop=True)

        # Create target variable
        days = self.HORIZON_DAYS[horizon]
        full_df['target'] = full_df['close'].shift(-days)

        # Remove rows with NaN target
        full_df = full_df.dropna(subset=['target'])

        # Split data
        train_df, val_df, test_df = self.split_data_temporal(full_df)

        # Feature columns
        feature_cols = [col for col in features_df.columns
                        if col not in ['date', 'symbol', 'created_at']]
        feature_cols = ['open', 'high', 'low', 'close', 'volume'] + feature_cols
        feature_cols = [col for col in feature_cols if col in full_df.columns]

        # Prepare data
        X_train = train_df[feature_cols].dropna(axis=1)
        y_train = train_df.loc[X_train.index, 'target']

        valid_cols = X_train.columns.tolist()
        X_val = val_df[valid_cols]
        y_val = val_df['target']

        X_test = test_df[valid_cols]
        y_test = test_df['target']

        results = {}

        # Train sklearn-compatible models
        for model_name in self.MODEL_CONFIGS.keys():
            try:
                run_name = f"{symbol}_{horizon}_{model_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

                self.tracker.start_run(
                    run_name=run_name,
                    tags={
                        'symbol': symbol,
                        'horizon': horizon,
                        'model_name': model_name
                    }
                )

                model, val_metrics, scaler = self.train_sklearn_model(
                    model_name, X_train, y_train, X_val, y_val, symbol, horizon
                )

                # Evaluate on test set
                X_test_scaled = scaler.transform(X_test)
                y_test_pred = model.predict(X_test_scaled)
                y_prev = X_test['close'].values if 'close' in X_test.columns else None
                test_metrics = self._calculate_metrics(y_test.values, y_test_pred, y_prev)

                # Log to MLflow
                self.tracker.log_params({
                    'model_type': model_name,
                    'horizon': horizon,
                    'symbol': symbol,
                    'n_features': len(valid_cols),
                    'train_samples': len(X_train),
                    'val_samples': len(X_val),
                    'test_samples': len(X_test),
                    **self.MODEL_CONFIGS[model_name]['params']
                })

                self.tracker.log_metrics({
                    'val_mae': val_metrics['mae'],
                    'val_rmse': val_metrics['rmse'],
                    'val_mape': val_metrics['mape'],
                    'mae': test_metrics['mae'],
                    'rmse': test_metrics['rmse'],
                    'mape': test_metrics['mape'],
                    'directional_accuracy': test_metrics['directional_accuracy']
                })

                self.tracker.log_model(
                    model,
                    artifact_path="model",
                    model_type=self.MODEL_CONFIGS[model_name]['type']
                )

                self.tracker.end_run()

                results[model_name] = {
                    'model': model,
                    'scaler': scaler,
                    'val_metrics': val_metrics,
                    'test_metrics': test_metrics,
                    'feature_cols': valid_cols,
                    'train_dates': (train_df['date'].min(), train_df['date'].max()),
                    'test_dates': (test_df['date'].min(), test_df['date'].max())
                }

            except Exception as e:
                logger.error(f"Error training {model_name}: {str(e)}")
                self.tracker.end_run()
                continue

        # Train Prophet model
        try:
            run_name = f"{symbol}_{horizon}_prophet_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

            self.tracker.start_run(
                run_name=run_name,
                tags={
                    'symbol': symbol,
                    'horizon': horizon,
                    'model_name': 'prophet'
                }
            )

            train_end_idx = len(train_df)
            val_end_idx = len(train_df) + len(val_df)

            model, val_metrics = self.train_prophet_model(
                full_df, symbol, horizon, train_end_idx, val_end_idx
            )

            # Test evaluation for Prophet
            prophet_df = full_df[['date', 'close']].copy()
            prophet_df.columns = ['ds', 'y']
            prophet_df['ds'] = pd.to_datetime(prophet_df['ds'])

            future = model.make_future_dataframe(periods=len(test_df))
            forecast = model.predict(future)

            y_test_pred = forecast.iloc[val_end_idx:val_end_idx + len(test_df)]['yhat'].values
            y_test_true = test_df['close'].shift(-days).dropna().values[:len(y_test_pred)]
            y_prev = test_df['close'].values[:len(y_test_pred)]

            if len(y_test_true) > 0:
                test_metrics = self._calculate_metrics(y_test_true, y_test_pred, y_prev)
            else:
                test_metrics = val_metrics

            self.tracker.log_params({
                'model_type': 'prophet',
                'horizon': horizon,
                'symbol': symbol,
                'train_samples': train_end_idx,
                'val_samples': val_end_idx - train_end_idx
            })

            self.tracker.log_metrics({
                'val_mae': val_metrics['mae'],
                'val_rmse': val_metrics['rmse'],
                'val_mape': val_metrics['mape'],
                'mae': test_metrics['mae'],
                'rmse': test_metrics['rmse'],
                'mape': test_metrics['mape'],
                'directional_accuracy': test_metrics.get('directional_accuracy')
            })

            self.tracker.log_model(model, artifact_path="model", model_type="prophet")
            self.tracker.end_run()

            results['prophet'] = {
                'model': model,
                'scaler': None,
                'val_metrics': val_metrics,
                'test_metrics': test_metrics,
                'feature_cols': ['ds', 'y'],
                'train_dates': (train_df['date'].min(), train_df['date'].max()),
                'test_dates': (test_df['date'].min(), test_df['date'].max())
            }

        except Exception as e:
            logger.error(f"Error training Prophet: {str(e)}")
            self.tracker.end_run()

        return results

    def select_best_model(self, results: Dict[str, Dict], metric: str = 'mae') -> str:
        """
        Select the best model based on validation metrics.

        Args:
            results: Dict of model results from train_all_models
            metric: Metric to use for selection (lower is better)

        Returns:
            Name of the best model
        """
        best_model = None
        best_score = float('inf')

        for model_name, result in results.items():
            score = result['val_metrics'].get(metric, float('inf'))
            if score is not None and score < best_score:
                best_score = score
                best_model = model_name

        logger.info(f"Best model: {best_model} with {metric}={best_score:.4f}")
        return best_model

    def retrain_best_model(
        self,
        model_name: str,
        df: pd.DataFrame,
        features_df: pd.DataFrame,
        symbol: str,
        horizon: str
    ) -> Tuple[Any, Any, list]:
        """
        Retrain the best model on train + validation data.

        Returns:
            Tuple of (model, scaler, feature_cols)
        """
        full_df = df.merge(features_df, on=['date', 'symbol'], how='inner')
        full_df = full_df.sort_values('date').reset_index(drop=True)

        days = self.HORIZON_DAYS[horizon]
        full_df['target'] = full_df['close'].shift(-days)
        full_df = full_df.dropna(subset=['target'])

        # Use train + validation for final training (test held out)
        train_df, val_df, test_df = self.split_data_temporal(full_df)
        train_val_df = pd.concat([train_df, val_df])

        feature_cols = [col for col in features_df.columns
                        if col not in ['date', 'symbol', 'created_at']]
        feature_cols = ['open', 'high', 'low', 'close', 'volume'] + feature_cols
        feature_cols = [col for col in feature_cols if col in full_df.columns]

        X_train_val = train_val_df[feature_cols].dropna(axis=1)
        y_train_val = train_val_df.loc[X_train_val.index, 'target']

        valid_cols = X_train_val.columns.tolist()

        if model_name == 'prophet':
            # Prophet doesn't need retraining in the same way
            prophet_df = train_val_df[['date', 'close']].copy()
            prophet_df.columns = ['ds', 'y']
            prophet_df['ds'] = pd.to_datetime(prophet_df['ds'])

            model = Prophet(
                daily_seasonality=False,
                weekly_seasonality=True,
                yearly_seasonality=True,
                changepoint_prior_scale=0.05
            )
            model.fit(prophet_df)
            return model, None, ['ds', 'y']

        # Train sklearn model
        config = self.MODEL_CONFIGS[model_name]
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X_train_val)

        model = config['class'](**config['params'])
        model.fit(X_scaled, y_train_val)

        logger.info(f"Retrained {model_name} on {len(X_train_val)} samples")

        return model, scaler, valid_cols
