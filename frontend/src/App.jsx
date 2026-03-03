import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import NFLFieldVisualizer from './components/NFLFieldVisualizer';
import Dashboard from './components/Dashboard';
import AnalyticsPanel from './components/AnalyticsPanel';
import ModelsPage from './components/ModelsPage';
import PlayersPage from './components/PlayersPage';
import { Activity, BarChart3, Play, Settings } from 'lucide-react';

function App() {
  const [isConnected, setIsConnected] = useState(false);
  const [apiStatus, setApiStatus] = useState('checking');

  useEffect(() => {
    // Check API health
    fetch('http://localhost:8000/api/health')
      .then(res => res.json())
      .then(data => {
        setApiStatus('connected');
        setIsConnected(true);
      })
      .catch(() => setApiStatus('disconnected'));
  }, []);

  return (
    <Router>
      <div className="min-h-screen bg-black">
        {/* Top Navigation */}
        <nav className="glass-morphism border-b border-gray-800 bg-black/50">
          <div className="max-w-full mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-16">
              {/* Logo */}
              <div className="flex items-center space-x-4">
                <div className="flex items-center space-x-2">
                  <Activity className="w-8 h-8 text-blue-500" />
                  <span className="text-xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
                    NFL Route AI Pro
                  </span>
                </div>
              </div>

              {/* Navigation Links */}
              <div className="flex items-center space-x-4">
                <Link 
                  to="/" 
                  className="flex items-center space-x-2 px-4 py-2 rounded-lg hover:bg-white/10 transition text-sm"
                >
                  <Play className="w-4 h-4" />
                  <span>Live Field</span>
                </Link>
                <Link 
                  to="/models" 
                  className="flex items-center space-x-2 px-4 py-2 rounded-lg hover:bg-white/10 transition text-sm"
                >
                  <BarChart3 className="w-4 h-4" />
                  <span>Models</span>
                </Link>
                <Link 
                  to="/players" 
                  className="flex items-center space-x-2 px-4 py-2 rounded-lg hover:bg-white/10 transition text-sm"
                >
                  <Activity className="w-4 h-4" />
                  <span>Players</span>
                </Link>
                <Link 
                  to="/analytics" 
                  className="flex items-center space-x-2 px-4 py-2 rounded-lg hover:bg-white/10 transition text-sm"
                >
                  <BarChart3 className="w-4 h-4" />
                  <span>Analytics</span>
                </Link>
                <Link 
                  to="/dashboard" 
                  className="flex items-center space-x-2 px-4 py-2 rounded-lg hover:bg-white/10 transition text-sm"
                >
                  <Settings className="w-4 h-4" />
                  <span>Dashboard</span>
                </Link>

                {/* API Status Indicator */}
                <div className="flex items-center space-x-2 ml-4 px-3 py-1 rounded-full bg-gray-900">
                  <div className={`w-2 h-2 rounded-full ${
                    apiStatus === 'connected' ? 'bg-green-500 animate-pulse' : 
                    apiStatus === 'disconnected' ? 'bg-red-500' : 'bg-yellow-500'
                  }`} />
                  <span className="text-xs text-slate-400">
                    {apiStatus === 'connected' ? 'Online' : 
                     apiStatus === 'disconnected' ? 'Offline' : 'Checking...'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </nav>

        {/* Main Content */}
        <main className="mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <Routes>
            <Route path="/" element={<NFLFieldVisualizer />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/analytics" element={<AnalyticsPanel />} />
            <Route path="/models" element={<ModelsPage />} />
            <Route path="/players" element={<PlayersPage />} />
          </Routes>
        </main>

        {/* Footer */}
        <footer className="mt-8 py-6 border-t border-gray-900">
          <div className="max-w-full mx-auto px-4 sm:px-6 lg:px-8 text-center text-slate-500 text-xs">
            <p>NFL Route Prediction System v2.0 | 7v7 Formation Analysis | Powered by Deep Learning</p>
          </div>
        </footer>
      </div>
    </Router>
  );
}

export default App;
