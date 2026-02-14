"""
Contextual Intelligence Module
===============================

Extracts game situation, coverage shell, and pre-snap motion features
to contextualize route performance beyond raw separation metrics.

Author: NFL Analytics Research Team
Date: 2026-02-14
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from scipy.spatial.distance import cdist


@dataclass
class GameContext:
    """Container for situational football context."""
    down: int
    distance: int
    quarter: int
    time_remaining: float
    score_differential: int
    field_position: float
    
    @property
    def leverage_index(self) -> float:
        """Calculate play leverage based on game state."""
        leverage = 1.0
        
        # Third/fourth down multiplier
        if self.down >= 3:
            leverage *= 1.5
        
        # Red zone bonus
        if self.field_position >= 80:
            leverage *= 1.3
        
        # Late-game situations
        if self.quarter == 4 and abs(self.score_differential) <= 8:
            leverage *= 1.4
        
        return leverage
    
    @property
    def expected_pass_rate(self) -> float:
        """Estimate pass probability from down/distance."""
        base_rate = 0.55
        
        # Factor distance to gain
        if self.distance > 7:
            base_rate += 0.15
        elif self.distance <= 3:
            base_rate -= 0.10
        
        # Down adjustments
        if self.down == 1:
            base_rate -= 0.05
        elif self.down >= 3:
            base_rate += 0.10
        
        return np.clip(base_rate, 0.2, 0.95)


class CoverageDetector:
    """
    Real-time coverage shell classification from pre-snap alignment.
    
    Uses defensive back positioning and depth to infer coverage scheme
    (Cover 0, 1, 2, 3, 4, 6, Man, Zone Match).
    """
    
    COVERAGE_SIGNATURES = {
        'Cover 0': {'safety_depth_mean': (0, 8), 'box_count': (7, 11)},
        'Cover 1': {'safety_depth_mean': (10, 15), 'box_count': (6, 8)},
        'Cover 2': {'safety_depth_mean': (12, 18), 'corners_depth': (5, 10)},
        'Cover 3': {'safety_depth_mean': (8, 12), 'corners_depth': (7, 12)},
        'Cover 4': {'safety_depth_mean': (10, 14), 'corners_depth': (8, 14)},
        'Cover 6': {'safety_depth_mean': (9, 13), 'corners_asymmetric': True},
    }
    
    def __init__(self):
        self.coverage_history: List[str] = []
    
    def detect_coverage_shell(
        self,
        defenders: pd.DataFrame,
        los_position: float
    ) -> Tuple[str, float]:
        """
        Classify coverage shell from pre-snap defender positions.
        
        Parameters
        ----------
        defenders : DataFrame
            Defender positions with columns ['x', 'y', 'position']
        los_position : float
            Line of scrimmage X coordinate
            
        Returns
        -------
        coverage_label : str
            Detected coverage scheme
        confidence : float
            Classification confidence [0, 1]
        """
        if defenders.empty:
            return 'Unknown', 0.0
        
        # Extract secondary positioning
        secondary = defenders[defenders['position'].isin(['SS', 'FS', 'CB', 'DB'])]
        if len(secondary) < 4:
            return 'Unknown', 0.0
        
        safeties = secondary[secondary['position'].str.contains('S')]
        corners = secondary[secondary['position'] == 'CB']
        
        # Calculate key metrics
        safety_depth = (safeties['x'] - los_position).mean() if not safeties.empty else 0
        corner_depth = (corners['x'] - los_position).mean() if not corners.empty else 0
        box_count = len(defenders[defenders['x'] < los_position + 5])
        
        # Match against signatures
        scores = {}
        for cov_type, signature in self.COVERAGE_SIGNATURES.items():
            score = 1.0
            
            if 'safety_depth_mean' in signature:
                low, high = signature['safety_depth_mean']
                if low <= safety_depth <= high:
                    score *= 1.0
                else:
                    score *= max(0.3, 1.0 - abs(safety_depth - (low + high)/2) / 5)
            
            if 'corners_depth' in signature:
                low, high = signature['corners_depth']
                if low <= corner_depth <= high:
                    score *= 1.0
                else:
                    score *= max(0.3, 1.0 - abs(corner_depth - (low + high)/2) / 5)
            
            if 'box_count' in signature:
                low, high = signature['box_count']
                if low <= box_count <= high:
                    score *= 1.0
                else:
                    score *= 0.5
            
            scores[cov_type] = score
        
        best_coverage = max(scores.items(), key=lambda x: x[1])
        self.coverage_history.append(best_coverage[0])
        
        return best_coverage[0], best_coverage[1]
    
    def get_coverage_tendencies(self, window: int = 10) -> Dict[str, float]:
        """Calculate coverage distribution over recent plays."""
        recent = self.coverage_history[-window:]
        if not recent:
            return {}
        
        unique, counts = np.unique(recent, return_counts=True)
        return dict(zip(unique, counts / len(recent)))


class MotionAnalyzer:
    """
    Quantify pre-snap motion impact on defensive alignment and coverage.
    """
    
    @staticmethod
    def detect_motion_event(
        receiver_positions: pd.DataFrame,
        snap_frame: int
    ) -> Optional[Dict]:
        """
        Identify and characterize pre-snap motion.
        
        Parameters
        ----------
        receiver_positions : DataFrame
            Receiver tracking data with 'frame_id', 'x', 'y', 's'
        snap_frame : int
            Frame index of ball snap
            
        Returns
        -------
        motion_features : dict or None
            Motion characteristics if detected, else None
        """
        pre_snap = receiver_positions[receiver_positions['frame_id'] < snap_frame]
        
        if len(pre_snap) < 5:
            return None
        
        # Calculate displacement and velocity
        displacement = np.hypot(
            pre_snap['x'].iloc[-1] - pre_snap['x'].iloc[0],
            pre_snap['y'].iloc[-1] - pre_snap['y'].iloc[0]
        )
        
        avg_speed = pre_snap['s'].mean()
        max_speed = pre_snap['s'].max()
        
        # Motion threshold
        if displacement < 2.0 and max_speed < 3.0:
            return None
        
        # Classify motion type
        lateral_displacement = abs(pre_snap['y'].iloc[-1] - pre_snap['y'].iloc[0])
        vertical_displacement = abs(pre_snap['x'].iloc[-1] - pre_snap['x'].iloc[0])
        
        if lateral_displacement > vertical_displacement:
            motion_type = 'Orbit' if lateral_displacement > 8 else 'Shift'
        else:
            motion_type = 'Jet' if vertical_displacement > 5 else 'Quick'
        
        return {
            'motion_detected': True,
            'motion_type': motion_type,
            'displacement': displacement,
            'avg_speed': avg_speed,
            'max_speed': max_speed,
            'duration_frames': len(pre_snap),
        }
    
    @staticmethod
    def measure_defensive_reaction(
        defenders_pre: pd.DataFrame,
        defenders_post: pd.DataFrame,
        motion_player_id: int
    ) -> Dict[str, float]:
        """
        Quantify how defensive alignment changed in response to motion.
        
        Returns
        -------
        reaction_metrics : dict
            - adjustment_magnitude: Average defender displacement
            - attention_drawn: Number of defenders adjusting > 1 yard
            - coverage_rotation: Binary indicator of shell change
        """
        if defenders_pre.empty or defenders_post.empty:
            return {'adjustment_magnitude': 0.0, 'attention_drawn': 0, 'coverage_rotation': 0.0}
        
        # Match defenders across frames
        common_ids = set(defenders_pre['nfl_id']).intersection(defenders_post['nfl_id'])
        
        displacements = []
        for defender_id in common_ids:
            pre = defenders_pre[defenders_pre['nfl_id'] == defender_id].iloc[0]
            post = defenders_post[defenders_post['nfl_id'] == defender_id].iloc[0]
            
            displacement = np.hypot(post['x'] - pre['x'], post['y'] - pre['y'])
            displacements.append(displacement)
        
        displacements = np.array(displacements)
        
        return {
            'adjustment_magnitude': displacements.mean(),
            'attention_drawn': int(np.sum(displacements > 1.0)),
            'coverage_rotation': float(displacements.max() > 3.0),
        }


def compute_situational_weight(game_context: GameContext, coverage: str) -> float:
    """
    Combine game situation and coverage into unified importance weight.
    
    Parameters
    ----------
    game_context : GameContext
        Down, distance, score, field position
    coverage : str
        Detected coverage shell
        
    Returns
    -------
    weight : float
        Importance multiplier for play outcome
    """
    base_weight = game_context.leverage_index
    
    # Coverage difficulty adjustment
    coverage_difficulty = {
        'Cover 0': 1.3,  # Blitz, higher variance
        'Cover 1': 1.1,
        'Cover 2': 1.0,
        'Cover 3': 0.95,
        'Cover 4': 0.9,
        'Cover 6': 1.05,
    }
    
    coverage_mult = coverage_difficulty.get(coverage, 1.0)
    
    return base_weight * coverage_mult


def extract_contextual_features(
    play_data: pd.DataFrame,
    game_state: Dict,
    defenders: pd.DataFrame
) -> pd.DataFrame:
    """
    Main pipeline: extract all contextual features for a play.
    
    Parameters
    ----------
    play_data : DataFrame
        Receiver tracking data
    game_state : dict
        Keys: down, distance, quarter, time, score_diff, field_pos
    defenders : DataFrame
        Defensive player positions
        
    Returns
    -------
    features : DataFrame
        Augmented play data with context columns
    """
    context = GameContext(**game_state)
    coverage_detector = CoverageDetector()
    
    # Detect coverage shell
    snap_frame = play_data[play_data['event'] == 'ball_snap'].iloc[0]['frame_id'] if 'event' in play_data.columns else 0
    defenders_pre = defenders[defenders['frame_id'] == snap_frame]
    
    coverage, coverage_conf = coverage_detector.detect_coverage_shell(
        defenders_pre,
        game_state['field_pos']
    )
    
    # Analyze motion
    motion_features = MotionAnalyzer.detect_motion_event(
        play_data,
        snap_frame
    ) or {}
    
    # Calculate situational weight
    situation_weight = compute_situational_weight(context, coverage)
    
    # Append features
    play_data = play_data.copy()
    play_data['down'] = context.down
    play_data['distance'] = context.distance
    play_data['leverage_index'] = context.leverage_index
    play_data['expected_pass_rate'] = context.expected_pass_rate
    play_data['coverage_shell'] = coverage
    play_data['coverage_confidence'] = coverage_conf
    play_data['situation_weight'] = situation_weight
    
    for key, val in motion_features.items():
        play_data[f'motion_{key}'] = val
    
    return play_data
