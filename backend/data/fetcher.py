import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class StockDataFetcher:
    def __init__(self):
        pass

    def fetch_historical_data(
        self,
        symbol: str,
        years: int = 2,
        end_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Fetch historical OHLCV data for a stock symbol.

        Args:
            symbol: Stock ticker symbol (e.g., 'AAPL')
            years: Number of years of historical data to fetch
            end_date: End date for data (defaults to today)

        Returns:
            DataFrame with columns: date, open, high, low, close, volume
        """
        if end_date is None:
            end_date = datetime.now()

        start_date = end_date - timedelta(days=years * 365)

        logger.info(f"Fetching data for {symbol} from {start_date.date()} to {end_date.date()}")

        ticker = yf.Ticker(symbol)
        df = ticker.history(start=start_date, end=end_date)

        if df.empty:
            raise ValueError(f"No data found for symbol: {symbol}")

        # Reset index to make date a column
        df = df.reset_index()

        # Rename columns to lowercase
        df.columns = [col.lower() for col in df.columns]

        # Keep only required columns
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']]

        # Convert date to date type (remove timezone info)
        df['date'] = pd.to_datetime(df['date']).dt.date

        # Add symbol column
        df['symbol'] = symbol

        logger.info(f"Fetched {len(df)} rows of data for {symbol}")

        return df

    def fetch_latest_data(self, symbol: str, days: int = 5) -> pd.DataFrame:
        """
        Fetch the most recent data for a stock symbol.

        Args:
            symbol: Stock ticker symbol
            days: Number of days to fetch

        Returns:
            DataFrame with recent OHLCV data
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days + 5)  # Extra buffer for weekends

        ticker = yf.Ticker(symbol)
        df = ticker.history(start=start_date, end=end_date)

        if df.empty:
            raise ValueError(f"No recent data found for symbol: {symbol}")

        df = df.reset_index()
        df.columns = [col.lower() for col in df.columns]
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
        df['date'] = pd.to_datetime(df['date']).dt.date
        df['symbol'] = symbol

        return df.tail(days)

    def get_current_price(self, symbol: str) -> dict:
        """
        Get the current/latest price for a symbol.

        Returns:
            Dict with current price info
        """
        ticker = yf.Ticker(symbol)
        info = ticker.info

        return {
            'symbol': symbol,
            'current_price': info.get('regularMarketPrice') or info.get('previousClose'),
            'previous_close': info.get('previousClose'),
            'market_cap': info.get('marketCap'),
            'name': info.get('shortName', symbol)
        }

    def validate_symbol(self, symbol: str) -> bool:
        """
        Check if a stock symbol is valid.
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return 'regularMarketPrice' in info or 'previousClose' in info
        except Exception:
            return False
