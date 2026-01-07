import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { format, parseISO } from 'date-fns';
import type { StockPrice } from '../types';

interface VolumeChartProps {
  prices: StockPrice[];
  height?: number;
}

export default function VolumeChart({ prices, height = 150 }: VolumeChartProps) {
  const data = prices.map((p) => ({
    date: p.date,
    volume: p.volume,
    color: p.close >= p.open ? '#22c55e' : '#ef4444',
  }));

  const formatXAxis = (date: string) => {
    try {
      return format(parseISO(date), 'MMM d');
    } catch {
      return date;
    }
  };

  const formatVolume = (value: number) => {
    if (value >= 1e9) return `${(value / 1e9).toFixed(1)}B`;
    if (value >= 1e6) return `${(value / 1e6).toFixed(1)}M`;
    if (value >= 1e3) return `${(value / 1e3).toFixed(1)}K`;
    return value.toString();
  };

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
        <XAxis
          dataKey="date"
          tickFormatter={formatXAxis}
          tick={{ fontSize: 12 }}
          stroke="#9ca3af"
        />
        <YAxis
          tickFormatter={formatVolume}
          tick={{ fontSize: 12 }}
          stroke="#9ca3af"
        />
        <Tooltip
          labelFormatter={(date) => {
            try {
              return format(parseISO(date as string), 'MMM d, yyyy');
            } catch {
              return date;
            }
          }}
          formatter={(value: number) => [formatVolume(value), 'Volume']}
          contentStyle={{
            backgroundColor: '#1f2937',
            border: 'none',
            borderRadius: '8px',
            color: '#fff',
          }}
        />
        <Bar dataKey="volume" fill="#6b7280" />
      </BarChart>
    </ResponsiveContainer>
  );
}
