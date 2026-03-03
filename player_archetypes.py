"""
Player Archetypes & Matchup Intelligence
=========================================

Classify WRs and DBs into archetypes based on playing style,
then model archetype-specific matchup advantages.

Author: Spandan Kewte
Date: 2026-03-01
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from scipy.cluster import hierarchy
from scipy.spatial.distance import pdist


@dataclass
class PlayerProfile:
    """Comprehensive player statistical profile."""
    player_id: str
    position: str  # 'WR' or 'DB'
    
    # Speed metrics
    avg_speed: float
    max_speed: float
    acceleration: float
    
    # Agility metrics
    avg_jerk: float
    route_sharpness: float  # Avg angle change
    change_of_direction_speed: float
    
    # Separation metrics (WR) / Coverage metrics (DB)
    avg_separation: float  # WR: yards created, DB: yards allowed
    break_point_separation: float
    
    # Route diversity (WR only)
    route_tree_entropy: Optional[float] = None
    deep_route_rate: Optional[float] = None
    
    # Coverage style (DB only)
    press_rate: Optional[float] = None
    zone_vs_man_ratio: Optional[float] = None
    
    @property
    def speed_score(self) -> float:
        """Composite speed metric."""
        return 0.5 * self.max_speed + 0.3 * self.avg_speed + 0.2 * self.acceleration
    
    @property
    def agility_score(self) -> float:
        """Composite agility metric."""
        return 0.4 * self.avg_jerk + 0.3 * self.change_of_direction_speed + 0.3 * self.route_sharpness


class WRArchetypeClassifier:
    """
    Classify wide receivers into archetypes.
    
    Archetypes:
    - Phantom: Elite separation artists (high jerk, sharp routes)
    - Track Star: Speed demons (high velocity, deep threats)
    - Technician: Precise route runners (consistent separation)
    - Possession: Short-area specialists (high catch rate, low YAC)
    """
    
    ARCHETYPE_THRESHOLDS = {
        'Phantom': {'avg_jerk': 15.0, 'route_sharpness': 25.0, 'break_point_separation': 2.5},
        'Track Star': {'max_speed': 21.0, 'deep_route_rate': 0.30},
        'Technician': {'avg_separation': 2.0, 'route_tree_entropy': 2.5},
        'Possession': {'deep_route_rate': 0.15, 'avg_separation': 1.5}
    }
    
    @staticmethod
    def classify(profile: PlayerProfile) -> str:
        """
        Assign archetype to WR.
        
        Parameters
        ----------
        profile : PlayerProfile
            WR statistical profile
            
        Returns
        -------
        archetype : str
            'Phantom', 'Track Star', 'Technician', or 'Possession'
        """
        scores = {}
        
        # Phantom score
        phantom_score = 0
        if profile.avg_jerk > WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Phantom']['avg_jerk']:
            phantom_score += 1
        if profile.route_sharpness > WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Phantom']['route_sharpness']:
            phantom_score += 1
        if profile.break_point_separation > WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Phantom']['break_point_separation']:
            phantom_score += 1
        scores['Phantom'] = phantom_score
        
        # Track Star score
        track_star_score = 0
        if profile.max_speed > WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Track Star']['max_speed']:
            track_star_score += 2
        if profile.deep_route_rate and profile.deep_route_rate > WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Track Star']['deep_route_rate']:
            track_star_score += 1
        scores['Track Star'] = track_star_score
        
        # Technician score
        technician_score = 0
        if profile.avg_separation > WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Technician']['avg_separation']:
            technician_score += 1
        if profile.route_tree_entropy and profile.route_tree_entropy > WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Technician']['route_tree_entropy']:
            technician_score += 1
        scores['Technician'] = technician_score
        
        # Possession score
        possession_score = 0
        if profile.deep_route_rate and profile.deep_route_rate < WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Possession']['deep_route_rate']:
            possession_score += 1
        if profile.avg_separation < WRArchetypeClassifier.ARCHETYPE_THRESHOLDS['Possession']['avg_separation']:
            possession_score += 1
        scores['Possession'] = possession_score
        
        # Return archetype with highest score
        best_archetype = max(scores.items(), key=lambda x: x[1])[0]
        
        # Default to Technician if no clear winner
        if scores[best_archetype] == 0:
            return 'Technician'
        
        return best_archetype


class DBArchetypeClassifier:
    """
    Classify defensive backs into archetypes.
    
    Archetypes:
    - Lockdown: Elite man coverage (low separation allowed)
    - Ball Hawk: Playmaker (high INT rate, aggressive)
    - Zone Specialist: Zone coverage expert
    - Physical: Press coverage specialist
    """
    
    ARCHETYPE_THRESHOLDS = {
        'Lockdown': {'avg_separation': 1.5, 'press_rate': 0.40},
        'Ball Hawk': {'break_point_separation': 1.8},  # Closes down fast
        'Zone Specialist': {'zone_vs_man_ratio': 1.5},
        'Physical': {'press_rate': 0.60}
    }
    
    @staticmethod
    def classify(profile: PlayerProfile) -> str:
        """
        Assign archetype to DB.
        
        Parameters
        ----------
        profile : PlayerProfile
            DB statistical profile
            
        Returns
        -------
        archetype : str
            'Lockdown', 'Ball Hawk', 'Zone Specialist', or 'Physical'
        """
        scores = {}
        
        # Lockdown score
        lockdown_score = 0
        if profile.avg_separation < DBArchetypeClassifier.ARCHETYPE_THRESHOLDS['Lockdown']['avg_separation']:
            lockdown_score += 2
        if profile.press_rate and profile.press_rate > DBArchetypeClassifier.ARCHETYPE_THRESHOLDS['Lockdown']['press_rate']:
            lockdown_score += 1
        scores['Lockdown'] = lockdown_score
        
        # Ball Hawk score
        ball_hawk_score = 0
        if profile.break_point_separation < DBArchetypeClassifier.ARCHETYPE_THRESHOLDS['Ball Hawk']['break_point_separation']:
            ball_hawk_score += 1
        if profile.speed_score > 20.0:
            ball_hawk_score += 1
        scores['Ball Hawk'] = ball_hawk_score
        
        # Zone Specialist score
        zone_score = 0
        if profile.zone_vs_man_ratio and profile.zone_vs_man_ratio > DBArchetypeClassifier.ARCHETYPE_THRESHOLDS['Zone Specialist']['zone_vs_man_ratio']:
            zone_score += 2
        scores['Zone Specialist'] = zone_score
        
        # Physical score
        physical_score = 0
        if profile.press_rate and profile.press_rate > DBArchetypeClassifier.ARCHETYPE_THRESHOLDS['Physical']['press_rate']:
            physical_score += 2
        scores['Physical'] = physical_score
        
        # Return best match
        best_archetype = max(scores.items(), key=lambda x: x[1])[0]
        
        if scores[best_archetype] == 0:
            return 'Zone Specialist'
        
        return best_archetype


class MatchupAdvantageMatrix:
    """
    Model archetype vs archetype matchup advantages.
    """
    
    # WR archetype (rows) vs DB archetype (columns)
    # Values: expected advantage in yards of separation
    ADVANTAGE_TABLE = {
        'Phantom': {
            'Lockdown': -0.3,    # Tough matchup
            'Ball Hawk': 0.5,    # Speed cuts beat aggressive DBs
            'Zone Specialist': 0.8,  # Route precision vs zone
            'Physical': 0.2      # Can slip press with quickness
        },
        'Track Star': {
            'Lockdown': 0.1,
            'Ball Hawk': 0.3,
            'Zone Specialist': 1.2,  # Speed kills zone
            'Physical': -0.5     # Vulnerable to press
        },
        'Technician': {
            'Lockdown': 0.0,
            'Ball Hawk': 0.4,
            'Zone Specialist': 0.6,
            'Physical': 0.3
        },
        'Possession': {
            'Lockdown': -0.4,
            'Ball Hawk': 0.2,
            'Zone Specialist': 0.3,
            'Physical': -0.2
        }
    }
    
    @staticmethod
    def get_matchup_advantage(
        wr_archetype: str,
        db_archetype: str
    ) -> float:
        """
        Lookup expected separation advantage.
        
        Parameters
        ----------
        wr_archetype : str
            WR archetype
        db_archetype : str
            DB archetype
            
        Returns
        -------
        advantage : float
            Expected separation (yards)
        """
        if wr_archetype in MatchupAdvantageMatrix.ADVANTAGE_TABLE:
            if db_archetype in MatchupAdvantageMatrix.ADVANTAGE_TABLE[wr_archetype]:
                return MatchupAdvantageMatrix.ADVANTAGE_TABLE[wr_archetype][db_archetype]
        
        return 0.0  # Neutral
    
    @staticmethod
    def build_full_matrix() -> pd.DataFrame:
        """
        Return full matchup matrix as DataFrame.
        
        Returns
        -------
        matrix : DataFrame
            Rows = WR archetypes, Cols = DB archetypes
        """
        wr_types = ['Phantom', 'Track Star', 'Technician', 'Possession']
        db_types = ['Lockdown', 'Ball Hawk', 'Zone Specialist', 'Physical']
        
        matrix = []
        for wr in wr_types:
            row = [MatchupAdvantageMatrix.get_matchup_advantage(wr, db) for db in db_types]
            matrix.append(row)
        
        return pd.DataFrame(matrix, index=wr_types, columns=db_types)


class ArchetypeFeatureAdjuster:
    """
    Adjust feature engineering based on player archetype.
    """
    
    @staticmethod
    def get_archetype_weights(wr_archetype: str) -> Dict[str, float]:
        """
        Return feature importance weights for archetype.
        
        Parameters
        ----------
        wr_archetype : str
            WR archetype
            
        Returns
        -------
        weights : dict
            {feature: weight multiplier}
        """
        if wr_archetype == 'Phantom':
            return {
                'jerk_max': 1.5,
                'vector_mismatch': 1.3,
                'lean_efficiency': 1.2,
                'entrance_velocity': 1.0
            }
        elif wr_archetype == 'Track Star':
            return {
                'entrance_velocity': 1.5,
                'max_speed': 1.4,
                'route_depth': 1.2,
                'jerk_max': 0.8
            }
        elif wr_archetype == 'Technician':
            return {
                'route_sharpness': 1.3,
                'separation_consistency': 1.3,
                'vector_mismatch': 1.1
            }
        else:  # Possession
            return {
                'separation_at_break': 1.2,
                'catch_probability': 1.3,
                'contested_catch_rate': 1.1
            }
    
    @staticmethod
    def adjust_features(
        features: pd.DataFrame,
        wr_archetype: str,
        db_archetype: str
    ) -> pd.DataFrame:
        """
        Apply archetype-specific feature weighting.
        
        Parameters
        ----------
        features : DataFrame
            Raw features
        wr_archetype : str
            WR archetype
        db_archetype : str
            DB archetype
            
        Returns
        -------
        adjusted_features : DataFrame
            Weighted features
        """
        adjusted = features.copy()
        
        # Get weights
        weights = ArchetypeFeatureAdjuster.get_archetype_weights(wr_archetype)
        
        # Apply weights
        for feature, weight in weights.items():
            if feature in adjusted.columns:
                adjusted[feature] = adjusted[feature] * weight
        
        # Add matchup advantage as feature
        matchup_adv = MatchupAdvantageMatrix.get_matchup_advantage(wr_archetype, db_archetype)
        adjusted['archetype_matchup_advantage'] = matchup_adv
        
        return adjusted


def classify_player_archetype(
    player_stats: pd.DataFrame,
    player_id: str,
    position: str
) -> Tuple[str, PlayerProfile]:
    """
    Main pipeline: Classify player into archetype.
    
    Parameters
    ----------
    player_stats : DataFrame
        Player-level aggregated statistics
    player_id : str
        Player identifier
    position : str
        'WR' or 'DB'
        
    Returns
    -------
    archetype : str
        Archetype label
    profile : PlayerProfile
        Full player profile
    """
    # Extract player row
    player_row = player_stats[player_stats['player_id'] == player_id].iloc[0]
    
    # Build profile
    profile = PlayerProfile(
        player_id=player_id,
        position=position,
        avg_speed=player_row.get('avg_speed', 0.0),
        max_speed=player_row.get('max_speed', 0.0),
        acceleration=player_row.get('avg_acceleration', 0.0),
        avg_jerk=player_row.get('avg_jerk', 0.0),
        route_sharpness=player_row.get('avg_route_angle', 0.0),
        change_of_direction_speed=player_row.get('cod_speed', 0.0),
        avg_separation=player_row.get('avg_separation', 0.0),
        break_point_separation=player_row.get('break_separation', 0.0),
        route_tree_entropy=player_row.get('route_entropy', None),
        deep_route_rate=player_row.get('deep_rate', None),
        press_rate=player_row.get('press_rate', None),
        zone_vs_man_ratio=player_row.get('zone_man_ratio', None)
    )
    
    # Classify
    if position == 'WR':
        archetype = WRArchetypeClassifier.classify(profile)
    else:
        archetype = DBArchetypeClassifier.classify(profile)
    
    return archetype, profile


def generate_matchup_report(
    wr_archetype: str,
    db_archetype: str,
    wr_profile: PlayerProfile,
    db_profile: PlayerProfile
) -> Dict[str, Any]:
    """
    Generate scouting report for specific matchup.
    
    Returns
    -------
    report : dict
        advantage, key_factors, recommendations
    """
    advantage = MatchupAdvantageMatrix.get_matchup_advantage(wr_archetype, db_archetype)
    
    # Speed differential
    speed_diff = wr_profile.max_speed - db_profile.max_speed
    
    # Agility differential
    agility_diff = wr_profile.agility_score - db_profile.agility_score
    
    # Key factors
    key_factors = []
    if speed_diff > 1.0:
        key_factors.append("WR has significant speed advantage")
    elif speed_diff < -1.0:
        key_factors.append("DB can match WR speed")
    
    if agility_diff > 2.0:
        key_factors.append("WR quickness creates separation")
    
    if advantage > 0.5:
        key_factors.append(f"Archetype matchup favors WR (+{advantage:.1f} yards)")
    elif advantage < -0.3:
        key_factors.append(f"Archetype matchup favors DB ({advantage:.1f} yards)")
    
    # Recommendations
    recommendations = []
    if wr_archetype == 'Phantom' and db_archetype in ['Ball Hawk', 'Zone Specialist']:
        recommendations.append("Target sharp-breaking routes to exploit DB's style")
    
    if wr_archetype == 'Track Star' and db_archetype == 'Physical':
        recommendations.append("Avoid press situations; use motion to get clean release")
    
    if advantage > 0.5:
        recommendations.append("High-value matchup; prioritize this route in game plan")
    
    # Map advantage magnitude to numeric confidence (0-1) and label
    abs_adv = abs(advantage)
    if abs_adv > 0.5:
        confidence_score = 0.90
        confidence_label = 'High'
    elif abs_adv > 0.25:
        confidence_score = 0.75
        confidence_label = 'Moderate'
    else:
        confidence_score = 0.55
        confidence_label = 'Low'

    return {
        'expected_advantage_yards': advantage,
        'speed_differential': speed_diff,
        'agility_differential': agility_diff,
        'key_factors': key_factors,
        'recommendations': recommendations,
        'confidence': confidence_score,
        'confidence_label': confidence_label
    }
