from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import date
from typing import Optional, List

from backend.models.database import get_db
from backend.models.schemas import ModelPerformanceResponse, PredictionHorizon
from backend.data.storage import StockDataStorage
from backend.ml.training import ModelTrainer
from backend.ml.registry import ModelRegistry
from backend.ml.experiments import ExperimentTracker

router = APIRouter(prefix="/models", tags=["models"])


def train_models_task(symbol: str, db_url: str):
    """Background task to train all models."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.data.storage import StockDataStorage
    from backend.data.features import FeatureEngineer
    import logging

    logger = logging.getLogger(__name__)

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    try:
        storage = StockDataStorage(db)
        trainer = ModelTrainer()
        registry = ModelRegistry()

        # Get data
        prices_df = storage.get_stock_prices(symbol)
        features_df = storage.get_features(symbol)

        if prices_df.empty:
            logger.error(f"No data available for {symbol}")
            return

        # Train models for each horizon
        for horizon in ModelTrainer.HORIZONS:
            logger.info(f"Training models for {symbol} - {horizon}")

            try:
                # Train all models
                results = trainer.train_all_models(prices_df, features_df, symbol, horizon)

                if not results:
                    logger.warning(f"No models trained for {horizon}")
                    continue

                # Select best model
                best_model_name = trainer.select_best_model(results)

                if best_model_name:
                    # Retrain on full train+val data
                    model, scaler, feature_cols = trainer.retrain_best_model(
                        best_model_name, prices_df, features_df, symbol, horizon
                    )

                    best_result = results[best_model_name]

                    # Register model
                    version = registry.register_model(
                        model=model,
                        scaler=scaler,
                        symbol=symbol,
                        horizon=horizon,
                        model_name=best_model_name,
                        feature_cols=feature_cols,
                        metrics=best_result['test_metrics'],
                        train_start_date=best_result['train_dates'][0],
                        train_end_date=best_result['train_dates'][1],
                        test_start_date=best_result['test_dates'][0],
                        test_end_date=best_result['test_dates'][1]
                    )

                    # Save performance to database
                    storage.save_model_performance(
                        symbol=symbol,
                        horizon=horizon,
                        model_name=best_model_name,
                        mae=best_result['test_metrics']['mae'],
                        rmse=best_result['test_metrics']['rmse'],
                        mape=best_result['test_metrics']['mape'],
                        directional_accuracy=best_result['test_metrics'].get('directional_accuracy'),
                        training_start_date=best_result['train_dates'][0],
                        training_end_date=best_result['train_dates'][1],
                        test_start_date=best_result['test_dates'][0],
                        test_end_date=best_result['test_dates'][1],
                        model_version=version,
                        is_production=True
                    )

                    logger.info(f"Registered {best_model_name} for {horizon} (version: {version})")

            except Exception as e:
                logger.error(f"Error training models for {horizon}: {str(e)}")
                continue

        logger.info(f"Completed training for {symbol}")

    finally:
        db.close()


@router.post("/{symbol}/train")
async def train_models(
    symbol: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Train all models for a stock symbol. This runs in the background.
    """
    symbol = symbol.upper()
    storage = StockDataStorage(db)

    # Verify data exists
    prices_df = storage.get_stock_prices(symbol)
    if prices_df.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No data available for {symbol}. Please refresh data first."
        )

    # Start background training
    from backend.config import settings
    background_tasks.add_task(train_models_task, symbol, settings.database_url)

    return {
        "message": f"Training started for {symbol}",
        "status": "running",
        "note": "Training runs in the background. Check /models/performance for results."
    }


@router.post("/{symbol}/train/sync")
async def train_models_sync(
    symbol: str,
    horizon: Optional[PredictionHorizon] = None,
    db: Session = Depends(get_db)
):
    """
    Train models synchronously (blocking). Use for testing or single horizon training.
    """
    symbol = symbol.upper()
    storage = StockDataStorage(db)
    trainer = ModelTrainer()
    registry = ModelRegistry()

    # Get data
    prices_df = storage.get_stock_prices(symbol)
    features_df = storage.get_features(symbol)

    if prices_df.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No data available for {symbol}. Please refresh data first."
        )

    horizons = [horizon.value] if horizon else ModelTrainer.HORIZONS
    results_summary = []

    for h in horizons:
        try:
            # Train all models
            results = trainer.train_all_models(prices_df, features_df, symbol, h)

            if not results:
                results_summary.append({"horizon": h, "status": "failed", "reason": "No models trained"})
                continue

            # Select best model
            best_model_name = trainer.select_best_model(results)

            if best_model_name:
                # Retrain on full train+val data
                model, scaler, feature_cols = trainer.retrain_best_model(
                    best_model_name, prices_df, features_df, symbol, h
                )

                best_result = results[best_model_name]

                # Register model
                version = registry.register_model(
                    model=model,
                    scaler=scaler,
                    symbol=symbol,
                    horizon=h,
                    model_name=best_model_name,
                    feature_cols=feature_cols,
                    metrics=best_result['test_metrics'],
                    train_start_date=best_result['train_dates'][0],
                    train_end_date=best_result['train_dates'][1],
                    test_start_date=best_result['test_dates'][0],
                    test_end_date=best_result['test_dates'][1]
                )

                # Save performance
                storage.save_model_performance(
                    symbol=symbol,
                    horizon=h,
                    model_name=best_model_name,
                    mae=best_result['test_metrics']['mae'],
                    rmse=best_result['test_metrics']['rmse'],
                    mape=best_result['test_metrics']['mape'],
                    directional_accuracy=best_result['test_metrics'].get('directional_accuracy'),
                    training_start_date=best_result['train_dates'][0],
                    training_end_date=best_result['train_dates'][1],
                    test_start_date=best_result['test_dates'][0],
                    test_end_date=best_result['test_dates'][1],
                    model_version=version,
                    is_production=True
                )

                results_summary.append({
                    "horizon": h,
                    "status": "success",
                    "best_model": best_model_name,
                    "version": version,
                    "metrics": best_result['test_metrics']
                })
            else:
                results_summary.append({"horizon": h, "status": "failed", "reason": "No best model selected"})

        except Exception as e:
            results_summary.append({"horizon": h, "status": "error", "reason": str(e)})

    return {
        "symbol": symbol,
        "results": results_summary
    }


@router.get("/performance", response_model=List[ModelPerformanceResponse])
async def get_all_model_performance(
    symbol: Optional[str] = None,
    horizon: Optional[PredictionHorizon] = None,
    production_only: bool = True,
    db: Session = Depends(get_db)
):
    """
    Get model performance metrics.
    """
    storage = StockDataStorage(db)

    symbol_upper = symbol.upper() if symbol else None
    horizon_value = horizon.value if horizon else None

    performances = storage.get_model_performance(
        symbol=symbol_upper,
        horizon=horizon_value,
        production_only=production_only
    )

    return [
        ModelPerformanceResponse(
            symbol=p.symbol,
            horizon=p.horizon,
            model_name=p.model_name,
            model_version=p.model_version,
            mae=p.mae,
            rmse=p.rmse,
            mape=p.mape,
            directional_accuracy=p.directional_accuracy,
            training_start_date=p.training_start_date,
            training_end_date=p.training_end_date,
            test_start_date=p.test_start_date,
            test_end_date=p.test_end_date,
            is_production=bool(p.is_production)
        )
        for p in performances
    ]


@router.get("/registry")
async def list_registered_models():
    """
    List all models in the registry.
    """
    registry = ModelRegistry()
    models = registry.list_models()

    return {"models": models}


@router.get("/experiments/{symbol}")
async def get_experiments(
    symbol: str,
    horizon: Optional[PredictionHorizon] = None
):
    """
    Get experiment results from MLflow.
    """
    symbol = symbol.upper()
    tracker = ExperimentTracker()

    if horizon:
        runs = tracker.compare_runs(symbol, horizon.value)
    else:
        # Get runs for all horizons
        runs = []
        for h in ModelTrainer.HORIZONS:
            horizon_runs = tracker.compare_runs(symbol, h)
            runs.extend(horizon_runs)

    return {
        "symbol": symbol,
        "experiments": runs
    }


@router.get("/experiments/{symbol}/best")
async def get_best_models(symbol: str):
    """
    Get the best model for each horizon based on experiments.
    """
    symbol = symbol.upper()
    tracker = ExperimentTracker()

    best_models = {}
    for h in ModelTrainer.HORIZONS:
        best = tracker.get_best_run(symbol, h)
        if best:
            best_models[h] = best

    return {
        "symbol": symbol,
        "best_models": best_models
    }
