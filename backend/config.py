from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./database.db"

    # Stock configuration
    default_stock_symbol: str = "AAPL"
    data_history_years: int = 2

    # MLflow
    mlflow_tracking_uri: str = "sqlite:///./mlruns.db"
    mlflow_experiment_name: str = "stock_prediction"

    # API
    api_prefix: str = "/api"

    # Paths
    base_dir: Path = Path(__file__).parent.parent
    models_dir: Path = base_dir / "models_registry"

    class Config:
        env_file = ".env"


settings = Settings()

# Ensure directories exist
settings.models_dir.mkdir(exist_ok=True)
