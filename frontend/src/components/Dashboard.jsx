import React, { useState, useEffect } from 'react';
import { Users, TrendingUp, Activity, Zap, Target, Shield, Cpu, AlertCircle } from 'lucide-react';
import axios from 'axios';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [modelAnalytics, setModelAnalytics] = useState(null);
  const [keyPlayers, setKeyPlayers] = useState([]);
  const [formation, setFormation] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAllData();
    const interval = setInterval(fetchAllData, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const fetchAllData = async () => {
    try {
      const [healthRes, modelsRes, formationRes] = await Promise.all([
        axios.get('http://localhost:8000/api/health'),
        axios.get('http://localhost:8000/api/analytics/models'),
        axios.get('http://localhost:8000/api/analytics/formation')
      ]);
      
      setStats(healthRes.data);
      setModelAnalytics(modelsRes.data);
      setFormation(formationRes.data);
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
      setLoading(false);
    }
  };

  const dashboardStats = modelAnalytics ? [
    { 
      label: 'Active Models', 
      value: modelAnalytics.models.length, 
      icon: Cpu, 
      color: 'blue',
      trend: '+2 this week'
    },
    { 
      label: 'Total Predictions', 
      value: modelAnalytics.total_predictions.toLocaleString(), 
      icon: TrendingUp, 
      color: 'green',
      trend: '+12.5% today'
    },
    { 
      label: 'Avg Accuracy', 
      value: `${(modelAnalytics.overall_accuracy * 100).toFixed(1)}%`, 
      icon: Target, 
      color: 'purple',
      trend: '+3.2% this month'
    },
    { 
      label: 'Avg Latency', 
      value: `${modelAnalytics.avg_latency}ms`, 
      icon: Zap, 
      color: 'yellow',
      trend: '-8ms improved'
    },
  ] : [];

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-white mb-2">System Dashboard</h1>
        <p className="text-gray-400">Real-time overview of NFL route prediction system</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {dashboardStats.map((stat, idx) => {
          const Icon = stat.icon;
          const colorMap = {
            blue: 'from-blue-500 to-blue-600',
            green: 'from-green-500 to-green-600',
            purple: 'from-purple-500 to-purple-600',
            yellow: 'from-yellow-500 to-yellow-600',
          };

          return (
            <div key={idx} className="bg-gray-900 rounded-xl p-6 border border-gray-800 hover:border-gray-700 transition">
              <div className="flex items-center justify-between mb-4">
                <div className={`p-3 rounded-lg bg-gradient-to-br ${colorMap[stat.color]}`}>
                  <Icon className="w-6 h-6 text-white" />
                </div>
                <span className="text-xs text-green-400">{stat.trend}</span>
              </div>
              <h3 className="text-3xl font-bold text-white mb-1">{stat.value}</h3>
              <p className="text-gray-400 text-sm">{stat.label}</p>
            </div>
          );
        })}
      </div>

      {/* Formation Analysis */}
      {formation && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center mb-4">
              <Shield className="w-6 h-6 text-blue-400 mr-2" />
              <h2 className="text-xl font-bold text-white">Offensive Formation</h2>
            </div>
            <div className="space-y-3">
              <div>
                <p className="text-gray-400 text-sm">Formation</p>
                <p className="text-white font-semibold">{formation.offense.formation}</p>
              </div>
              <div>
                <p className="text-gray-400 text-sm">Alignment</p>
                <p className="text-white font-semibold">{formation.offense.alignment}</p>
              </div>
              <div>
                <p className="text-gray-400 text-sm mb-2">Key Strengths</p>
                <div className="flex flex-wrap gap-2">
                  {formation.offense.strengths.map((strength, idx) => (
                    <span key={idx} className="px-2 py-1 bg-blue-500/20 text-blue-400 rounded text-xs">
                      {strength}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center mb-4">
              <AlertCircle className="w-6 h-6 text-red-400 mr-2" />
              <h2 className="text-xl font-bold text-white">Defensive Formation</h2>
            </div>
            <div className="space-y-3">
              <div>
                <p className="text-gray-400 text-sm">Coverage</p>
                <p className="text-white font-semibold">{formation.defense.coverage}</p>
              </div>
              <div>
                <p className="text-gray-400 text-sm">Front</p>
                <p className="text-white font-semibold">{formation.defense.front}</p>
              </div>
              <div>
                <p className="text-gray-400 text-sm mb-2">Vulnerabilities</p>
                <div className="flex flex-wrap gap-2">
                  {formation.defense.weaknesses.map((weakness, idx) => (
                    <span key={idx} className="px-2 py-1 bg-red-500/20 text-red-400 rounded text-xs">
                      {weakness}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Model Performance Grid */}
      {modelAnalytics && (
        <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
          <h2 className="text-2xl font-bold text-white mb-4">Model Performance</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {modelAnalytics.models.slice(0, 6).map((model) => (
              <div key={model.name} className="bg-gray-800/50 rounded-lg p-4 border border-gray-700">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-white font-semibold text-sm">{model.name}</h3>
                  <span className={`px-2 py-1 rounded text-xs ${
                    model.accuracy >= 0.85 ? 'bg-green-500/20 text-green-400' :
                    model.accuracy >= 0.80 ? 'bg-yellow-500/20 text-yellow-400' :
                    'bg-red-500/20 text-red-400'
                  }`}>
                    {(model.accuracy * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between text-gray-400">
                    <span>Latency:</span>
                    <span className="text-white">{model.avg_latency_ms}ms</span>
                  </div>
                  <div className="flex justify-between text-gray-400">
                    <span>Predictions:</span>
                    <span className="text-white">{model.usage_count.toLocaleString()}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* System Health */}
      <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
        <h2 className="text-2xl font-bold text-white mb-4">System Status</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {stats?.modules && Object.entries(stats.modules).map(([module, status]) => (
            <div key={module} className="bg-gray-800/50 rounded-lg p-4 border border-gray-700">
              <div className="flex items-center justify-between mb-2">
                <Activity className="w-4 h-4 text-green-400" />
                <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
              </div>
              <p className="text-white font-medium text-sm">{module.replace('_', ' ')}</p>
              <p className="text-green-400 text-xs mt-1">{status}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Recent Activity Log */}
      <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
        <h2 className="text-2xl font-bold text-white mb-4">Recent Predictions</h2>
        <div className="space-y-2">
          {[
            { player: 'WR_01', defender: 'CB_01', route: 'Go Route', prob: 89.5, time: '12s ago', result: 'success' },
            { player: 'WR_02', defender: 'CB_02', route: 'Slant', prob: 92.3, time: '28s ago', result: 'success' },
            { player: 'TE_01', defender: 'S_01', route: 'Seam', prob: 81.7, time: '45s ago', result: 'success' },
            { player: 'WR_03', defender: 'CB_03', route: 'Out Route', prob: 76.2, time: '1m ago', result: 'partial' },
            { player: 'RB_01', defender: 'LB_02', route: 'Flat', prob: 88.9, time: '1m ago', result: 'success' },
          ].map((pred, idx) => (
            <div key={idx} className="flex items-center justify-between py-3 border-b border-gray-800 last:border-0">
              <div className="flex items-center space-x-4">
                <div className={`w-2 h-2 rounded-full ${
                  pred.result === 'success' ? 'bg-green-500' : 'bg-yellow-500'
                }`}></div>
                <div>
                  <p className="text-white font-medium text-sm">
                    {pred.player} vs {pred.defender}
                  </p>
                  <p className="text-gray-400 text-xs">{pred.route}</p>
                </div>
              </div>
              <div className="text-right">
                <p className="text-green-400 font-bold text-sm">{pred.prob}%</p>
                <p className="text-gray-400 text-xs">{pred.time}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;

export default Dashboard;