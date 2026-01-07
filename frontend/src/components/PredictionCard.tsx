import { TrendingUp, TrendingDown, Calendar } from 'lucide-react';
import { format, parseISO } from 'date-fns';
import type { Prediction } from '../types';
import { HORIZON_LABELS } from '../types';

interface PredictionCardProps {
  prediction: Prediction;
}

export default function PredictionCard({ prediction }: PredictionCardProps) {
  const isPositive = (prediction.price_change ?? 0) >= 0;

  const formatDate = (date: string) => {
    try {
      return format(parseISO(date), 'MMM d, yyyy');
    } catch {
      return date;
    }
  };

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-medium text-gray-500 dark:text-gray-400">
          {HORIZON_LABELS[prediction.horizon] || prediction.horizon}
        </span>
        <span className="text-xs text-gray-400 dark:text-gray-500 flex items-center gap-1">
          <Calendar className="w-3 h-3" />
          {formatDate(prediction.target_date)}
        </span>
      </div>

      <div className="flex items-end justify-between">
        <div>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            ${prediction.predicted_close.toFixed(2)}
          </p>
          {prediction.current_price && (
            <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
              Current: ${prediction.current_price.toFixed(2)}
            </p>
          )}
        </div>

        {prediction.price_change_pct !== undefined && (
          <div
            className={`flex items-center gap-1 px-2 py-1 rounded-lg ${
              isPositive
                ? 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400'
                : 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400'
            }`}
          >
            {isPositive ? (
              <TrendingUp className="w-4 h-4" />
            ) : (
              <TrendingDown className="w-4 h-4" />
            )}
            <span className="text-sm font-medium">
              {isPositive ? '+' : ''}
              {prediction.price_change_pct.toFixed(2)}%
            </span>
          </div>
        )}
      </div>

      <div className="mt-3 pt-3 border-t border-gray-100 dark:border-gray-700">
        <p className="text-xs text-gray-400 dark:text-gray-500">
          Model: {prediction.model_name}
        </p>
      </div>
    </div>
  );
}
