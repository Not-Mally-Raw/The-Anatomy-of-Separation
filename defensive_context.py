"""
Defensive Context Module
=========================

Opponent-adjusted metrics accounting for defender quality,
help coverage proximity, and defensive scheme tendencies.

Author: NFL Analytics Research Team
Date: 2026-02-14
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy.spatial import distance_matrix


@dataclass
class DefenderProfile:
    """Historical performance profile for a defensive back."""
    player_id: int
    player_name: str
    coverage_grade: float  # 0-100 scale
    separation_allowed: float  # Average yards
    completion_rate_allowed: float
    epa_allowed_per_target: float
    press_rate: float
    
    @property
    def quality_tier(self) -> str:
        """Classify defender into talent tier."""
        if self.coverage_grade >= 80:
            return 'Elite'
        elif self.coverage_grade >= 65:
            return 'Above Average'
        elif self.coverage_grade >= 50:
            return 'Average'
        else:
            return 'Below Average'


class DefenderQualityAdjuster:
    """
    Adjusts route performance metrics based on opponent defender quality.
    """
    
    def __init__(self, defender_profiles: Dict[int, DefenderProfile]):
        """
        Parameters
        ----------
        defender_profiles : dict
            Mapping of player_id -> DefenderProfile
        """
        self.profiles = defender_profiles
        self.league_avg_grade = np.mean([p.coverage_grade for p in defender_profiles.values()])
    
    def get_difficulty_multiplier(self, defender_id: int) -> float:
        """
        Calculate difficulty scalar based on defender quality.
        
        Parameters
        ----------
        defender_id : int
            NFL player ID of primary defender
            
        Returns
        -------
        multiplier : float
            Value > 1.0 for elite defenders, < 1.0 for weak defenders
        """
        if defender_id not in self.profiles:
            return 1.0  # Unknown defender, assume league average
        
        profile = self.profiles[defender_id]
        
        # Scale relative to league average
        grade_diff = profile.coverage_grade - self.league_avg_grade
        multiplier = 1.0 + (grade_diff / 100)
        
        return np.clip(multiplier, 0.5, 1.5)
    
    def adjust_separation_metric(
        self,
        raw_separation: float,
        defender_id: int
    ) -> float:
        """
        Convert raw separation to opponent-adjusted value.
        
        Parameters
        ----------
        raw_separation : float
            Physical distance in yards
        defender_id : int
            Primary defender ID
            
        Returns
        -------
        adjusted_separation : float
            Separation normalized for defender quality
        """
        multiplier = self.get_difficulty_multiplier(defender_id)
        
        # Beating an elite corner by 1 yard = beating average corner by 1.3 yards
        return raw_separation * multiplier
    
    def expected_success_rate(
        self,
        separation: float,
        defender_id: int,
        route_depth: float
    ) -> float:
        """
        Calculate probability of completion given defender and separation.
        
        Parameters
        ----------
        separation : float
            Yards of separation at arrival
        defender_id : int
            Primary defender
        route_depth : float
            Route depth in yards
            
        Returns
        -------
        success_prob : float
            Expected completion rate [0, 1]
        """
        if defender_id not in self.profiles:
            base_prob = 0.65  # League average
        else:
            profile = self.profiles[defender_id]
            base_prob = 1.0 - profile.completion_rate_allowed
        
        # Separation bonus (logistic curve)
        sep_bonus = 1.0 / (1.0 + np.exp(-0.5 * (separation - 1.5)))
        
        # Depth penalty (longer routes harder)
        depth_penalty = np.exp(-0.02 * route_depth)
        
        prob = base_prob * sep_bonus * depth_penalty
        
        return np.clip(prob, 0.05, 0.95)


class HelpCoverageAnalyzer:
    """
    Measures proximity and effectiveness of help defenders (safety bracket, zone drops).
    """
    
    @staticmethod
    def detect_help_defenders(
        target_position: np.ndarray,
        all_defenders: pd.DataFrame,
        primary_defender_id: int,
        help_radius: float = 8.0
    ) -> pd.DataFrame:
        """
        Identify secondary defenders within help range.
        
        Parameters
        ----------
        target_position : array, shape (2,)
            (x, y) coordinates of receiver
        all_defenders : DataFrame
            All defensive players with 'x', 'y', 'nfl_id'
        primary_defender_id : int
            ID of primary coverage defender
        help_radius : float
            Maximum distance to qualify as help (yards)
            
        Returns
        -------
        help_defenders : DataFrame
            Subset of defenders providing help coverage
        """
        help_candidates = all_defenders[all_defenders['nfl_id'] != primary_defender_id].copy()
        
        if help_candidates.empty:
            return pd.DataFrame()
        
        positions = help_candidates[['x', 'y']].values
        distances = distance_matrix([target_position], positions)[0]
        
        help_mask = distances <= help_radius
        help_candidates['help_distance'] = distances
        
        return help_candidates[help_mask].sort_values('help_distance')
    
    @staticmethod
    def calculate_help_pressure(
        help_defenders: pd.DataFrame,
        target_velocity: np.ndarray,
        window_size: float = 3.0
    ) -> Dict[str, float]:
        """
        Quantify how much help defenders constrain the catch window.
        
        Parameters
        ----------
        help_defenders : DataFrame
            Help defenders with 'x', 'y', 'vx', 'vy', 'help_distance'
        target_velocity : array, shape (2,)
            Receiver velocity vector (vx, vy)
        window_size : float
            Catch radius in yards
            
        Returns
        -------
        pressure_metrics : dict
            - help_count: Number of help defenders
            - nearest_help_dist: Closest help distance
            - closing_speed: Speed of help converging (yd/s)
            - window_shrink_rate: Rate window is collapsing (yd/s)
        """
        if help_defenders.empty:
            return {
                'help_count': 0,
                'nearest_help_dist': np.inf,
                'closing_speed': 0.0,
                'window_shrink_rate': 0.0
            }
        
        help_count = len(help_defenders)
        nearest_dist = help_defenders['help_distance'].min()
        
        # Calculate closing velocity
        if 'vx' in help_defenders.columns and 'vy' in help_defenders.columns:
            help_velocities = help_defenders[['vx', 'vy']].values
            relative_vel = help_velocities - target_velocity
            closing_speeds = np.linalg.norm(relative_vel, axis=1)
            avg_closing = closing_speeds.mean()
            
            # Window shrink = how fast the catch radius is compressed
            shrink_rate = avg_closing * (window_size / nearest_dist) if nearest_dist > 0 else 0
        else:
            avg_closing = 0.0
            shrink_rate = 0.0
        
        return {
            'help_count': help_count,
            'nearest_help_dist': nearest_dist,
            'closing_speed': avg_closing,
            'window_shrink_rate': shrink_rate
        }
    
    @staticmethod
    def classify_coverage_type(
        help_count: int,
        nearest_help_dist: float
    ) -> str:
        """
        Determine coverage scheme from help geometry.
        
        Returns
        -------
        coverage_type : str
            'Single', 'Bracket', 'Zone Drop', 'Deep Half'
        """
        if help_count == 0:
            return 'Single'
        elif nearest_help_dist < 5.0:
            return 'Bracket'
        elif help_count >= 2:
            return 'Zone Drop'
        else:
            return 'Deep Half'


def compute_opponent_adjusted_epa(
    raw_epa: float,
    defender_id: int,
    help_pressure: Dict[str, float],
    adjuster: DefenderQualityAdjuster
) -> float:
    """
    Adjust EPA for defender quality and help coverage.
    
    Parameters
    ----------
    raw_epa : float
        Observed EPA from play
    defender_id : int
        Primary coverage defender
    help_pressure : dict
        Output from HelpCoverageAnalyzer.calculate_help_pressure
    adjuster : DefenderQualityAdjuster
        Initialized with defender profiles
        
    Returns
    -------
    adjusted_epa : float
        EPA accounting for opponent difficulty
    """
    difficulty_mult = adjuster.get_difficulty_multiplier(defender_id)
    
    # Help coverage discount (more help = easier)
    help_discount = 1.0
    if help_pressure['help_count'] > 0:
        help_discount = 0.85 if help_pressure['nearest_help_dist'] < 5 else 0.95
    
    adjusted = raw_epa * difficulty_mult / help_discount
    
    return adjusted


def build_matchup_matrix(
    receiver_stats: pd.DataFrame,
    defender_profiles: Dict[int, DefenderProfile]
) -> pd.DataFrame:
    """
    Create receiver vs. defender matchup advantage matrix.
    
    Parameters
    ----------
    receiver_stats : DataFrame
        Columns: receiver_id, avg_separation, epa_per_target, catch_rate
    defender_profiles : dict
        Defender quality profiles
        
    Returns
    -------
    matchup_matrix : DataFrame
        Rows = receivers, Cols = defenders, Values = expected EPA advantage
    """
    receivers = receiver_stats['receiver_id'].unique()
    defenders = list(defender_profiles.keys())
    
    matrix = np.zeros((len(receivers), len(defenders)))
    
    for i, wr_id in enumerate(receivers):
        wr_row = receiver_stats[receiver_stats['receiver_id'] == wr_id].iloc[0]
        wr_avg_epa = wr_row.get('epa_per_target', 0.0)
        wr_avg_sep = wr_row.get('avg_separation', 2.0)
        
        for j, db_id in enumerate(defenders):
            db_profile = defender_profiles[db_id]
            
            # Expected advantage = WR skill vs DB allowed
            sep_advantage = wr_avg_sep - db_profile.separation_allowed
            epa_advantage = wr_avg_epa - db_profile.epa_allowed_per_target
            
            # Combine into scalar
            advantage = 0.6 * epa_advantage + 0.4 * sep_advantage
            matrix[i, j] = advantage
    
    return pd.DataFrame(
        matrix,
        index=receivers,
        columns=defenders
    )


def extract_defensive_context(
    play_data: pd.DataFrame,
    primary_defender_id: int,
    all_defenders: pd.DataFrame,
    defender_adjuster: DefenderQualityAdjuster
) -> Dict[str, float]:
    """
    Main pipeline: compute all defensive context features.
    
    Parameters
    ----------
    play_data : DataFrame
        Receiver tracking for single play
    primary_defender_id : int
        Primary coverage assignment
    all_defenders : DataFrame
        All defensive players on play
    defender_adjuster : DefenderQualityAdjuster
        Initialized with league profiles
        
    Returns
    -------
    features : dict
        Defensive context metrics
    """
    # Get catch point or final frame
    catch_frame = play_data.iloc[-1] if not play_data.empty else None
    
    if catch_frame is None:
        return {}
    
    target_pos = np.array([catch_frame['x'], catch_frame['y']])
    target_vel = np.array([catch_frame.get('vx', 0), catch_frame.get('vy', 0)])
    
    # Detect help coverage
    help_defs = HelpCoverageAnalyzer.detect_help_defenders(
        target_pos,
        all_defenders,
        primary_defender_id
    )
    
    help_pressure = HelpCoverageAnalyzer.calculate_help_pressure(
        help_defs,
        target_vel
    )
    
    coverage_type = HelpCoverageAnalyzer.classify_coverage_type(
        help_pressure['help_count'],
        help_pressure['nearest_help_dist']
    )
    
    # Defender quality
    difficulty = defender_adjuster.get_difficulty_multiplier(primary_defender_id)
    
    return {
        'primary_defender_id': primary_defender_id,
        'defender_difficulty': difficulty,
        'coverage_type': coverage_type,
        **help_pressure
    }
