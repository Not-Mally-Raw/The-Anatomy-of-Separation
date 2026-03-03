import React, { useEffect, useRef, useState } from 'react';
import { Play, Pause, RotateCcw, Zap } from 'lucide-react';

const NFLFieldVisualizer = () => {
  const canvasRef = useRef(null);
  const wsRef = useRef(null);
  const animationRef = useRef(null);
  
  const [isPlaying, setIsPlaying] = useState(false);
  const [frameData, setFrameData] = useState(null);
  const [ghostTrails, setGhostTrails] = useState({});
  const [suggestions, setSuggestions] = useState([]);
  const [predictions, setPredictions] = useState(null);
  const [currentFrame, setCurrentFrame] = useState(0);

  // Field dimensions (scaled)
  const FIELD_WIDTH = 1200;
  const FIELD_HEIGHT = 533;
  const YARD_SCALE = 120 / FIELD_WIDTH; // 120 yards = 1200px

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    renderField(ctx);

    // Connect to WebSocket
    connectWebSocket();

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, []);

  useEffect(() => {
    if (isPlaying && frameData) {
      animateFrame();
    }
  }, [isPlaying, frameData]);

  const connectWebSocket = () => {
    const ws = new WebSocket('ws://localhost:8000/ws/live');
    
    ws.onopen = () => {
      console.log('WebSocket connected');
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'simulation_frame') {
        setFrameData(data);
        setCurrentFrame(data.frame_id);
        
        // Update ghost trails
        data.players.forEach(player => {
          setGhostTrails(prev => ({
            ...prev,
            [player.id]: [...(prev[player.id] || []).slice(-50), { x: player.x, y: player.y }]
          }));
        });

        // Update predictions
        if (data.prediction) {
          setPredictions(data.prediction);
        }
      } else if (data.type === 'prediction_update') {
        setPredictions(data);
        setSuggestions([data.suggestion]);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    wsRef.current = ws;
  };

  const animateFrame = () => {
    const canvas = canvasRef.current;
    if (!canvas || !frameData) return;

    const ctx = canvas.getContext('2d');
    
    // Clear and redraw
    ctx.clearRect(0, 0, FIELD_WIDTH, FIELD_HEIGHT);
    renderField(ctx);
    renderGhostTrails(ctx);
    renderPlayers(ctx);
    renderSuggestions(ctx);
    renderStats(ctx);

    animationRef.current = requestAnimationFrame(animateFrame);
  };

  const renderField = (ctx) => {
    // Field background (grass texture)
    const gradient = ctx.createLinearGradient(0, 0, 0, FIELD_HEIGHT);
    gradient.addColorStop(0, '#2d5f3e');
    gradient.addColorStop(1, '#1e4329');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, FIELD_WIDTH, FIELD_HEIGHT);

    // Draw yard lines
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.3)';
    ctx.lineWidth = 2;
    
    for (let yard = 0; yard <= 100; yard += 5) {
      const x = (yard / 120) * FIELD_WIDTH;
      
      if (yard % 10 === 0) {
        // Major line
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.5)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, FIELD_HEIGHT);
        ctx.stroke();

        // Yard number
        ctx.fillStyle = 'rgba(255, 255, 255, 0.6)';
        ctx.font = 'bold 24px Inter';
        ctx.textAlign = 'center';
        const yardNum = yard <= 50 ? yard : 100 - yard;
        ctx.fillText(yardNum.toString(), x, FIELD_HEIGHT / 2 - 50);
        ctx.fillText(yardNum.toString(), x, FIELD_HEIGHT / 2 + 70);
      } else {
        // Minor line
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.2)';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, FIELD_HEIGHT);
        ctx.stroke();
      }
    }

    // Sidelines
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.8)';
    ctx.lineWidth = 4;
    ctx.strokeRect(0, 0, FIELD_WIDTH, FIELD_HEIGHT);

    // Hash marks
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.4)';
    ctx.lineWidth = 2;
    const hashY1 = FIELD_HEIGHT / 3;
    const hashY2 = (2 * FIELD_HEIGHT) / 3;
    
    for (let yard = 0; yard <= 100; yard += 1) {
      const x = (yard / 120) * FIELD_WIDTH;
      ctx.beginPath();
      ctx.moveTo(x, hashY1 - 10);
      ctx.lineTo(x, hashY1 + 10);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x, hashY2 - 10);
      ctx.lineTo(x, hashY2 + 10);
      ctx.stroke();
    }
  };

  const renderGhostTrails = (ctx) => {
    Object.entries(ghostTrails).forEach(([playerId, trail]) => {
      if (trail.length < 2) return;

      const isOffense = playerId.includes('WR') || playerId.includes('QB') || 
                        playerId.includes('RB') || playerId.includes('TE') || 
                        playerId.includes('OL');
      const trailColor = isOffense ? 'rgba(59, 130, 246, 0.5)' : 'rgba(239, 68, 68, 0.5)';

      ctx.strokeStyle = trailColor;
      ctx.lineWidth = 4;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';

      // Draw trail with gradient opacity
      for (let i = 0; i < trail.length - 1; i++) {
        const opacity = (i / trail.length) * 0.7;
        ctx.globalAlpha = opacity;
        
        ctx.beginPath();
        ctx.moveTo(trail[i].x * 10, trail[i].y * 10);
        ctx.lineTo(trail[i + 1].x * 10, trail[i + 1].y * 10);
        ctx.stroke();
      }
      ctx.globalAlpha = 1.0;

      // Draw trail dots
      ctx.fillStyle = trailColor;
      trail.forEach((point, idx) => {
        if (idx % 4 === 0) {
          const dotOpacity = (idx / trail.length) * 0.8;
          ctx.globalAlpha = dotOpacity;
          ctx.beginPath();
          ctx.arc(point.x * 10, point.y * 10, 3, 0, Math.PI * 2);
          ctx.fill();
        }
      });
      ctx.globalAlpha = 1.0;
    });
  };

  const renderPlayers = (ctx) => {
    if (!frameData || !frameData.players) return;

    frameData.players.forEach(player => {
      const x = player.x * 10;
      const y = player.y * 10;
      const isOffense = player.id.includes('WR') || player.id.includes('QB') || 
                        player.id.includes('RB') || player.id.includes('TE') || 
                        player.id.includes('OL');

      // Player shadow
      ctx.fillStyle = 'rgba(0, 0, 0, 0.4)';
      ctx.beginPath();
      ctx.arc(x + 2, y + 2, 14, 0, Math.PI * 2);
      ctx.fill();

      // Player circle with team coloring
      const gradient = ctx.createRadialGradient(x, y, 0, x, y, 14);
      if (isOffense) {
        gradient.addColorStop(0, '#60a5fa');
        gradient.addColorStop(1, '#3b82f6');
      } else {
        gradient.addColorStop(0, '#f87171');
        gradient.addColorStop(1, '#ef4444');
      }
      ctx.fillStyle = gradient;
      ctx.beginPath();
      ctx.arc(x, y, 14, 0, Math.PI * 2);
      ctx.fill();

      // Glow effect
      ctx.shadowBlur = 20;
      ctx.shadowColor = isOffense ? '#3b82f6' : '#ef4444';
      ctx.strokeStyle = isOffense ? '#93c5fd' : '#fca5a5';
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.shadowBlur = 0;

      // Player position label
      ctx.fillStyle = 'white';
      ctx.font = 'bold 9px Inter';
      ctx.textAlign = 'center';
      ctx.fillText(player.id.split('_')[0], x, y + 3);

      // Speed indicator
      if (player.speed > 6) {
        ctx.strokeStyle = 'rgba(34, 197, 94, 0.8)';
        ctx.lineWidth = 4;
        const angle = (player.direction * Math.PI) / 180;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + Math.cos(angle) * 25, y + Math.sin(angle) * 25);
        ctx.stroke();
        
        // Speed arrow head
        ctx.fillStyle = 'rgba(34, 197, 94, 0.8)';
        ctx.beginPath();
        const headX = x + Math.cos(angle) * 25;
        const headY = y + Math.sin(angle) * 25;
        ctx.arc(headX, headY, 3, 0, Math.PI * 2);
        ctx.fill();
      }
    });
  };

  const renderSuggestions = (ctx) => {
    suggestions.forEach(suggestion => {
      if (suggestion.priority === 'high') {
        const x = 600;
        const y = 100;

        // Pulsing glow
        const pulseSize = 8 + Math.sin(Date.now() / 200) * 3;
        ctx.fillStyle = 'rgba(34, 197, 94, 0.3)';
        ctx.beginPath();
        ctx.arc(x, y, pulseSize, 0, Math.PI * 2);
        ctx.fill();

        // Marker
        ctx.fillStyle = '#22c55e';
        ctx.beginPath();
        ctx.arc(x, y, 6, 0, Math.PI * 2);
        ctx.fill();
      }
    });
  };

  const renderStats = (ctx) => {
    if (!predictions) return;

    // Stats panel background
    const panelX = FIELD_WIDTH - 250;
    const panelY = 20;
    ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
    ctx.fillRect(panelX, panelY, 230, 120);
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.5)';
    ctx.lineWidth = 2;
    ctx.strokeRect(panelX, panelY, 230, 120);

    // Text
    ctx.fillStyle = 'white';
    ctx.font = 'bold 14px Inter';
    ctx.textAlign = 'left';
    ctx.fillText('LIVE PREDICTIONS', panelX + 10, panelY + 25);

    ctx.font = '12px Inter';
    ctx.fillStyle = '#94a3b8';
    ctx.fillText(`Route: ${predictions.route || 'N/A'}`, panelX + 10, panelY + 50);
    
    const prob = (predictions.probability * 100).toFixed(1);
    ctx.fillText(`Probability: ${prob}%`, panelX + 10, panelY + 70);
    
    const sep = predictions.separation?.toFixed(2) || 'N/A';
    ctx.fillText(`Separation: ${sep} yds`, panelX + 10, panelY + 90);
    
    // Probability bar
    ctx.fillStyle = 'rgba(59, 130, 246, 0.3)';
    ctx.fillRect(panelX + 10, panelY + 100, 210, 10);
    ctx.fillStyle = '#3b82f6';
    ctx.fillRect(panelX + 10, panelY + 100, 210 * (predictions.probability || 0), 10);
  };

  const handlePlayPause = () => {
    if (!isPlaying && wsRef.current) {
      wsRef.current.send(JSON.stringify({ type: 'start_simulation' }));
    }
    setIsPlaying(!isPlaying);
  };

  const handleReset = () => {
    setIsPlaying(false);
    setGhostTrails({});
    setCurrentFrame(0);
    setPredictions(null);
    setSuggestions([]);
    
    const canvas = canvasRef.current;
    if (canvas) {
      const ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, FIELD_WIDTH, FIELD_HEIGHT);
      renderField(ctx);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Live Field Visualization</h1>
          <p className="text-slate-400">Real-time player tracking with predictive analysis</p>
        </div>
        
        <div className="flex items-center space-x-4">
          <div className="glass-morphism px-4 py-2 rounded-lg">
            <span className="text-slate-400 text-sm">Frame: </span>
            <span className="text-white font-bold">{currentFrame}</span>
          </div>
          
          {predictions && (
            <div className="glass-morphism px-4 py-2 rounded-lg flex items-center space-x-2">
              <Zap className="w-4 h-4 text-yellow-400" />
              <span className="text-white font-bold">
                {(predictions.probability * 100).toFixed(0)}%
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Field Canvas */}
      <div className="relative">
        <div className="glass-morphism rounded-xl p-6 glow-effect">
          <canvas
            ref={canvasRef}
            width={FIELD_WIDTH}
            height={FIELD_HEIGHT}
            className="w-full h-auto rounded-lg shadow-2xl"
          />
        </div>

        {/* Suggestion Overlays */}
        {suggestions.map((suggestion, idx) => (
          <div
            key={idx}
            className="absolute suggestion-popup glass-morphism px-4 py-3 rounded-lg shadow-xl"
            style={{
              top: '40%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              zIndex: 10
            }}
          >
            <div className="flex items-center space-x-2">
              <Zap className="w-5 h-5 text-yellow-400" />
              <p className="text-white font-medium">{suggestion.message}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Controls */}
      <div className="glass-morphism rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <button
              onClick={handlePlayPause}
              className="flex items-center space-x-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-medium transition"
            >
              {isPlaying ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5" />}
              <span>{isPlaying ? 'Pause' : 'Start Simulation'}</span>
            </button>
            
            <button
              onClick={handleReset}
              className="flex items-center space-x-2 px-6 py-3 bg-slate-700 hover:bg-slate-600 rounded-lg font-medium transition"
            >
              <RotateCcw className="w-5 h-5" />
              <span>Reset</span>
            </button>
          </div>

          {/* Legend */}
          <div className="flex items-center space-x-6">
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 rounded-full bg-blue-500"></div>
              <span className="text-slate-400">Receiver</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-4 h-4 rounded-full bg-red-500"></div>
              <span className="text-slate-400">Defender</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-8 h-1 bg-blue-500 opacity-50"></div>
              <span className="text-slate-400">Ghost Trail</span>
            </div>
          </div>
        </div>
      </div>

      {/* Live Predictions Panel */}
      {predictions && (
        <div className="glass-morphism rounded-xl p-6">
          <h3 className="text-xl font-bold text-white mb-4">Real-Time Predictions</h3>
          <div className="grid grid-cols-3 gap-4">
            <div className="bg-slate-800 rounded-lg p-4">
              <p className="text-slate-400 text-sm mb-1">Recommended Route</p>
              <p className="text-2xl font-bold text-blue-400">{predictions.route}</p>
            </div>
            <div className="bg-slate-800 rounded-lg p-4">
              <p className="text-slate-400 text-sm mb-1">Success Probability</p>
              <p className="text-2xl font-bold text-green-400">
                {(predictions.probability * 100).toFixed(1)}%
              </p>
            </div>
            <div className="bg-slate-800 rounded-lg p-4">
              <p className="text-slate-400 text-sm mb-1">Separation</p>
              <p className="text-2xl font-bold text-purple-400">
                {predictions.separation?.toFixed(2)} yds
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default NFLFieldVisualizer;
