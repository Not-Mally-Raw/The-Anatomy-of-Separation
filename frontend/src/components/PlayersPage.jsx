import React, { useState, useEffect } from 'react';
import { Users, TrendingUp, Zap, Target, Award, Activity } from 'lucide-react';
import axios from 'axios';

const PlayersPage = () => {
  const [keyPlayers, setKeyPlayers] = useState(null);
  const [selectedPlayer, setSelectedPlayer] = useState(null);
  const [formation, setFormation] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPlayerData();
    fetchFormation();
  }, []);

  const fetchPlayerData = async () => {
    try {
      // Get demo tracking data
      const trackingResponse = await axios.get('http://localhost:8000/api/demo/tracking');
      const frames = trackingResponse.data.frames;
      
      // Analyze key players
      const analysisResponse = await axios.post('http://localhost:8000/api/analytics/key-players', frames);
      setKeyPlayers(analysisResponse.data);
      if (analysisResponse.data.key_players.length > 0) {
        setSelectedPlayer(analysisResponse.data.key_players[0]);
      }
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch player data:', error);
      setLoading(false);
    }
  };

  const fetchFormation = async () => {
    try {
      const response = await axios.get('http://localhost:8000/api/analytics/formation');
      setFormation(response.data);
    } catch (error) {
      console.error('Failed to fetch formation:', error);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-white text-xl">Analyzing players...</div>
      </div>
    );
  }

  const getImpactColor = (score) => {
    if (score >= 80) return 'text-green-400';
    if (score >= 60) return 'text-yellow-400';
    return 'text-orange-400';
  };

  const getRoleColor = (role) => {
    if (role === 'Primary') return 'bg-green-500/20 text-green-400 border-green-500';
    if (role === 'Secondary') return 'bg-blue-500/20 text-blue-400 border-blue-500';
    return 'bg-gray-500/20 text-gray-400 border-gray-500';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Player Analytics</h1>
          <p className="text-gray-400">Impact analysis and key player identification (7v7 Formation)</p>
        </div>
        
        {keyPlayers && (
          <div className="glass-morphism px-6 py-3 rounded-xl border border-gray-800">
            <div className="text-sm text-gray-400">Total Players</div>
            <div className="text-3xl font-bold text-blue-400">{keyPlayers.total_analyzed}</div>
          </div>
        )}
      </div>

      {/* Formation Analysis */}
      {formation && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Offense Formation */}
          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <h3 className="text-xl font-bold text-white mb-4 flex items-center space-x-2">
              <Target className="w-5 h-5 text-blue-400" />
              <span>Offensive Formation</span>
            </h3>
            
            <div className="space-y-4">
              <div>
                <div className="text-gray-400 text-sm">Personnel</div>
                <div className="text-white font-medium text-lg">{formation.offense.formation}</div>
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <div className="text-gray-400 text-sm">Alignment</div>
                  <div className="text-white font-medium">{formation.offense.alignment}</div>
                </div>
                <div>
                  <div className="text-gray-400 text-sm">Avg Depth</div>
                  <div className="text-white font-medium">{formation.offense.avg_depth} yds</div>
                </div>
              </div>

              <div>
                <div className="text-gray-400 text-sm mb-2">Strengths</div>
                <div className="flex flex-wrap gap-2">
                  {formation.offense.strengths.map((strength, idx) => (
                    <span key={idx} className="px-3 py-1 bg-green-500/20 text-green-400 rounded-lg text-xs">
                      {strength}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <div className="text-gray-400 text-sm mb-2">Weaknesses</div>
                <div className="flex flex-wrap gap-2">
                  {formation.offense.weaknesses.map((weakness, idx) => (
                    <span key={idx} className="px-3 py-1 bg-red-500/20 text-red-400 rounded-lg text-xs">
                      {weakness}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Defense Formation */}
          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
            <h3 className="text-xl font-bold text-white mb-4 flex items-center space-x-2">
              <Activity className="w-5 h-5 text-red-400" />
              <span>Defensive Coverage</span>
            </h3>
            
            <div className="space-y-4">
              <div>
                <div className="text-gray-400 text-sm">Coverage</div>
                <div className="text-white font-medium text-lg">{formation.defense.coverage}</div>
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <div className="text-gray-400 text-sm">Front</div>
                  <div className="text-white font-medium">{formation.defense.front}</div>
                </div>
                <div>
                  <div className="text-gray-400 text-sm">Pressure Rate</div>
                  <div className="text-white font-medium">{(formation.defense.pressure_rate * 100).toFixed(0)}%</div>
                </div>
              </div>

              <div>
                <div className="text-gray-400 text-sm mb-2">Strengths</div>
                <div className="flex flex-wrap gap-2">
                  {formation.defense.strengths.map((strength, idx) => (
                    <span key={idx} className="px-3 py-1 bg-green-500/20 text-green-400 rounded-lg text-xs">
                      {strength}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <div className="text-gray-400 text-sm mb-2">Weaknesses</div>
                <div className="flex flex-wrap gap-2">
                  {formation.defense.weaknesses.map((weakness, idx) => (
                    <span key={idx} className="px-3 py-1 bg-red-500/20 text-red-400 rounded-lg text-xs">
                      {weakness}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Key Players Section */}
      {keyPlayers && (
        <div>
          <h2 className="text-2xl font-bold text-white mb-4 flex items-center space-x-2">
            <Award className="w-6 h-6 text-yellow-400" />
            <span>Key Players (Top 5 by Impact)</span>
          </h2>
          
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4 mb-6">
            {keyPlayers.key_players.map((player, idx) => (
              <div
                key={idx}
                onClick={() => setSelectedPlayer(player)}
                className={`bg-gray-900 rounded-xl p-4 border-2 cursor-pointer transition hover:scale-105 ${
                  selectedPlayer?.player_id === player.player_id ? 'border-blue-500' : 'border-gray-800'
                }`}
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="text-lg font-bold text-white">{player.player_id}</div>
                  <div className={`px-2 py-1 rounded-full text-xs font-medium border ${getRoleColor(player.role)}`}>
                    {player.role}
                  </div>
                </div>

                <div className="mb-3">
                  <div className="text-gray-400 text-xs mb-1">Impact Score</div>
                  <div className={`text-3xl font-bold ${getImpactColor(player.impact_score)}`}>
                    {player.impact_score.toFixed(1)}
                  </div>
                </div>

                {/* Impact Bar */}
                <div className="w-full bg-gray-800 rounded-full h-2 overflow-hidden">
                  <div
                    className={`h-full transition-all ${
                      player.impact_score >= 80 ? 'bg-green-500' :
                      player.impact_score >= 60 ? 'bg-yellow-500' : 'bg-orange-500'
                    }`}
                    style={{ width: `${player.impact_score}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          {/* Selected Player Details */}
          {selectedPlayer && (
            <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
              <div className="flex items-center justify-between mb-6">
                <h3 className="text-2xl font-bold text-white">{selectedPlayer.player_id} - Detailed Analytics</h3>
                <div className={`px-4 py-2 rounded-lg text-sm font-medium border-2 ${getRoleColor(selectedPlayer.role)}`}>
                  {selectedPlayer.role} Player
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-5 gap-6">
                <div className="bg-black/30 rounded-lg p-4">
                  <div className="flex items-center space-x-2 mb-2">
                    <Zap className="w-4 h-4 text-yellow-400" />
                    <div className="text-gray-400 text-sm">Impact</div>
                  </div>
                  <div className={`text-3xl font-bold ${getImpactColor(selectedPlayer.impact_score)}`}>
                    {selectedPlayer.impact_score.toFixed(1)}
                  </div>
                </div>

                <div className="bg-black/30 rounded-lg p-4">
                  <div className="flex items-center space-x-2 mb-2">
                    <Activity className="w-4 h-4 text-blue-400" />
                    <div className="text-gray-400 text-sm">Avg Speed</div>
                  </div>
                  <div className="text-3xl font-bold text-blue-400">
                    {selectedPlayer.avg_speed.toFixed(1)}
                  </div>
                  <div className="text-gray-500 text-xs">mph</div>
                </div>

                <div className="bg-black/30 rounded-lg p-4">
                  <div className="flex items-center space-x-2 mb-2">
                    <TrendingUp className="w-4 h-4 text-green-400" />
                    <div className="text-gray-400 text-sm">Max Speed</div>
                  </div>
                  <div className="text-3xl font-bold text-green-400">
                    {selectedPlayer.max_speed.toFixed(1)}
                  </div>
                  <div className="text-gray-500 text-xs">mph</div>
                </div>

                <div className="bg-black/30 rounded-lg p-4">
                  <div className="flex items-center space-x-2 mb-2">
                    <Target className="w-4 h-4 text-purple-400" />
                    <div className="text-gray-400 text-sm">Distance</div>
                  </div>
                  <div className="text-3xl font-bold text-purple-400">
                    {selectedPlayer.total_distance.toFixed(1)}
                  </div>
                  <div className="text-gray-500 text-xs">yards</div>
                </div>

                <div className="bg-black/30 rounded-lg p-4">
                  <div className="flex items-center space-x-2 mb-2">
                    <Zap className="w-4 h-4 text-orange-400" />
                    <div className="text-gray-400 text-sm">Explosiveness</div>
                  </div>
                  <div className="text-3xl font-bold text-orange-400">
                    {selectedPlayer.explosiveness.toFixed(2)}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* All Players Table */}
          <div className="bg-gray-900 rounded-xl p-6 border border-gray-800 mt-6">
            <h3 className="text-xl font-bold text-white mb-4">Complete Roster Analysis</h3>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-gray-800">
                    <th className="text-left py-3 px-4 text-gray-400 font-medium">Rank</th>
                    <th className="text-left py-3 px-4 text-gray-400 font-medium">Player ID</th>
                    <th className="text-left py-3 px-4 text-gray-400 font-medium">Role</th>
                    <th className="text-right py-3 px-4 text-gray-400 font-medium">Impact</th>
                    <th className="text-right py-3 px-4 text-gray-400 font-medium">Avg Speed</th>
                    <th className="text-right py-3 px-4 text-gray-400 font-medium">Max Speed</th>
                    <th className="text-right py-3 px-4 text-gray-400 font-medium">Distance</th>
                  </tr>
                </thead>
                <tbody>
                  {keyPlayers.all_players.map((player, idx) => (
                    <tr 
                      key={idx} 
                      className="border-b border-gray-800 hover:bg-gray-800/50 cursor-pointer transition"
                      onClick={() => setSelectedPlayer(player)}
                    >
                      <td className="py-3 px-4 text-white">#{idx + 1}</td>
                      <td className="py-3 px-4 text-white font-medium">{player.player_id}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-1 rounded text-xs ${getRoleColor(player.role)}`}>
                          {player.role}
                        </span>
                      </td>
                      <td className={`py-3 px-4 text-right font-bold ${getImpactColor(player.impact_score)}`}>
                        {player.impact_score.toFixed(1)}
                      </td>
                      <td className="py-3 px-4 text-right text-gray-300">{player.avg_speed.toFixed(1)}</td>
                      <td className="py-3 px-4 text-right text-gray-300">{player.max_speed.toFixed(1)}</td>
                      <td className="py-3 px-4 text-right text-gray-300">{player.total_distance.toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default PlayersPage;
