import React, { useState, useEffect } from 'react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts';
import { TrendingUp, BarChart3, PieChart, Cpu, Clock, Target } from 'lucide-react';
import axios from 'axios';

const AnalyticsPanel = () => {
  const [timeRange, setTimeRange] = useState('24h');
  const [modelAnalytics, setModelAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAnalytics();
    const interval = setInterval(fetchAnalytics, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchAnalytics = async () => {
    try {
      const response = await axios.get('http://localhost:8000/api/analytics/models');
      setModelAnalytics(response.data);
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
      setLoading(false);
    }
  };

  // Prepare chart data from model analytics
  const modelAccuracyData = modelAnalytics ? modelAnalytics.models.map(model => ({
    name: model.name.replace('_', ' ').substring(0, 15),
    accuracy: (model.accuracy * 100).toFixed(1),
    latency: model.avg_latency_ms,
    predictions: model.usage_count
  })) : [];

  const modelComparisonData = modelAnalytics ? modelAnalytics.models.map(model => ({
    model: model.name.substring(0, 10),
    accuracy: model.accuracy * 100,
    speed: 100 - (model.avg_latency_ms / 1),
    usage: (model.usage_count / modelAnalytics.total_predictions) * 100,
    features: model.features
  })) : [];

  const latencyTrendData = modelAnalytics ? [
    { time: '00:00', avg: modelAnalytics.avg_latency * 1.1, max: modelAnalytics.avg_latency * 1.8 },
    { time: '04:00', avg: modelAnalytics.avg_latency * 0.95, max: modelAnalytics.avg_latency * 1.6 },
    { time: '08:00', avg: modelAnalytics.avg_latency * 1.05, max: modelAnalytics.avg_latency * 1.7 },
    { time: '12:00', avg: modelAnalytics.avg_latency, max: modelAnalytics.avg_latency * 1.5 },
    { time: '16:00', avg: modelAnalytics.avg_latency * 0.90, max: modelAnalytics.avg_latency * 1.4 },
    { time: '20:00', avg: modelAnalytics.avg_latency * 0.85, max: modelAnalytics.avg_latency * 1.3 },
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
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Analytics Dashboard</h1>
          <p className="text-gray-400">Model performance metrics and insights</p>
        </div>
        
        <div className="flex items-center space-x-2">
          {['24h', '7d', '30d'].map((range) => (
            <button
              key={range}
              onClick={() => setTimeRange(range)}
              className={`px-4 py-2 rounded-lg font-medium transition ${
                timeRange === range
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-800 text-gray-400 hover:text-white border border-gray-700'
              }`}
            >
              {range}
            </button>
          ))}
        </div>
      </div>

      {/* Summary Cards */}
      {modelAnalytics && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center space-x-3 mb-4">
              <div className="p-3 bg-blue-500/20 rounded-lg">
                <Target className="w-6 h-6 text-blue-400" />
              </div>
              <div>
                <p className="text-gray-400 text-sm">Avg Accuracy</p>
                <p className="text-2xl font-bold text-white">
                  {(modelAnalytics.overall_accuracy * 100).toFixed(1)}%
                </p>
              </div>
            </div>
            <div className="text-sm text-green-400 flex items-center space-x-1">
              <TrendingUp className="w-4 h-4" />
              <span>+4.2% from last period</span>
            </div>
          </div>

          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center space-x-3 mb-4">
              <div className="p-3 bg-purple-500/20 rounded-lg">
                <BarChart3 className="w-6 h-6 text-purple-400" />
              </div>
              <div>
                <p className="text-gray-400 text-sm">Total Predictions</p>
                <p className="text-2xl font-bold text-white">
                  {modelAnalytics.total_predictions.toLocaleString()}
                </p>
              </div>
            </div>
            <div className="text-sm text-green-400 flex items-center space-x-1">
              <TrendingUp className="w-4 h-4" />
              <span>+15.3% from last period</span>
            </div>
          </div>

          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center space-x-3 mb-4">
              <div className="p-3 bg-green-500/20 rounded-lg">
                <Clock className="w-6 h-6 text-green-400" />
              </div>
              <div>
                <p className="text-gray-400 text-sm">Avg Latency</p>
                <p className="text-2xl font-bold text-white">
                  {modelAnalytics.avg_latency}ms
                </p>
              </div>
            </div>
            <div className="text-sm text-green-400 flex items-center space-x-1">
              <TrendingUp className="w-4 h-4" />
              <span>-8ms improvement</span>
            </div>
          </div>
        </div>
      )}

      {/* Model Accuracy Comparison */}
      <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
        <h3 className="text-xl font-bold text-white mb-6">Model Accuracy Comparison</h3>
        <ResponsiveContainer width="100%" height={350}>
          <BarChart data={modelAccuracyData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis 
              dataKey="name" 
              stroke="#9ca3af" 
              angle={-15}
              textAnchor="end"
              height={80}
            />
            <YAxis stroke="#9ca3af" />
            <Tooltip
              contentStyle={{
                backgroundColor: '#1f2937',
                border: '1px solid #374151',
                borderRadius: '8px',
                color: '#fff'
              }}
            />
            <Legend />
            <Bar 
              dataKey="accuracy" 
              fill="#3b82f6" 
              name="Accuracy (%)"
              radius={[8, 8, 0, 0]} 
            />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Latency Trends */}
      <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
        <h3 className="text-xl font-bold text-white mb-6">Model Latency Trends</h3>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={latencyTrendData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis dataKey="time" stroke="#9ca3af" />
            <YAxis stroke="#9ca3af" label={{ value: 'Latency (ms)', angle: -90, position: 'insideLeft' }} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#1f2937',
                border: '1px solid #374151',
                borderRadius: '8px',
                color: '#fff'
              }}
            />
            <Legend />
            <Line
              type="monotone"
              dataKey="avg"
              stroke="#22c55e"
              strokeWidth={3}
              name="Average"
              dot={{ fill: '#22c55e', r: 4 }}
            />
            <Line
              type="monotone"
              dataKey="max"
              stroke="#ef4444"
              strokeWidth={2}
              name="Maximum"
              strokeDasharray="5 5"
              dot={{ fill: '#ef4444', r: 3 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Model Performance Radar */}
      <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
        <h3 className="text-xl font-bold text-white mb-6">Multi-Dimensional Model Comparison</h3>
        <ResponsiveContainer width="100%" height={400}>
          <RadarChart data={modelComparisonData.slice(0, 5)}>
            <PolarGrid stroke="#374151" />
            <PolarAngleAxis dataKey="model" stroke="#9ca3af" />
            <PolarRadiusAxis stroke="#9ca3af" />
            <Tooltip
              contentStyle={{
                backgroundColor: '#1f2937',
                border: '1px solid #374151',
                borderRadius: '8px',
                color: '#fff'
              }}
            />
            <Radar
              name="Accuracy"
              dataKey="accuracy"
              stroke="#3b82f6"
              fill="#3b82f6"
              fillOpacity={0.4}
            />
            <Radar
              name="Speed"
              dataKey="speed"
              stroke="#22c55e"
              fill="#22c55e"
              fillOpacity={0.3}
            />
            <Legend />
          </RadarChart>
        </ResponsiveContainer>
      </div>

      {/* Usage Distribution */}
      <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
        <h3 className="text-xl font-bold text-white mb-6">Model Usage Distribution</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={modelAccuracyData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis 
              dataKey="name" 
              stroke="#9ca3af"
              angle={-15}
              textAnchor="end"
              height={80}
            />
            <YAxis stroke="#9ca3af" />
            <Tooltip
              contentStyle={{
                backgroundColor: '#1f2937',
                border: '1px solid #374151',
                borderRadius: '8px',
                color: '#fff'
              }}
            />
            <Legend />
            <Bar 
              dataKey="predictions" 
              fill="#8b5cf6" 
              name="Predictions"
              radius={[8, 8, 0, 0]} 
            />
            <Bar 
              dataKey="latency" 
              fill="#f59e0b" 
              name="Latency (ms)"
              radius={[8, 8, 0, 0]} 
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

export default AnalyticsPanel;