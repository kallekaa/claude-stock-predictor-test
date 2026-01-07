import os
import joblib
import json
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
import logging
from pathlib import Path

from backend.config import settings

logger = logging.getLogger(__name__)


class ModelRegistry:
    def __init__(self):
        self.registry_dir = settings.models_dir
        self.registry_dir.mkdir(exist_ok=True)
        self.metadata_file = self.registry_dir / "registry_metadata.json"
        self._load_metadata()

    def _load_metadata(self):
        """Load registry metadata from file."""
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                self.metadata = json.load(f)
        else:
            self.metadata = {'models': {}}

    def _save_metadata(self):
        """Save registry metadata to file."""
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=2, default=str)

    def _get_model_key(self, symbol: str, horizon: str) -> str:
        """Generate unique key for a model."""
        return f"{symbol}_{horizon}"

    def register_model(
        self,
        model: Any,
        scaler: Any,
        symbol: str,
        horizon: str,
        model_name: str,
        feature_cols: list,
        metrics: Dict[str, float],
        train_start_date: Any,
        train_end_date: Any,
        test_start_date: Any,
        test_end_date: Any
    ) -> str:
        """
        Register a model in the registry.

        Returns:
            Model version string
        """
        model_key = self._get_model_key(symbol, horizon)
        version = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Create directory for this model
        model_dir = self.registry_dir / model_key / version
        model_dir.mkdir(parents=True, exist_ok=True)

        # Save model
        model_path = model_dir / "model.joblib"
        joblib.dump(model, model_path)

        # Save scaler if exists
        if scaler is not None:
            scaler_path = model_dir / "scaler.joblib"
            joblib.dump(scaler, scaler_path)

        # Save feature columns
        features_path = model_dir / "features.json"
        with open(features_path, 'w') as f:
            json.dump(feature_cols, f)

        # Update metadata
        model_info = {
            'version': version,
            'model_name': model_name,
            'symbol': symbol,
            'horizon': horizon,
            'feature_cols': feature_cols,
            'metrics': metrics,
            'train_start_date': str(train_start_date),
            'train_end_date': str(train_end_date),
            'test_start_date': str(test_start_date),
            'test_end_date': str(test_end_date),
            'registered_at': datetime.now().isoformat(),
            'model_path': str(model_path),
            'has_scaler': scaler is not None
        }

        if model_key not in self.metadata['models']:
            self.metadata['models'][model_key] = {'versions': [], 'production': None}

        self.metadata['models'][model_key]['versions'].append(model_info)
        self.metadata['models'][model_key]['production'] = version

        self._save_metadata()

        logger.info(f"Registered model {model_name} for {symbol}/{horizon} (version: {version})")

        return version

    def get_production_model(
        self,
        symbol: str,
        horizon: str
    ) -> Optional[Tuple[Any, Any, list, Dict]]:
        """
        Load the production model for a symbol/horizon.

        Returns:
            Tuple of (model, scaler, feature_cols, metadata) or None
        """
        model_key = self._get_model_key(symbol, horizon)

        if model_key not in self.metadata['models']:
            logger.warning(f"No model registered for {symbol}/{horizon}")
            return None

        model_info = self.metadata['models'][model_key]
        production_version = model_info.get('production')

        if production_version is None:
            logger.warning(f"No production model set for {symbol}/{horizon}")
            return None

        # Find version info
        version_info = None
        for v in model_info['versions']:
            if v['version'] == production_version:
                version_info = v
                break

        if version_info is None:
            logger.error(f"Production version {production_version} not found")
            return None

        # Load model
        model_dir = self.registry_dir / model_key / production_version

        model_path = model_dir / "model.joblib"
        if not model_path.exists():
            logger.error(f"Model file not found: {model_path}")
            return None

        model = joblib.load(model_path)

        # Load scaler
        scaler = None
        if version_info.get('has_scaler'):
            scaler_path = model_dir / "scaler.joblib"
            if scaler_path.exists():
                scaler = joblib.load(scaler_path)

        # Load feature columns
        features_path = model_dir / "features.json"
        with open(features_path, 'r') as f:
            feature_cols = json.load(f)

        logger.info(f"Loaded production model for {symbol}/{horizon} (version: {production_version})")

        return model, scaler, feature_cols, version_info

    def get_model_info(self, symbol: str, horizon: str) -> Optional[Dict]:
        """Get metadata for a model without loading it."""
        model_key = self._get_model_key(symbol, horizon)

        if model_key not in self.metadata['models']:
            return None

        model_info = self.metadata['models'][model_key]
        production_version = model_info.get('production')

        for v in model_info['versions']:
            if v['version'] == production_version:
                return v

        return None

    def list_models(self) -> list:
        """List all registered models."""
        models = []
        for model_key, info in self.metadata['models'].items():
            production_version = info.get('production')
            for v in info['versions']:
                models.append({
                    'symbol': v['symbol'],
                    'horizon': v['horizon'],
                    'model_name': v['model_name'],
                    'version': v['version'],
                    'is_production': v['version'] == production_version,
                    'metrics': v['metrics'],
                    'registered_at': v['registered_at']
                })
        return models

    def set_production_version(self, symbol: str, horizon: str, version: str) -> bool:
        """Set a specific version as the production model."""
        model_key = self._get_model_key(symbol, horizon)

        if model_key not in self.metadata['models']:
            return False

        # Verify version exists
        version_exists = any(
            v['version'] == version
            for v in self.metadata['models'][model_key]['versions']
        )

        if not version_exists:
            return False

        self.metadata['models'][model_key]['production'] = version
        self._save_metadata()

        logger.info(f"Set production version for {symbol}/{horizon} to {version}")
        return True

    def delete_model(self, symbol: str, horizon: str, version: str) -> bool:
        """Delete a specific model version."""
        model_key = self._get_model_key(symbol, horizon)

        if model_key not in self.metadata['models']:
            return False

        # Remove from metadata
        versions = self.metadata['models'][model_key]['versions']
        self.metadata['models'][model_key]['versions'] = [
            v for v in versions if v['version'] != version
        ]

        # Update production if needed
        if self.metadata['models'][model_key]['production'] == version:
            remaining = self.metadata['models'][model_key]['versions']
            if remaining:
                self.metadata['models'][model_key]['production'] = remaining[-1]['version']
            else:
                self.metadata['models'][model_key]['production'] = None

        self._save_metadata()

        # Delete files
        model_dir = self.registry_dir / model_key / version
        if model_dir.exists():
            import shutil
            shutil.rmtree(model_dir)

        logger.info(f"Deleted model {symbol}/{horizon} version {version}")
        return True
