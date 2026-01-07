"""
Stock Price Predictor Application

Run the backend server:
    python main.py serve

Or use uvicorn directly:
    uvicorn backend.api.main:app --reload
"""
import sys


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        import uvicorn
        uvicorn.run(
            "backend.api.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            reload_excludes=[".venv", "__pycache__", "*.pyc", "models_registry", "mlruns", "*.db"]
        )
    else:
        print("Stock Price Predictor")
        print("=" * 40)
        print("\nUsage:")
        print("  python main.py serve    - Start the API server")
        print("\nOr use uvicorn directly:")
        print("  uvicorn backend.api.main:app --reload")
        print("\nAPI Documentation:")
        print("  http://localhost:8000/docs")


if __name__ == "__main__":
    main()
