import { useState, useEffect, useMemo } from 'react';
import { RefreshCw } from 'lucide-react';
import { subMonths, subYears, format } from 'date-fns';

import PriceChart from '../components/PriceChart';
import VolumeChart from '../components/VolumeChart';
import DateRangeSelector from '../components/DateRangeSelector';
import LoadingSpinner from '../components/LoadingSpinner';
import { stocksApi } from '../services/api';
import type { StockPrice, Feature, TimeRange } from '../types';

interface HistoryProps {
  symbol: string;
}

export default function History({ symbol }: HistoryProps) {
  const [allPrices, setAllPrices] = useState<StockPrice[]>([]);
  const [allFeatures, setAllFeatures] = useState<Feature[]>([]);
  const [timeRange, setTimeRange] = useState<TimeRange>('6M');
  const [showMA, setShowMA] = useState(true);
  const [showBB, setShowBB] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const history = await stocksApi.getHistory(symbol, undefined, undefined, true);
      setAllPrices(history.prices);
      setAllFeatures(history.features || []);
    } catch (err) {
      setError('Failed to load historical data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [symbol]);

  const filteredData = useMemo(() => {
    if (allPrices.length === 0) return { prices: [], features: [] };

    const now = new Date();
    let startDate: Date;

    switch (timeRange) {
      case '1M':
        startDate = subMonths(now, 1);
        break;
      case '3M':
        startDate = subMonths(now, 3);
        break;
      case '6M':
        startDate = subMonths(now, 6);
        break;
      case '1Y':
        startDate = subYears(now, 1);
        break;
      case '2Y':
        startDate = subYears(now, 2);
        break;
      case 'ALL':
      default:
        return { prices: allPrices, features: allFeatures };
    }

    const startDateStr = format(startDate, 'yyyy-MM-dd');
    const prices = allPrices.filter((p) => p.date >= startDateStr);
    const features = allFeatures.filter((f) => f.date >= startDateStr);

    return { prices, features };
  }, [allPrices, allFeatures, timeRange]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <LoadingSpinner size="lg" text="Loading historical data..." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
            {symbol} Historical Data
          </h2>
          <p className="text-gray-500 dark:text-gray-400">
            {filteredData.prices.length} trading days
          </p>
        </div>
        <button
          onClick={fetchData}
          className="flex items-center gap-2 px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh
        </button>
      </div>

      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-red-600 dark:text-red-400 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {/* Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <DateRangeSelector selected={timeRange} onChange={setTimeRange} />

        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={showMA}
              onChange={(e) => setShowMA(e.target.checked)}
              className="w-4 h-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">
              Moving Averages
            </span>
          </label>

          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={showBB}
              onChange={(e) => setShowBB(e.target.checked)}
              className="w-4 h-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">
              Bollinger Bands
            </span>
          </label>
        </div>
      </div>

      {/* Price Chart */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Price Chart
        </h3>
        {filteredData.prices.length > 0 ? (
          <PriceChart
            prices={filteredData.prices}
            features={filteredData.features}
            showMA={showMA}
            showBB={showBB}
            height={400}
          />
        ) : (
          <div className="flex items-center justify-center h-64 text-gray-500">
            No data available for the selected period
          </div>
        )}
      </div>

      {/* Volume Chart */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Volume
        </h3>
        {filteredData.prices.length > 0 ? (
          <VolumeChart prices={filteredData.prices} height={200} />
        ) : (
          <div className="flex items-center justify-center h-32 text-gray-500">
            No data available
          </div>
        )}
      </div>

      {/* Data Table */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            Price Data
          </h3>
        </div>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full">
            <thead className="bg-gray-50 dark:bg-gray-900 sticky top-0">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Date
                </th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Open
                </th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  High
                </th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Low
                </th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Close
                </th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Volume
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
              {[...filteredData.prices].reverse().slice(0, 50).map((price) => (
                <tr key={price.date} className="hover:bg-gray-50 dark:hover:bg-gray-700/50">
                  <td className="px-6 py-3 text-sm text-gray-900 dark:text-white">
                    {price.date}
                  </td>
                  <td className="px-6 py-3 text-sm text-right text-gray-600 dark:text-gray-300">
                    ${price.open.toFixed(2)}
                  </td>
                  <td className="px-6 py-3 text-sm text-right text-gray-600 dark:text-gray-300">
                    ${price.high.toFixed(2)}
                  </td>
                  <td className="px-6 py-3 text-sm text-right text-gray-600 dark:text-gray-300">
                    ${price.low.toFixed(2)}
                  </td>
                  <td className="px-6 py-3 text-sm text-right font-medium text-gray-900 dark:text-white">
                    ${price.close.toFixed(2)}
                  </td>
                  <td className="px-6 py-3 text-sm text-right text-gray-600 dark:text-gray-300">
                    {(price.volume / 1e6).toFixed(2)}M
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
