import { useState, useEffect } from 'react';
import { RefreshCw, TrendingUp, TrendingDown, DollarSign, Activity } from 'lucide-react';
import { subMonths, format } from 'date-fns';

import PriceChart from '../components/PriceChart';
import PredictionCard from '../components/PredictionCard';
import LoadingSpinner from '../components/LoadingSpinner';
import { stocksApi, predictionsApi } from '../services/api';
import type { StockPrice, Feature, Prediction } from '../types';

interface DashboardProps {
  symbol: string;
}

export default function Dashboard({ symbol }: DashboardProps) {
  const [prices, setPrices] = useState<StockPrice[]>([]);
  const [features, setFeatures] = useState<Feature[]>([]);
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [currentPrice, setCurrentPrice] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      // Fetch last 3 months of data
      const startDate = format(subMonths(new Date(), 3), 'yyyy-MM-dd');
      const history = await stocksApi.getHistory(symbol, startDate, undefined, true);
      setPrices(history.prices);
      setFeatures(history.features || []);

      // Fetch predictions
      try {
        const predsResponse = await predictionsApi.getAll(symbol);
        setPredictions(predsResponse.predictions);
        setCurrentPrice(predsResponse.current_price);
      } catch {
        // No predictions available yet
        setPredictions([]);
        if (history.prices.length > 0) {
          setCurrentPrice(history.prices[history.prices.length - 1].close);
        }
      }
    } catch (err) {
      setError('Failed to load data. Make sure to refresh data first.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [symbol]);

  const handleRefresh = async () => {
    setLoading(true);
    try {
      await stocksApi.refreshData(symbol);
      await fetchData();
    } catch (err) {
      setError('Failed to refresh data');
      console.error(err);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <LoadingSpinner size="lg" text="Loading dashboard..." />
      </div>
    );
  }

  const latestPrice = prices.length > 0 ? prices[prices.length - 1] : null;
  const previousPrice = prices.length > 1 ? prices[prices.length - 2] : null;
  const dailyChange = latestPrice && previousPrice
    ? latestPrice.close - previousPrice.close
    : 0;
  const dailyChangePct = previousPrice
    ? (dailyChange / previousPrice.close) * 100
    : 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
            {symbol} Dashboard
          </h2>
          <p className="text-gray-500 dark:text-gray-400">
            Stock price overview and predictions
          </p>
        </div>
        <button
          onClick={handleRefresh}
          className="flex items-center gap-2 px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh Data
        </button>
      </div>

      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-red-600 dark:text-red-400 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
          <div className="flex items-center justify-between">
            <span className="text-gray-500 dark:text-gray-400 text-sm">Current Price</span>
            <DollarSign className="w-5 h-5 text-primary-500" />
          </div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white mt-2">
            ${currentPrice.toFixed(2)}
          </p>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
          <div className="flex items-center justify-between">
            <span className="text-gray-500 dark:text-gray-400 text-sm">Daily Change</span>
            {dailyChange >= 0 ? (
              <TrendingUp className="w-5 h-5 text-green-500" />
            ) : (
              <TrendingDown className="w-5 h-5 text-red-500" />
            )}
          </div>
          <p className={`text-2xl font-bold mt-2 ${dailyChange >= 0 ? 'text-green-500' : 'text-red-500'}`}>
            {dailyChange >= 0 ? '+' : ''}{dailyChange.toFixed(2)} ({dailyChangePct.toFixed(2)}%)
          </p>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
          <div className="flex items-center justify-between">
            <span className="text-gray-500 dark:text-gray-400 text-sm">Day Range</span>
            <Activity className="w-5 h-5 text-primary-500" />
          </div>
          <p className="text-lg font-bold text-gray-900 dark:text-white mt-2">
            ${latestPrice?.low.toFixed(2)} - ${latestPrice?.high.toFixed(2)}
          </p>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
          <div className="flex items-center justify-between">
            <span className="text-gray-500 dark:text-gray-400 text-sm">Models Available</span>
            <Activity className="w-5 h-5 text-primary-500" />
          </div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white mt-2">
            {predictions.length} / 5
          </p>
        </div>
      </div>

      {/* Price Chart */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Price History (3 Months)
        </h3>
        {prices.length > 0 ? (
          <PriceChart
            prices={prices}
            features={features}
            predictions={predictions}
            showMA
            height={350}
          />
        ) : (
          <div className="flex items-center justify-center h-64 text-gray-500">
            No price data available. Click "Refresh Data" to fetch.
          </div>
        )}
      </div>

      {/* Predictions */}
      <div>
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Price Predictions
        </h3>
        {predictions.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
            {predictions.map((pred) => (
              <PredictionCard key={pred.horizon} prediction={pred} />
            ))}
          </div>
        ) : (
          <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 text-yellow-600 dark:text-yellow-400 px-4 py-3 rounded-lg">
            No predictions available. Train models first from the Model Performance page.
          </div>
        )}
      </div>
    </div>
  );
}
