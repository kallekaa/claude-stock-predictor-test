export interface StockPrice {
  symbol: string;
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface Feature {
  symbol: string;
  date: string;
  sma_5?: number;
  sma_10?: number;
  sma_20?: number;
  sma_50?: number;
  sma_200?: number;
  ema_5?: number;
  ema_10?: number;
  ema_20?: number;
  rsi_14?: number;
  macd?: number;
  macd_signal?: number;
  macd_histogram?: number;
  roc?: number;
  bb_upper?: number;
  bb_middle?: number;
  bb_lower?: number;
  atr?: number;
  volume_sma?: number;
  volume_change_pct?: number;
  daily_return?: number;
  rolling_return_5?: number;
  rolling_return_10?: number;
  rolling_return_20?: number;
}

export interface HistoryResponse {
  prices: StockPrice[];
  features?: Feature[];
}

export interface Prediction {
  symbol: string;
  prediction_date: string;
  target_date: string;
  horizon: string;
  predicted_close: number;
  actual_close?: number;
  model_name: string;
  model_version?: string;
  current_price?: number;
  price_change?: number;
  price_change_pct?: number;
}

export interface AllPredictionsResponse {
  symbol: string;
  current_price: number;
  predictions: Prediction[];
}

export interface ModelPerformance {
  symbol: string;
  horizon: string;
  model_name: string;
  model_version?: string;
  mae?: number;
  rmse?: number;
  mape?: number;
  directional_accuracy?: number;
  training_start_date?: string;
  training_end_date?: string;
  test_start_date?: string;
  test_end_date?: string;
  is_production: boolean;
}

export interface Config {
  symbol: string;
  data_history_years: number;
  available_horizons: string[];
}

export interface ModelStatus {
  symbol: string;
  horizons: Record<string, {
    available: boolean;
    model_name?: string;
    version?: string;
    metrics?: Record<string, number>;
    registered_at?: string;
  }>;
}

export type TimeRange = '1M' | '3M' | '6M' | '1Y' | '2Y' | 'ALL';

export const HORIZON_LABELS: Record<string, string> = {
  '1d': '1 Day',
  '3d': '3 Days',
  '7d': '7 Days',
  'weekly': 'Weekly',
  'monthly': 'Monthly',
};
