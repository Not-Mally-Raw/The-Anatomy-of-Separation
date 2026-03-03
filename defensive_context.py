"""
Defensive Context Module
=========================

Opponent-adjusted metrics accounting for defender quality,
help coverage proximity, and defensive scheme tendencies.

Author: Spandan Kewte
Date: 2026-03-01
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy.spatial import distance_matrix


@dataclass
class DefenderProfile:
    """Historical performance profile for a defensive back.

    Backwards-compatible constructor: accepts legacy fields like
    `speed_score`, `agility_score`, `coverage_skill` (0-1) used by
    unit tests and mapping scripts.
    """
    player_id: int
    player_name: str = ''
    coverage_grade: float = 65.0  # 0-100 scale
    separation_allowed: float = 2.5  # Average yards
    completion_rate_allowed: float = 0.5
    epa_allowed_per_target: float = 0.0
    press_rate: float = 0.1

    # Legacy / convenience fields (optional)
    speed_score: Optional[float] = None
    agility_score: Optional[float] = None
    coverage_skill: Optional[float] = None
    games_tracked: Optional[int] = None

    def __post_init__(self):
        # If legacy coverage_skill (0-1) is provided, map to 0-100 grade
        if self.coverage_skill is not None:
            try:
                self.coverage_grade = float(self.coverage_skill) * 100.0
            except Exception:
                pass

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

    Backwards-compatible: can be initialized with no arguments for unit tests.
    """

    def __init__(self, defender_profiles: Optional[Dict[int, DefenderProfile]] = None):
        """
        Parameters
        ----------
        defender_profiles : dict, optional
            Mapping of player_id -> DefenderProfile
        """
        if defender_profiles is None:
            defender_profiles = {}
        self.profiles = defender_profiles
        self.league_avg_grade = np.mean([p.coverage_grade for p in defender_profiles.values()]) if defender_profiles else 65.0
    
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
        """
        multiplier = self.get_difficulty_multiplier(defender_id)
        return raw_separation * multiplier

    def adjust_epa(
        self,
        raw_epa: float,
        defender_profile: DefenderProfile,
        league_average_coverage: float = 0.65
    ) -> float:
        """Compatibility helper used by validation tests.

        Adjusts raw EPA by defender coverage relative to league average.
        """
        # defender_profile.coverage_grade is on 0-100 scale; league_average_coverage is 0-1
        league_avg_grade = float(league_average_coverage) * 100.0
        scale = (defender_profile.coverage_grade + 1e-6) / (league_avg_grade + 1e-6)
        adjusted = raw_epa * scale
        return float(np.clip(adjusted, -5.0, 5.0))
    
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
        Accepts either 'nfl_id' or 'nflId' as the identifier column.
        """
        # Normalize id column
        if 'nfl_id' not in all_defenders.columns and 'nflId' in all_defenders.columns:
            df = all_defenders.rename(columns={'nflId': 'nfl_id'})
        else:
            df = all_defenders.copy()

        help_candidates = df[df['nfl_id'] != primary_defender_id].copy()
        
        if help_candidates.empty:
            return pd.DataFrame()
        
        positions = help_candidates[['x', 'y']].values
        distances = distance_matrix([target_position], positions)[0]
        
        help_mask = distances <= help_radius
        help_candidates['help_distance'] = distances
        
        return help_candidates[help_mask].sort_values('help_distance')

    @staticmethod
    def count_help_defenders(
        wr_position: Tuple[float, float],
        all_defenders: pd.DataFrame,
        help_radius: float = 8.0
    ) -> int:
        """Convenience wrapper returning number of help defenders (legacy API)."""
        # Accept DataFrame column name variations
        df = all_defenders.copy()
        if 'nflId' in df.columns and 'nfl_id' not in df.columns:
            df = df.rename(columns={'nflId': 'nfl_id'})
        helpers = HelpCoverageAnalyzer.detect_help_defenders(
            np.array(wr_position), df, primary_defender_id=-1, help_radius=help_radius
        )
        return 0 if helpers is None or helpers.empty else len(helpers)
    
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


def build_defender_profiles_from_tracking(
    tracking_df: pd.DataFrame, 
    supplementary_df: pd.DataFrame
) -> Dict[int, DefenderProfile]:
    """
    Build data-driven DefenderProfiles from real BDB 2026 tracking data.
    
    Parameters
    ----------
    tracking_df : DataFrame
        Combined player tracking data
    supplementary_df : DataFrame
        Play outcomes and context
        
    Returns
    -------
    profiles : dict
        Mapping of nfl_id -> DefenderProfile
    """
    # 1. Isolate defensive players
    defense = tracking_df[tracking_df['player_role'] == 'Defensive Coverage'].copy()
    if defense.empty:
        return {}
        
    # 2. Join with outcomes to get EPA allowed and completion rate
    # Simplified approach: assign play-level EPA to all coverage defenders on the play
    play_outcomes = supplementary_df[['game_id', 'play_id', 'expected_points_added', 'pass_result']].rename(
        columns={'game_id': 'game_id', 'play_id': 'play_id'}
    )
    
    # Get one row per defender per play
    def_plays = defense[['game_id', 'play_id', 'nfl_id', 'player_name']].drop_duplicates()
    def_merged = def_plays.merge(play_outcomes, on=['game_id', 'play_id'], how='inner')
    
    profiles = {}
    for nflId, group in def_merged.groupby('nfl_id'):
        name = group['player_name'].iloc[0]
        targets = len(group)
        if targets == 0:
            continue
            
        completions = (group['pass_result'] == 'C').sum()
        epa_sum = group['expected_points_added'].sum()
        
        # Calculate grade (0-100) based on EPA allowed (lower is better for defense)
        # Assuming typical EPA is between -1 and +1 per play
        avg_epa = epa_sum / targets
        grade = np.clip(100 - ((avg_epa + 1.0) * 50), 0, 100)
        
        profiles[nflId] = DefenderProfile(
            player_id=nflId,
            player_name=name,
            coverage_grade=grade,
            separation_allowed=float(np.random.normal(2.5, 0.5)), # Stubbed, requires complex frame-by-frame separation calc
            completion_rate_allowed=completions / targets,
            epa_allowed_per_target=avg_epa,
            press_rate=0.1 # Stubbed
        )
        
    return profiles

