from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import date, datetime
from typing import Optional, List

from backend.models.database import get_db
from backend.models.schemas import (
    PredictionResponse,
    AllPredictionsResponse,
    PredictionHorizon
)
from backend.data.storage import StockDataStorage
from backend.data.features import FeatureEngineer
from backend.ml.inference import PredictionEngine
from backend.ml.training import ModelTrainer
from backend.ml.registry import ModelRegistry

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.get("/{symbol}", response_model=AllPredictionsResponse)
async def get_all_predictions(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get predictions for all horizons for a stock.
    """
    symbol = symbol.upper()
    storage = StockDataStorage(db)
    engine = PredictionEngine()

    # Get latest stored predictions
    predictions = storage.get_latest_predictions(symbol)

    if not predictions:
        # Try to generate predictions
        prices_df = storage.get_stock_prices(symbol)
        features_df = storage.get_features(symbol)

        if prices_df.empty:
            raise HTTPException(
                status_code=404,
                detail=f"No data available for {symbol}. Please refresh data first."
            )

        # Generate predictions for all horizons
        pred_results = engine.predict_all_horizons(symbol, prices_df, features_df)

        if not pred_results:
            raise HTTPException(
                status_code=404,
                detail=f"No trained models available for {symbol}. Please train models first."
            )

        # Save predictions
        for pred in pred_results:
            storage.save_prediction(
                symbol=pred['symbol'],
                prediction_date=pred['prediction_date'],
                target_date=pred['target_date'],
                horizon=pred['horizon'],
                predicted_close=pred['predicted_close'],
                model_name=pred['model_name'],
                model_version=pred['model_version']
            )

        # Get current price
        latest_price = storage.get_latest_price(symbol)
        current_price = latest_price.close if latest_price else pred_results[0]['current_price']

        return AllPredictionsResponse(
            symbol=symbol,
            current_price=current_price,
            predictions=[
                PredictionResponse(
                    symbol=p['symbol'],
                    prediction_date=p['prediction_date'],
                    target_date=p['target_date'],
                    horizon=p['horizon'],
                    predicted_close=p['predicted_close'],
                    model_name=p['model_name'],
                    model_version=p['model_version'],
                    current_price=p['current_price'],
                    price_change=p['price_change'],
                    price_change_pct=p['price_change_pct']
                )
                for p in pred_results
            ]
        )

    # Return stored predictions
    latest_price = storage.get_latest_price(symbol)
    current_price = latest_price.close if latest_price else 0

    prediction_responses = []
    for p in predictions:
        price_change = p.predicted_close - current_price if current_price else None
        price_change_pct = (price_change / current_price * 100) if current_price else None

        prediction_responses.append(
            PredictionResponse(
                symbol=p.symbol,
                prediction_date=p.prediction_date,
                target_date=p.target_date,
                horizon=p.horizon,
                predicted_close=p.predicted_close,
                actual_close=p.actual_close,
                model_name=p.model_name,
                model_version=p.model_version,
                current_price=current_price,
                price_change=round(price_change, 2) if price_change else None,
                price_change_pct=round(price_change_pct, 2) if price_change_pct else None
            )
        )

    return AllPredictionsResponse(
        symbol=symbol,
        current_price=current_price,
        predictions=prediction_responses
    )


@router.get("/{symbol}/{horizon}", response_model=PredictionResponse)
async def get_prediction_by_horizon(
    symbol: str,
    horizon: PredictionHorizon,
    db: Session = Depends(get_db)
):
    """
    Get prediction for a specific horizon.
    """
    symbol = symbol.upper()
    storage = StockDataStorage(db)
    engine = PredictionEngine()

    # Get latest stored prediction for this horizon
    predictions = storage.get_predictions(symbol, horizon=horizon.value)

    if predictions:
        p = predictions[0]
        latest_price = storage.get_latest_price(symbol)
        current_price = latest_price.close if latest_price else 0
        price_change = p.predicted_close - current_price if current_price else None
        price_change_pct = (price_change / current_price * 100) if current_price else None

        return PredictionResponse(
            symbol=p.symbol,
            prediction_date=p.prediction_date,
            target_date=p.target_date,
            horizon=p.horizon,
            predicted_close=p.predicted_close,
            actual_close=p.actual_close,
            model_name=p.model_name,
            model_version=p.model_version,
            current_price=current_price,
            price_change=round(price_change, 2) if price_change else None,
            price_change_pct=round(price_change_pct, 2) if price_change_pct else None
        )

    # Generate prediction
    prices_df = storage.get_stock_prices(symbol)
    features_df = storage.get_features(symbol)

    if prices_df.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No data available for {symbol}. Please refresh data first."
        )

    prediction = engine.predict(symbol, horizon.value, prices_df, features_df)

    if not prediction:
        raise HTTPException(
            status_code=404,
            detail=f"No trained model available for {symbol}/{horizon.value}. Please train models first."
        )

    # Save prediction
    storage.save_prediction(
        symbol=prediction['symbol'],
        prediction_date=prediction['prediction_date'],
        target_date=prediction['target_date'],
        horizon=prediction['horizon'],
        predicted_close=prediction['predicted_close'],
        model_name=prediction['model_name'],
        model_version=prediction['model_version']
    )

    return PredictionResponse(
        symbol=prediction['symbol'],
        prediction_date=prediction['prediction_date'],
        target_date=prediction['target_date'],
        horizon=prediction['horizon'],
        predicted_close=prediction['predicted_close'],
        model_name=prediction['model_name'],
        model_version=prediction['model_version'],
        current_price=prediction['current_price'],
        price_change=prediction['price_change'],
        price_change_pct=prediction['price_change_pct']
    )


@router.post("/{symbol}/refresh")
async def refresh_predictions(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Generate fresh predictions for all horizons.
    """
    symbol = symbol.upper()
    storage = StockDataStorage(db)
    engine = PredictionEngine()

    # Get data
    prices_df = storage.get_stock_prices(symbol)
    features_df = storage.get_features(symbol)

    if prices_df.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No data available for {symbol}. Please refresh data first."
        )

    # Generate predictions
    predictions = engine.predict_all_horizons(symbol, prices_df, features_df)

    if not predictions:
        raise HTTPException(
            status_code=404,
            detail=f"No trained models available for {symbol}. Please train models first."
        )

    # Save predictions
    for pred in predictions:
        storage.save_prediction(
            symbol=pred['symbol'],
            prediction_date=pred['prediction_date'],
            target_date=pred['target_date'],
            horizon=pred['horizon'],
            predicted_close=pred['predicted_close'],
            model_name=pred['model_name'],
            model_version=pred['model_version']
        )

    return {
        "message": f"Generated {len(predictions)} predictions for {symbol}",
        "predictions": predictions
    }


@router.get("/{symbol}/status")
async def get_model_status(symbol: str):
    """
    Get status of trained models for a symbol.
    """
    symbol = symbol.upper()
    engine = PredictionEngine()

    status = engine.get_model_status(symbol)

    return {
        "symbol": symbol,
        "horizons": status
    }
