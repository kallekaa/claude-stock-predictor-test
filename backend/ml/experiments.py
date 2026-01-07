import mlflow
from mlflow.tracking import MlflowClient
from typing import Dict, Any, Optional
import logging
from datetime import datetime

from backend.config import settings

logger = logging.getLogger(__name__)


class ExperimentTracker:
    def __init__(self):
        mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
        self.client = MlflowClient()
        self._ensure_experiment_exists()

    def _ensure_experiment_exists(self):
        """Create experiment if it doesn't exist."""
        experiment = mlflow.get_experiment_by_name(settings.mlflow_experiment_name)
        if experiment is None:
            mlflow.create_experiment(settings.mlflow_experiment_name)
            logger.info(f"Created MLflow experiment: {settings.mlflow_experiment_name}")

    def start_run(
        self,
        run_name: str,
        tags: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Start a new MLflow run.

        Returns:
            Run ID
        """
        mlflow.set_experiment(settings.mlflow_experiment_name)
        run = mlflow.start_run(run_name=run_name, tags=tags)
        logger.info(f"Started MLflow run: {run_name} (ID: {run.info.run_id})")
        return run.info.run_id

    def end_run(self):
        """End the current MLflow run."""
        mlflow.end_run()

    def log_params(self, params: Dict[str, Any]):
        """Log parameters to current run."""
        for key, value in params.items():
            mlflow.log_param(key, value)

    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None):
        """Log metrics to current run."""
        for key, value in metrics.items():
            if value is not None and not (isinstance(value, float) and (value != value)):  # Check for NaN
                mlflow.log_metric(key, value, step=step)

    def log_model(
        self,
        model: Any,
        artifact_path: str,
        model_type: str = "sklearn"
    ):
        """
        Log model to MLflow.

        Args:
            model: Trained model object
            artifact_path: Path within the run's artifact directory
            model_type: Type of model ('sklearn', 'xgboost', 'lightgbm', 'prophet')
        """
        if model_type == "prophet":
            mlflow.prophet.log_model(model, artifact_path)
        elif model_type == "xgboost":
            mlflow.xgboost.log_model(model, artifact_path)
        elif model_type == "lightgbm":
            mlflow.lightgbm.log_model(model, artifact_path)
        else:
            mlflow.sklearn.log_model(model, artifact_path)

        logger.info(f"Logged {model_type} model to {artifact_path}")

    def log_artifact(self, local_path: str, artifact_path: Optional[str] = None):
        """Log an artifact file."""
        mlflow.log_artifact(local_path, artifact_path)

    def log_dict(self, data: Dict, artifact_file: str):
        """Log a dictionary as a JSON artifact."""
        mlflow.log_dict(data, artifact_file)

    def get_run(self, run_id: str):
        """Get run by ID."""
        return self.client.get_run(run_id)

    def search_runs(
        self,
        filter_string: str = "",
        order_by: Optional[list] = None,
        max_results: int = 100
    ):
        """
        Search for runs matching criteria.

        Args:
            filter_string: MLflow search filter (e.g., "metrics.mae < 10")
            order_by: List of columns to order by (e.g., ["metrics.mae ASC"])
            max_results: Maximum number of results to return
        """
        experiment = mlflow.get_experiment_by_name(settings.mlflow_experiment_name)
        if experiment is None:
            return []

        return mlflow.search_runs(
            experiment_ids=[experiment.experiment_id],
            filter_string=filter_string,
            order_by=order_by,
            max_results=max_results
        )

    def get_best_run(
        self,
        symbol: str,
        horizon: str,
        metric: str = "mae"
    ) -> Optional[Dict]:
        """
        Get the best run for a given symbol and horizon.

        Args:
            symbol: Stock symbol
            horizon: Prediction horizon
            metric: Metric to optimize (lower is better)

        Returns:
            Dict with run info or None if no runs found
        """
        filter_string = f"tags.symbol = '{symbol}' and tags.horizon = '{horizon}'"
        order_by = [f"metrics.{metric} ASC"]

        runs = self.search_runs(filter_string=filter_string, order_by=order_by, max_results=1)

        if runs.empty:
            return None

        best_run = runs.iloc[0]
        return {
            'run_id': best_run['run_id'],
            'model_name': best_run.get('tags.model_name', 'unknown'),
            'mae': best_run.get(f'metrics.{metric}'),
            'rmse': best_run.get('metrics.rmse'),
            'mape': best_run.get('metrics.mape'),
            'directional_accuracy': best_run.get('metrics.directional_accuracy')
        }

    def compare_runs(self, symbol: str, horizon: str) -> list:
        """
        Compare all runs for a given symbol and horizon.

        Returns:
            List of run summaries sorted by MAE
        """
        filter_string = f"tags.symbol = '{symbol}' and tags.horizon = '{horizon}'"
        order_by = ["metrics.mae ASC"]

        runs = self.search_runs(filter_string=filter_string, order_by=order_by)

        if runs.empty:
            return []

        results = []
        for _, run in runs.iterrows():
            results.append({
                'run_id': run['run_id'],
                'model_name': run.get('tags.model_name', 'unknown'),
                'mae': run.get('metrics.mae'),
                'rmse': run.get('metrics.rmse'),
                'mape': run.get('metrics.mape'),
                'directional_accuracy': run.get('metrics.directional_accuracy'),
                'start_time': run.get('start_time')
            })

        return results
