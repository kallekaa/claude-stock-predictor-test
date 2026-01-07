import { useState, useEffect } from 'react';
import { Play, RefreshCw, CheckCircle, XCircle, Clock } from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

import LoadingSpinner from '../components/LoadingSpinner';
import { modelsApi, stocksApi } from '../services/api';
import type { ModelPerformance } from '../types';
import { HORIZON_LABELS } from '../types';

interface ModelsProps {
  symbol: string;
}

export default function Models({ symbol }: ModelsProps) {
  const [performances, setPerformances] = useState<ModelPerformance[]>([]);
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [trainingStatus, setTrainingStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchPerformance = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await modelsApi.getPerformance(symbol);
      setPerformances(data);
    } catch (err) {
      setError('Failed to load model performance');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPerformance();
  }, [symbol]);

  const handleTrain = async () => {
    setTraining(true);
    setTrainingStatus('Preparing data...');
    setError(null);

    try {
      // First refresh data
      setTrainingStatus('Fetching latest stock data...');
      await stocksApi.refreshData(symbol);

      // Train models synchronously for better feedback
      setTrainingStatus('Training models (this may take a few minutes)...');
      const result = await modelsApi.trainSync(symbol);

      setTrainingStatus(null);

      // Show results
      const successCount = result.results.filter(
        (r: { status: string }) => r.status === 'success'
      ).length;

      if (successCount > 0) {
        await fetchPerformance();
        alert(`Successfully trained ${successCount} models!`);
      } else {
        setError('Training completed but no models were successful. Check console for details.');
      }
    } catch (err) {
      setError('Training failed. Please try again.');
      console.error(err);
    } finally {
      setTraining(false);
      setTrainingStatus(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <LoadingSpinner size="lg" text="Loading model performance..." />
      </div>
    );
  }

  const chartData = performances.map((p) => ({
    horizon: HORIZON_LABELS[p.horizon] || p.horizon,
    MAE: p.mae,
    RMSE: p.rmse,
    MAPE: p.mape,
    'Dir. Acc.': p.directional_accuracy,
  }));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
            {symbol} Model Performance
          </h2>
          <p className="text-gray-500 dark:text-gray-400">
            {performances.length} trained models
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={fetchPerformance}
            className="flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <button
            onClick={handleTrain}
            disabled={training}
            className="flex items-center gap-2 px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors disabled:opacity-50"
          >
            <Play className={`w-4 h-4 ${training ? 'animate-pulse' : ''}`} />
            {training ? 'Training...' : 'Train Models'}
          </button>
        </div>
      </div>

      {/* Training Status */}
      {trainingStatus && (
        <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 text-blue-600 dark:text-blue-400 px-4 py-3 rounded-lg flex items-center gap-2">
          <Clock className="w-5 h-5 animate-spin" />
          {trainingStatus}
        </div>
      )}

      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-red-600 dark:text-red-400 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {performances.length === 0 && !training && (
        <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 text-yellow-600 dark:text-yellow-400 px-4 py-6 rounded-lg text-center">
          <p className="text-lg font-medium mb-2">No trained models yet</p>
          <p className="text-sm mb-4">
            Click "Train Models" to train ML models for all prediction horizons.
          </p>
          <button
            onClick={handleTrain}
            disabled={training}
            className="inline-flex items-center gap-2 px-6 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors"
          >
            <Play className="w-4 h-4" />
            Start Training
          </button>
        </div>
      )}

      {performances.length > 0 && (
        <>
          {/* Performance Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
            {performances.map((perf) => (
              <div
                key={perf.horizon}
                className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4"
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    {HORIZON_LABELS[perf.horizon] || perf.horizon}
                  </span>
                  {perf.is_production ? (
                    <CheckCircle className="w-5 h-5 text-green-500" />
                  ) : (
                    <XCircle className="w-5 h-5 text-gray-400" />
                  )}
                </div>

                <p className="text-lg font-bold text-gray-900 dark:text-white mb-1">
                  {perf.model_name}
                </p>

                <div className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500 dark:text-gray-400">MAE:</span>
                    <span className="font-medium text-gray-900 dark:text-white">
                      ${perf.mae?.toFixed(2)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500 dark:text-gray-400">MAPE:</span>
                    <span className="font-medium text-gray-900 dark:text-white">
                      {perf.mape?.toFixed(2)}%
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500 dark:text-gray-400">Dir. Acc:</span>
                    <span className="font-medium text-gray-900 dark:text-white">
                      {perf.directional_accuracy?.toFixed(1)}%
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Metrics Chart */}
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Model Metrics Comparison
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="horizon" tick={{ fontSize: 12 }} stroke="#9ca3af" />
                <YAxis tick={{ fontSize: 12 }} stroke="#9ca3af" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#fff',
                  }}
                />
                <Legend />
                <Bar dataKey="MAE" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="MAPE" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Directional Accuracy Chart */}
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Directional Accuracy (%)
            </h3>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="horizon" tick={{ fontSize: 12 }} stroke="#9ca3af" />
                <YAxis
                  domain={[0, 100]}
                  tickFormatter={(value) => `${value}%`}
                  tick={{ fontSize: 12 }}
                  stroke="#9ca3af"
                />
                <Tooltip
                  formatter={(value: number) => [`${value?.toFixed(1)}%`, 'Directional Accuracy']}
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#fff',
                  }}
                />
                <Bar dataKey="Dir. Acc." fill="#22c55e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Details Table */}
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                Model Details
              </h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50 dark:bg-gray-900">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Horizon
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Model
                    </th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      MAE
                    </th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      RMSE
                    </th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      MAPE
                    </th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Dir. Acc.
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                      Training Period
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                  {performances.map((perf) => (
                    <tr key={perf.horizon} className="hover:bg-gray-50 dark:hover:bg-gray-700/50">
                      <td className="px-6 py-4 text-sm font-medium text-gray-900 dark:text-white">
                        {HORIZON_LABELS[perf.horizon] || perf.horizon}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-600 dark:text-gray-300">
                        {perf.model_name}
                      </td>
                      <td className="px-6 py-4 text-sm text-right text-gray-600 dark:text-gray-300">
                        ${perf.mae?.toFixed(2)}
                      </td>
                      <td className="px-6 py-4 text-sm text-right text-gray-600 dark:text-gray-300">
                        ${perf.rmse?.toFixed(2)}
                      </td>
                      <td className="px-6 py-4 text-sm text-right text-gray-600 dark:text-gray-300">
                        {perf.mape?.toFixed(2)}%
                      </td>
                      <td className="px-6 py-4 text-sm text-right text-gray-600 dark:text-gray-300">
                        {perf.directional_accuracy?.toFixed(1)}%
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-600 dark:text-gray-300">
                        {perf.training_start_date} to {perf.training_end_date}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
