"""
Coaching Outputs & Game Planning Tools
=======================================

Translate analytics into actionable game-day recommendations,
route adjustments, and film study integration.

Author: Spandan Kewte
Date: 2026-03-01
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class RouteRecommendation:
    """Single route adjustment recommendation."""
    route_concept: str
    situation: str  # e.g., "3rd & 5-7, Cover 3"
    target_defender: str
    expected_separation: float
    success_probability: float
    reasoning: str
    priority: str  # 'High', 'Medium', 'Low'


@dataclass
class DefensiveKey:
    """Pre-snap read for QB."""
    indicator: str  # Visual cue
    coverage_shell: str  # Likely coverage
    hot_route: str  # Adjustment
    confidence: float


class GamePlanGenerator:
    """
    Generate matchup-specific game plan with route recommendations.
    """
    
    def __init__(self, historical_data: pd.DataFrame):
        """
        Parameters
        ----------
        historical_data : DataFrame
            Past plays with outcomes
        """
        self.data = historical_data
        self.success_rates = self._compute_success_rates()
    
    def _compute_success_rates(self) -> Dict[str, float]:
        """
        Calculate success rate by situation/route combo.
        
        Returns
        -------
        rates : dict
            {(situation, route): success_rate}
        """
        rates = {}
        
        if 'situation' in self.data.columns and 'route_concept' in self.data.columns:
            grouped = self.data.groupby(['situation', 'route_concept'])
            
            for (situation, route), group in grouped:
                if 'completion' in group.columns:
                    success_rate = group['completion'].mean()
                    rates[(situation, route)] = success_rate
        
        return rates
    
    def recommend_routes(
        self,
        situation: str,
        coverage_shell: str,
        wr_archetype: str,
        db_archetype: str,
        top_n: int = 5
    ) -> List[RouteRecommendation]:
        """Recommend best routes for given situation/matchup.

        (Primary implementation - kept for callers that use plural form.)
        """
        # Route concepts by archetype
        archetype_routes = {
            'Phantom': ['Slant', 'Out', 'Dig', 'Comeback', 'Corner'],
            'Track Star': ['Go', 'Post', 'Wheel', 'Seam', 'Streak'],
            'Technician': ['Curl', 'Out', 'Slant', 'Dig', 'Cross'],
            'Possession': ['Hitch', 'Curl', 'Out', 'Flat', 'Screen']
        }
        
        # Coverage-specific routes
        coverage_routes = {
            'Cover 3': ['Corner', 'Dig', 'Seam'],
            'Cover 2': ['Seam', 'Post', 'Corner'],
            'Cover 1': ['Slant', 'Out', 'Go'],
            'Cover 0': ['Slant', 'Hitch', 'Quick Out']
        }
        
        # Combine archetype + coverage routes
        candidate_routes = set(archetype_routes.get(wr_archetype, [])) | set(coverage_routes.get(coverage_shell, []))
        
        recommendations = []
        
        for route in candidate_routes:
            # Lookup historical success rate
            key = (situation, route)
            success_prob = self.success_rates.get(key, 0.50)  # Default 50%
            
            # Adjust for matchup (simplified)
            if wr_archetype == 'Phantom' and route in ['Slant', 'Out', 'Dig']:
                success_prob *= 1.15
            if wr_archetype == 'Track Star' and route in ['Go', 'Post', 'Seam']:
                success_prob *= 1.12
            
            # Expected separation (mock)
            expected_sep = np.random.normal(2.0, 0.5)  # Placeholder
            
            # Reasoning
            reasoning = f"{route} exploits {coverage_shell} hole; {wr_archetype} strength"
            
            # Priority
            if success_prob > 0.65:
                priority = 'High'
            elif success_prob > 0.50:
                priority = 'Medium'
            else:
                priority = 'Low'
            
            rec = RouteRecommendation(
                route_concept=route,
                situation=f"{situation} vs {coverage_shell}",
                target_defender=db_archetype,
                expected_separation=expected_sep,
                success_probability=success_prob,
                reasoning=reasoning,
                priority=priority
            )
            recommendations.append(rec)
        
        # Sort by success probability
        recommendations.sort(key=lambda x: x.success_probability, reverse=True)
        
        return recommendations[:top_n]

    # --- Backwards-compatible single-route API expected by tests ---
    def recommend_route(self, game_situation: Dict[str, int], wr_archetype: str, db_archetype: str) -> RouteRecommendation:
        """Return top route recommendation for a structured game situation dict.

        Example `game_situation`: {"down": 3, "distance": 7}
        """
        down = game_situation.get('down', 1)
        distance = game_situation.get('distance', 10)
        situation_str = f"{down}rd & {distance}" if down == 3 else f"{down}nd & {distance}" if down == 2 else f"{down}st & {distance}"
        recs = self.recommend_routes(situation=situation_str, coverage_shell='Unknown', wr_archetype=wr_archetype, db_archetype=db_archetype, top_n=1)
        return recs[0] if recs else RouteRecommendation(route_concept='N/A', situation=situation_str, target_defender=db_archetype, expected_separation=0.0, success_probability=0.0, reasoning='No data', priority='Low')


class PreSnapReadGenerator:
    """
    Generate defensive keys for QB pre-snap reads.
    """
    
    COVERAGE_INDICATORS = {
        'Cover 3': [
            DefensiveKey(
                indicator='3-deep, 4-under shell',
                coverage_shell='Cover 3',
                hot_route='Corner or Dig',
                confidence=0.85
            ),
            DefensiveKey(
                indicator='CB aligned 7-8 yards off',
                coverage_shell='Cover 3',
                hot_route='Hitch or Quick Out',
                confidence=0.75
            )
        ],
        'Cover 2': [
            DefensiveKey(
                indicator='2 safeties high, CBs at 5 yards',
                coverage_shell='Cover 2',
                hot_route='Seam or Post',
                confidence=0.90
            )
        ],
        'Cover 1': [
            DefensiveKey(
                indicator='Single-high safety, CBs press',
                coverage_shell='Cover 1',
                hot_route='Slant or Go',
                confidence=0.80
            )
        ],
        'Cover 0': [
            DefensiveKey(
                indicator='No deep safety, all man',
                coverage_shell='Cover 0',
                hot_route='Quick Slant or Hot route',
                confidence=0.95
            )
        ]
    }
    
    @staticmethod
    def get_keys_for_coverage(coverage: str) -> List[DefensiveKey]:
        """
        Return pre-snap keys for coverage shell.
        
        Parameters
        ----------
        coverage : str
            Coverage name
            
        Returns
        -------
        keys : list of DefensiveKey
        """
        return PreSnapReadGenerator.COVERAGE_INDICATORS.get(coverage, [])
    
    @staticmethod
    def generate_progression_tree(
        primary_coverage: str,
        secondary_coverage: str
    ) -> Dict[str, Any]:
        """Build decision tree for QB reads."""
        primary_keys = PreSnapReadGenerator.get_keys_for_coverage(primary_coverage)
        secondary_keys = PreSnapReadGenerator.get_keys_for_coverage(secondary_coverage)
        
        tree = {
            'primary_read': {
                'coverage': primary_coverage,
                'indicators': [k.indicator for k in primary_keys],
                'hot_routes': [k.hot_route for k in primary_keys]
            },
            'secondary_read': {
                'coverage': secondary_coverage,
                'indicators': [k.indicator for k in secondary_keys],
                'hot_routes': [k.hot_route for k in secondary_keys]
            },
            'decision_logic': f"If {primary_keys[0].indicator if primary_keys else 'default'}, expect {primary_coverage}; else check for {secondary_coverage}"
        }
        
        return tree

    # --- Backwards-compatible alias used by tests ---
    @staticmethod
    def generate_read_tree(coverage_shell: str, primary_target: str, leverage_index: float = 0.5) -> List[str]:
        """Return simple read progression list (legacy function name)."""
        keys = PreSnapReadGenerator.get_keys_for_coverage(coverage_shell)
        progression = [k.hot_route for k in keys] if keys else ['Check Secondary']
        return progression


class FilmStudyIntegration:
    """
    Integrate analytics with film study tags and notes.
    """
    
    def __init__(self):
        self.play_tags: Dict[str, List[str]] = defaultdict(list)
        self.coach_notes: Dict[str, str] = {}
    
    def tag_play(
        self,
        play_id: str,
        tags: List[str]
    ):
        """
        Add tags to play for film study.
        
        Parameters
        ----------
        play_id : str
            Play identifier
        tags : list of str
            Tags like 'Phantom-Separation', 'Coverage-Bust', etc.
        """
        self.play_tags[play_id].extend(tags)
    
    def add_coach_note(
        self,
        play_id: str,
        note: str
    ):
        """
        Add coaching note to play.
        
        Parameters
        ----------
        play_id : str
            Play identifier
        note : str
            Coach's comment
        """
        self.coach_notes[play_id] = note
    
    def generate_film_cutup(
        self,
        tag_filter: str,
        play_data: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Filter plays by tag for film cutup.
        
        Parameters
        ----------
        tag_filter : str
            Tag to filter on
        play_data : DataFrame
            Full play data
            
        Returns
        -------
        cutup : DataFrame
            Filtered plays with tags and notes
        """
        matching_plays = [
            play_id for play_id, tags in self.play_tags.items()
            if tag_filter in tags
        ]
        
        # Support both 'play_id' and legacy 'playId' column names
        if 'play_id' in play_data.columns:
            id_col = 'play_id'
        elif 'playId' in play_data.columns:
            id_col = 'playId'
        else:
            id_col = None
        
        if id_col is None:
            return pd.DataFrame()
        
        cutup = play_data[play_data[id_col].astype(str).isin([str(p) for p in matching_plays])].copy()
        
        # Add tags and notes columns
        cutup['tags'] = cutup[id_col].astype(str).apply(lambda x: self.play_tags.get(x, []))
        cutup['coach_note'] = cutup[id_col].astype(str).apply(lambda x: self.coach_notes.get(x, ''))
        
        return cutup


class PerformanceTracker:
    """
    Track player performance over time to identify trends.
    """
    
    def __init__(self, player_id: str):
        self.player_id = player_id
        self.weekly_stats: List[Dict] = []
    
    def add_weekly_stats(
        self,
        week: int,
        stats: Dict[str, float]
    ):
        """
        Log weekly statistics.
        
        Parameters
        ----------
        week : int
            Week number
        stats : dict
            {metric: value}
        """
        self.weekly_stats.append({
            'week': week,
            **stats
        })
    
    def detect_trend(
        self,
        metric: str,
        window: int = 4
    ) -> str:
        """
        Detect trend in metric over recent weeks.
        
        Parameters
        ----------
        metric : str
            Metric name
        window : int
            Number of weeks to analyze
            
        Returns
        -------
        trend : str
            'Improving', 'Declining', 'Stable'
        """
        if len(self.weekly_stats) < window:
            return 'Insufficient Data'
        
        recent_stats = self.weekly_stats[-window:]
        values = [s.get(metric, 0) for s in recent_stats]
        
        # Linear regression slope
        x = np.arange(len(values))
        slope = np.polyfit(x, values, 1)[0]
        
        if slope > 0.1:
            return 'Improving'
        elif slope < -0.1:
            return 'Declining'
        else:
            return 'Stable'
    
    def generate_performance_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive performance summary.
        
        Returns
        -------
        report : dict
            trends, highlights, concerns
        """
        if not self.weekly_stats:
            return {'status': 'No data'}
        
        recent_week = self.weekly_stats[-1]
        
        # Analyze key metrics
        metrics = ['avg_separation', 'success_rate', 'targets']
        trends = {m: self.detect_trend(m) for m in metrics}
        
        highlights = []
        concerns = []
        
        for metric, trend in trends.items():
            if trend == 'Improving':
                highlights.append(f"{metric} trending up")
            elif trend == 'Declining':
                concerns.append(f"{metric} trending down")
        
        return {
            'player_id': self.player_id,
            'latest_week': recent_week['week'],
            'trends': trends,
            'highlights': highlights,
            'concerns': concerns,
            'weekly_data': self.weekly_stats[-4:]  # Last 4 weeks
        }


def generate_game_plan_package(
    opponent_data: pd.DataFrame,
    wr_archetype: str,
    db_archetype: str,
    coverage_tendencies: Dict[str, float]
) -> Dict[str, Any]:
    """
    Main pipeline: Generate complete game plan package.
    
    Parameters
    ----------
    opponent_data : DataFrame
        Opponent historical plays
    wr_archetype : str
        WR archetype
    db_archetype : str
        Target DB archetype
    coverage_tendencies : dict
        {coverage: frequency}
        
    Returns
    -------
    game_plan : dict
        route_recs, pre_snap_keys, film_tags, performance_notes
    """
    # Route recommendations
    planner = GamePlanGenerator(opponent_data)
    
    most_common_coverage = max(coverage_tendencies.items(), key=lambda x: x[1])[0]
    
    route_recs = planner.recommend_routes(
        situation='3rd & 5-7',
        coverage_shell=most_common_coverage,
        wr_archetype=wr_archetype,
        db_archetype=db_archetype,
        top_n=5
    )
    
    # Pre-snap keys
    second_most_common = sorted(coverage_tendencies.items(), key=lambda x: x[1], reverse=True)[1][0]
    
    progression_tree = PreSnapReadGenerator.generate_progression_tree(
        most_common_coverage,
        second_most_common
    )
    
    # Film study tags
    film_integration = FilmStudyIntegration()
    
    # Auto-tag high-value plays
    if 'play_id' in opponent_data.columns and 'success' in opponent_data.columns:
        high_value_plays = opponent_data[opponent_data['success'] == 1]['play_id'].tolist()
        for play_id in high_value_plays[:10]:  # Top 10
            film_integration.tag_play(play_id, ['High-Value', wr_archetype])
    
    return {
        'route_recommendations': [
            {
                'route': r.route_concept,
                'success_prob': r.success_probability,
                'priority': r.priority,
                'reasoning': r.reasoning
            }
            for r in route_recs
        ],
        'pre_snap_reads': progression_tree,
        'coverage_tendencies': coverage_tendencies,
        'film_tags': dict(film_integration.play_tags),
        'game_plan_summary': f"Target {most_common_coverage} with {route_recs[0].route_concept} routes. {wr_archetype} has advantage."
    }
