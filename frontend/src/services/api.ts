import axios from 'axios';
import type {
  HistoryResponse,
  AllPredictionsResponse,
  Prediction,
  ModelPerformance,
  Config,
  ModelStatus,
} from '../types';

const API_BASE = '/api';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const stocksApi = {
  getHistory: async (
    symbol: string,
    startDate?: string,
    endDate?: string,
    includeFeatures = false
  ): Promise<HistoryResponse> => {
    const params = new URLSearchParams();
    if (startDate) params.append('start_date', startDate);
    if (endDate) params.append('end_date', endDate);
    if (includeFeatures) params.append('include_features', 'true');

    const response = await api.get(`/stocks/${symbol}/history?${params}`);
    return response.data;
  },

  refreshData: async (symbol: string) => {
    const response = await api.post(`/stocks/${symbol}/refresh`);
    return response.data;
  },

  getCurrentPrice: async (symbol: string) => {
    const response = await api.get(`/stocks/${symbol}/current`);
    return response.data;
  },

  validateSymbol: async (symbol: string): Promise<{ symbol: string; valid: boolean }> => {
    const response = await api.get(`/stocks/${symbol}/validate`);
    return response.data;
  },

  getConfig: async (): Promise<Config> => {
    const response = await api.get('/stocks/config');
    return response.data;
  },

  updateConfig: async (symbol: string): Promise<Config> => {
    const response = await api.put('/stocks/config', { symbol });
    return response.data;
  },
};

export const predictionsApi = {
  getAll: async (symbol: string): Promise<AllPredictionsResponse> => {
    const response = await api.get(`/predictions/${symbol}`);
    return response.data;
  },

  getByHorizon: async (symbol: string, horizon: string): Promise<Prediction> => {
    const response = await api.get(`/predictions/${symbol}/${horizon}`);
    return response.data;
  },

  refresh: async (symbol: string) => {
    const response = await api.post(`/predictions/${symbol}/refresh`);
    return response.data;
  },

  getStatus: async (symbol: string): Promise<ModelStatus> => {
    const response = await api.get(`/predictions/${symbol}/status`);
    return response.data;
  },
};

export const modelsApi = {
  train: async (symbol: string) => {
    const response = await api.post(`/models/${symbol}/train`);
    return response.data;
  },

  trainSync: async (symbol: string, horizon?: string) => {
    const params = horizon ? `?horizon=${horizon}` : '';
    const response = await api.post(`/models/${symbol}/train/sync${params}`);
    return response.data;
  },

  getPerformance: async (
    symbol?: string,
    horizon?: string,
    productionOnly = true
  ): Promise<ModelPerformance[]> => {
    const params = new URLSearchParams();
    if (symbol) params.append('symbol', symbol);
    if (horizon) params.append('horizon', horizon);
    params.append('production_only', String(productionOnly));

    const response = await api.get(`/models/performance?${params}`);
    return response.data;
  },

  getRegistry: async () => {
    const response = await api.get('/models/registry');
    return response.data;
  },

  getExperiments: async (symbol: string, horizon?: string) => {
    const params = horizon ? `?horizon=${horizon}` : '';
    const response = await api.get(`/models/experiments/${symbol}${params}`);
    return response.data;
  },
};

export default api;
