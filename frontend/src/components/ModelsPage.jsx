import React, { useState, useEffect } from 'react';
import { Brain, Zap, Clock, TrendingUp, CheckCircle, AlertCircle } from 'lucide-react';
import axios from 'axios';

const ModelsPage = () => {
  const [modelData, setModelData] = useState(null);
  const [selectedModel, setSelectedModel] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchModelAnalytics();
  }, []);

  const fetchModelAnalytics = async () => {
    try {
      setLoading(true);
      const response = await axios.get('http://localhost:8000/api/analytics/models');
      setModelData(response.data);
      if (response.data.models.length > 0) {
        setSelectedModel(response.data.models[0]);
      }
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch model analytics:', error);
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-white text-xl">Loading model analytics...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Model Analytics</h1>
          <p className="text-gray-400">Performance metrics and insights for all 7 production models</p>
        </div>
        
        {modelData && (
          <div className="glass-morphism px-6 py-3 rounded-xl border border-gray-800">
            <div className="text-sm text-gray-400">Overall Accuracy</div>
            <div className="text-3xl font-bold text-green-400">{(modelData.overall_accuracy * 100).toFixed(1)}%</div>
          </div>
        )}
      </div>

      {/* Overall Stats */}
      {modelData && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center space-x-3 mb-2">
              <div className="p-2 bg-blue-500/20 rounded-lg">
                <Brain className="w-5 h-5 text-blue-400" />
              </div>
              <div>
                <div className="text-gray-400 text-sm">Active Models</div>
                <div className="text-2xl font-bold text-white">{modelData.models.length}</div>
              </div>
            </div>
          </div>

          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center space-x-3 mb-2">
              <div className="p-2 bg-green-500/20 rounded-lg">
                <CheckCircle className="w-5 h-5 text-green-400" />
              </div>
              <div>
                <div className="text-gray-400 text-sm">Total Predictions</div>
                <div className="text-2xl font-bold text-white">{modelData.total_predictions.toLocaleString()}</div>
              </div>
            </div>
          </div>

          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center space-x-3 mb-2">
              <div className="p-2 bg-purple-500/20 rounded-lg">
                <Clock className="w-5 h-5 text-purple-400" />
              </div>
              <div>
                <div className="text-gray-400 text-sm">Avg Latency</div>
                <div className="text-2xl font-bold text-white">{modelData.avg_latency_ms}ms</div>
              </div>
            </div>
          </div>

          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <div className="flex items-center space-x-3 mb-2">
              <div className="p-2 bg-yellow-500/20 rounded-lg">
                <TrendingUp className="w-5 h-5 text-yellow-400" />
              </div>
              <div>
                <div className="text-gray-400 text-sm">Performance</div>
                <div className="text-2xl font-bold text-white">Excellent</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Model Grid */}
      {modelData && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Model List */}
          <div className="space-y-3">
            <h2 className="text-xl font-bold text-white mb-4">Production Models</h2>
            {modelData.models.map((model, idx) => (
              <div
                key={idx}
                onClick={() => setSelectedModel(model)}
                className={`bg-gray-900 rounded-xl p-6 border-2 cursor-pointer transition hover:scale-[1.02] ${
                  selectedModel?.name === model.name ? 'border-blue-500' : 'border-gray-800'
                }`}
              >
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-lg font-bold text-white">{model.name}</h3>
                  <div className={`px-3 py-1 rounded-full text-xs font-medium ${
                    model.accuracy >= 0.85 ? 'bg-green-500/20 text-green-400' : 
                    model.accuracy >= 0.80 ? 'bg-yellow-500/20 text-yellow-400' : 
                    'bg-red-500/20 text-red-400'
                  }`}>
                    {(model.accuracy * 100).toFixed(1)}% Accuracy
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-4 mb-3">
                  <div>
                    <div className="text-gray-500 text-xs">Latency</div>
                    <div className="text-white font-medium">{model.latency_ms}ms</div>
                  </div>
                  <div>
                    <div className="text-gray-500 text-xs">Features</div>
                    <div className="text-white font-medium">{model.features_extracted}</div>
                  </div>
                  <div>
                    <div className="text-gray-500 text-xs">Usage</div>
                    <div className="text-white font-medium">{model.usage_count}</div>
                  </div>
                </div>

                {/* Performance Bar */}
                <div className="w-full bg-gray-800 rounded-full h-2 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-blue-500 to-purple-500 transition-all"
                    style={{ width: `${model.accuracy * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          {/* Model Details */}
          {selectedModel && (
            <div className="bg-gray-900 rounded-xl p-6 border border-gray-800 h-fit sticky top-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-white">{selectedModel.name}</h2>
                <div className="px-3 py-1 bg-blue-500/20 text-blue-400 rounded-lg text-sm font-medium">
                  {selectedModel.module}
                </div>
              </div>

              {/* Metrics Grid */}
              <div className="grid grid-cols-2 gap-4 mb-6">
                <div className="bg-black/30 rounded-lg p-4">
                  <div className="text-gray-400 text-sm mb-1">Accuracy</div>
                  <div className="text-3xl font-bold text-green-400">
                    {(selectedModel.accuracy * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="bg-black/30 rounded-lg p-4">
                  <div className="text-gray-400 text-sm mb-1">Latency</div>
                  <div className="text-3xl font-bold text-blue-400">
                    {selectedModel.latency_ms}ms
                  </div>
                </div>
                <div className="bg-black/30 rounded-lg p-4">
                  <div className="text-gray-400 text-sm mb-1">Features</div>
                  <div className="text-3xl font-bold text-purple-400">
                    {selectedModel.features_extracted}
                  </div>
                </div>
                <div className="bg-black/30 rounded-lg p-4">
                  <div className="text-gray-400 text-sm mb-1">Usage Count</div>
                  <div className="text-3xl font-bold text-yellow-400">
                    {selectedModel.usage_count}
                  </div>
                </div>
              </div>

              {/* Key Insights */}
              <div className="mb-6">
                <h3 className="text-lg font-bold text-white mb-3">Key Insights</h3>
                <div className="space-y-2">
                  {selectedModel.key_insights.map((insight, idx) => (
                    <div key={idx} className="flex items-center space-x-3 bg-black/30 rounded-lg p-3">
                      <Zap className="w-4 h-4 text-yellow-400 flex-shrink-0" />
                      <span className="text-gray-300 text-sm">{insight}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Performance Indicator */}
              <div>
                <h3 className="text-lg font-bold text-white mb-3">Performance Rating</h3>
                <div className="flex items-center space-x-2">
                  {[...Array(5)].map((_, i) => (
                    <div
                      key={i}
                      className={`h-3 flex-1 rounded-full ${
                        i < Math.floor(selectedModel.accuracy * 5) ? 'bg-green-500' : 'bg-gray-700'
                      }`}
                    />
                  ))}
                </div>
                <div className="text-gray-400 text-sm mt-2">
                  {selectedModel.accuracy >= 0.9 ? 'Excellent' :
                   selectedModel.accuracy >= 0.85 ? 'Very Good' :
                   selectedModel.accuracy >= 0.80 ? 'Good' : 'Fair'}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default ModelsPage;
