import { useMemo } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { format, parseISO } from 'date-fns';
import type { StockPrice, Feature, Prediction } from '../types';

interface PriceChartProps {
  prices: StockPrice[];
  features?: Feature[];
  predictions?: Prediction[];
  showMA?: boolean;
  showBB?: boolean;
  height?: number;
}

export default function PriceChart({
  prices,
  features,
  predictions,
  showMA = false,
  showBB = false,
  height = 400,
}: PriceChartProps) {
  const data = useMemo(() => {
    const featureMap = new Map(
      features?.map((f) => [f.date, f]) ?? []
    );

    // Historical price data
    const historicalData = prices.map((p) => {
      const feature = featureMap.get(p.date);
      return {
        date: p.date,
        close: p.close,
        high: p.high,
        low: p.low,
        sma_20: feature?.sma_20,
        sma_50: feature?.sma_50,
        ema_20: feature?.ema_20,
        bb_upper: feature?.bb_upper,
        bb_lower: feature?.bb_lower,
        predicted: undefined as number | undefined,
        isPrediction: false,
      };
    });

    // Add prediction points extending into the future
    if (predictions?.length && prices.length > 0) {
      const lastPrice = prices[prices.length - 1];

      // Add bridge point: last actual price also as start of prediction line
      if (historicalData.length > 0) {
        historicalData[historicalData.length - 1].predicted = lastPrice.close;
      }

      // Sort predictions by target date and add them
      const sortedPredictions = [...predictions].sort(
        (a, b) => new Date(a.target_date).getTime() - new Date(b.target_date).getTime()
      );

      sortedPredictions.forEach((p) => {
        historicalData.push({
          date: p.target_date,
          close: undefined as unknown as number,
          high: undefined as unknown as number,
          low: undefined as unknown as number,
          sma_20: undefined,
          sma_50: undefined,
          ema_20: undefined,
          bb_upper: undefined,
          bb_lower: undefined,
          predicted: p.predicted_close,
          isPrediction: true,
        });
      });
    }

    return historicalData;
  }, [prices, features, predictions]);

  const formatXAxis = (date: string) => {
    try {
      return format(parseISO(date), 'MMM d');
    } catch {
      return date;
    }
  };

  const formatTooltipDate = (date: string) => {
    try {
      return format(parseISO(date), 'MMM d, yyyy');
    } catch {
      return date;
    }
  };

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
        <XAxis
          dataKey="date"
          tickFormatter={formatXAxis}
          tick={{ fontSize: 12 }}
          stroke="#9ca3af"
        />
        <YAxis
          domain={['auto', 'auto']}
          tick={{ fontSize: 12 }}
          stroke="#9ca3af"
          tickFormatter={(value) => `$${value.toFixed(0)}`}
        />
        <Tooltip
          labelFormatter={formatTooltipDate}
          formatter={(value: number, name: string) => [
            `$${value.toFixed(2)}`,
            name.replace('_', ' ').toUpperCase(),
          ]}
          contentStyle={{
            backgroundColor: '#1f2937',
            border: 'none',
            borderRadius: '8px',
            color: '#fff',
          }}
        />
        <Legend />

        {/* Close price */}
        <Line
          type="monotone"
          dataKey="close"
          stroke="#3b82f6"
          strokeWidth={2}
          dot={false}
          name="Close"
        />

        {/* Moving Averages */}
        {showMA && (
          <>
            <Line
              type="monotone"
              dataKey="sma_20"
              stroke="#f59e0b"
              strokeWidth={1}
              dot={false}
              name="SMA 20"
            />
            <Line
              type="monotone"
              dataKey="sma_50"
              stroke="#ef4444"
              strokeWidth={1}
              dot={false}
              name="SMA 50"
            />
          </>
        )}

        {/* Bollinger Bands */}
        {showBB && (
          <>
            <Line
              type="monotone"
              dataKey="bb_upper"
              stroke="#8b5cf6"
              strokeWidth={1}
              strokeDasharray="5 5"
              dot={false}
              name="BB Upper"
            />
            <Line
              type="monotone"
              dataKey="bb_lower"
              stroke="#8b5cf6"
              strokeWidth={1}
              strokeDasharray="5 5"
              dot={false}
              name="BB Lower"
            />
          </>
        )}

        {/* Predictions line */}
        {predictions && predictions.length > 0 && (
          <Line
            type="monotone"
            dataKey="predicted"
            stroke="#22c55e"
            strokeWidth={2}
            strokeDasharray="5 5"
            dot={{ fill: '#22c55e', strokeWidth: 2, r: 4 }}
            name="Predicted"
            connectNulls
          />
        )}
      </LineChart>
    </ResponsiveContainer>
  );
}
