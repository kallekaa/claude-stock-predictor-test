import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  LineChart,
  TrendingUp,
  Settings,
  Moon,
  Sun,
  RefreshCw,
} from 'lucide-react';

import Dashboard from './pages/Dashboard';
import History from './pages/History';
import Predictions from './pages/Predictions';
import Models from './pages/Models';
import { stocksApi } from './services/api';

function App() {
  const [darkMode, setDarkMode] = useState(false);
  const [symbol, setSymbol] = useState('AAPL');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Load config on startup
    stocksApi.getConfig().then((config) => {
      setSymbol(config.symbol);
    }).catch(console.error);
  }, []);

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  const handleSymbolChange = async (newSymbol: string) => {
    setLoading(true);
    try {
      const validation = await stocksApi.validateSymbol(newSymbol);
      if (validation.valid) {
        await stocksApi.updateConfig(newSymbol);
        setSymbol(newSymbol.toUpperCase());
      } else {
        alert(`Invalid symbol: ${newSymbol}`);
      }
    } catch (error) {
      console.error('Error changing symbol:', error);
    } finally {
      setLoading(false);
    }
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${
      isActive
        ? 'bg-primary-500 text-white'
        : 'text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800'
    }`;

  return (
    <BrowserRouter>
      <div className={`min-h-screen bg-gray-50 dark:bg-gray-900`}>
        {/* Header */}
        <header className="bg-white dark:bg-gray-800 shadow-sm border-b border-gray-200 dark:border-gray-700">
          <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
            <div className="flex items-center gap-4">
              <h1 className="text-xl font-bold text-gray-900 dark:text-white">
                Stock Predictor
              </h1>
              <div className="flex items-center gap-2">
                <input
                  type="text"
                  value={symbol}
                  onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                  onKeyDown={(e) => e.key === 'Enter' && handleSymbolChange(symbol)}
                  className="w-24 px-3 py-1.5 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white text-sm font-medium"
                  placeholder="Symbol"
                />
                <button
                  onClick={() => handleSymbolChange(symbol)}
                  disabled={loading}
                  className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                >
                  <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                </button>
              </div>
            </div>
            <button
              onClick={() => setDarkMode(!darkMode)}
              className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
            >
              {darkMode ? (
                <Sun className="w-5 h-5 text-yellow-500" />
              ) : (
                <Moon className="w-5 h-5 text-gray-600" />
              )}
            </button>
          </div>
        </header>

        <div className="flex">
          {/* Sidebar */}
          <nav className="w-64 min-h-[calc(100vh-73px)] bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700 p-4">
            <ul className="space-y-2">
              <li>
                <NavLink to="/" className={navLinkClass}>
                  <LayoutDashboard className="w-5 h-5" />
                  Dashboard
                </NavLink>
              </li>
              <li>
                <NavLink to="/history" className={navLinkClass}>
                  <LineChart className="w-5 h-5" />
                  Historical Data
                </NavLink>
              </li>
              <li>
                <NavLink to="/predictions" className={navLinkClass}>
                  <TrendingUp className="w-5 h-5" />
                  Predictions
                </NavLink>
              </li>
              <li>
                <NavLink to="/models" className={navLinkClass}>
                  <Settings className="w-5 h-5" />
                  Model Performance
                </NavLink>
              </li>
            </ul>
          </nav>

          {/* Main Content */}
          <main className="flex-1 p-6">
            <Routes>
              <Route path="/" element={<Dashboard symbol={symbol} />} />
              <Route path="/history" element={<History symbol={symbol} />} />
              <Route path="/predictions" element={<Predictions symbol={symbol} />} />
              <Route path="/models" element={<Models symbol={symbol} />} />
            </Routes>
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
}

export default App;
