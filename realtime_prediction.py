"""
Real-Time Route Outcome Prediction
===================================

Live probability models and optimal throw-timing recommendations
for in-game decision support.

Author: Spandan Kewte
Date: 2026-03-01
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from scipy.stats import norm
from scipy.optimize import minimize_scalar


@dataclass
class RouteState:
    """Snapshot of route execution at frame t."""
    frame_id: int
    time_since_snap: float
    separation: float
    separation_velocity: float  # Rate of change
    wr_speed: float
    db_speed: float
    vector_mismatch: float
    lean_efficiency: float
    route_depth: float
    
    @property
    def separation_trend(self) -> str:
        """Classify whether separation is opening or closing."""
        if self.separation_velocity > 0.5:
            return 'Opening'
        elif self.separation_velocity < -0.5:
            return 'Closing'
        else:
            return 'Stable'


def build_route_states_from_play(play_tracking: pd.DataFrame, wr_id: int, db_id: int) -> List[RouteState]:
    """
    Build a temporal sequence of RouteState instances from BDB tracking frames.
    
    Args:
        play_tracking: DataFrame containing frames for a single play
        wr_id: NFL ID of the receiver
        db_id: NFL ID of the primary coverage defender
        
    Returns:
        List of RouteState objects ordered by frame.
    """
    states = []
    
    # Handle both nflId and nfl_id
    id_col = 'nfl_id' if 'nfl_id' in play_tracking.columns else 'nflId'
    frame_col = 'frame_id' if 'frame_id' in play_tracking.columns else 'frameId'
    
    frames = play_tracking[frame_col].unique()
    frames.sort()
    
    wr_data = play_tracking[play_tracking[id_col] == wr_id].set_index(frame_col)
    db_data = play_tracking[play_tracking[id_col] == db_id].set_index(frame_col)
    
    # BDB 2026 data lacks event col. Snap is usually first frame.
    snap_frame = frames[0]
    
    prev_sep = None
    
    for frame in frames:
        if frame not in wr_data.index or frame not in db_data.index:
            continue
            
        wr = wr_data.loc[frame]
        db = db_data.loc[frame]
        
        # Computable from (x, y, s, a, dir)
        sep = np.hypot(wr['x'] - db['x'], wr['y'] - db['y'])
        sep_vel = (sep - prev_sep) / 0.1 if prev_sep is not None else 0.0
        prev_sep = sep
        
        # Directions
        wr_dir_rad = np.radians(wr.get('dir', 0))
        db_dir_rad = np.radians(db.get('dir', 0))
        alignment = np.cos(wr_dir_rad) * np.cos(db_dir_rad) + np.sin(wr_dir_rad) * np.sin(db_dir_rad)
        vector_mismatch = 1.0 - alignment
        
        state = RouteState(
            frame_id=frame,
            time_since_snap=(frame - snap_frame) * 0.1,
            separation=float(sep),
            separation_velocity=float(sep_vel),
            wr_speed=float(wr.get('s', 0.0)),
            db_speed=float(db.get('s', 0.0)),
            vector_mismatch=float(vector_mismatch),
            lean_efficiency=1.0, # Placeholder, needs PhysicsFeatureEngine
            route_depth=float(wr['x'] - wr_data.loc[snap_frame]['x']) if snap_frame in wr_data.index else 0.0
        )
        states.append(state)
        
    return states



class LiveProbabilityModel:
    """
    Estimates P(Completion | route state at frame t) in real-time.
    """
    
    # Baseline logistic regression coefficients (trained offline)
    COEF_SEPARATION = 0.45
    COEF_SEP_VELOCITY = 0.28
    COEF_VECTOR_MISMATCH = 0.35
    COEF_LEAN_EFFICIENCY = 0.22
    COEF_WR_SPEED = 0.15
    COEF_DEPTH = -0.08  # Penalty for deep routes
    INTERCEPT = -1.2
    
    def __init__(self, calibration_offset: float = 0.0):
        """
        Parameters
        ----------
        calibration_offset : float
            Post-hoc adjustment to ensure calibration
        """
        self.calibration_offset = calibration_offset
        self.prediction_history: List[float] = []
    
    def predict_completion_probability(self, state: RouteState) -> float:
        """
        Compute live completion probability at current frame.
        """
        # Logistic regression
        logit = (
            self.INTERCEPT +
            self.COEF_SEPARATION * state.separation +
            self.COEF_SEP_VELOCITY * state.separation_velocity +
            self.COEF_VECTOR_MISMATCH * state.vector_mismatch +
            self.COEF_LEAN_EFFICIENCY * state.lean_efficiency +
            self.COEF_WR_SPEED * state.wr_speed +
            self.COEF_DEPTH * state.route_depth
        )
        
        prob = 1.0 / (1.0 + np.exp(-logit))
        
        # Apply calibration
        prob = np.clip(prob + self.calibration_offset, 0.01, 0.99)
        
        self.prediction_history.append(prob)
        return prob

    # --- Compatibility wrapper (legacy API expected by validation tests) ---
    def compute_success_probability(self, state: RouteState, help_count: int = 0) -> float:
        """Backward-compatible wrapper for `predict_completion_probability`.

        Signature kept for older unit tests and external callers.
        """
        return self.predict_completion_probability(state)
    
    def predict_interception_risk(self, state: RouteState, help_count: int) -> float:
        """
        Estimate P(Interception) given help defenders.
        
        Parameters
        ----------
        state : RouteState
            Route state
        help_count : int
            Number of help defenders near route
            
        Returns
        -------
        int_prob : float
            P(INT) ∈ [0, 1]
        """
        base_risk = 0.02  # League average ~2%
        
        # Risk factors
        if state.separation < 1.0:
            base_risk *= 2.0
        
        if state.separation_trend == 'Closing':
            base_risk *= 1.5
        
        if help_count >= 2:
            base_risk *= 1.8
        
        return min(base_risk, 0.25)
    
    def expected_epa(
        self,
        state: RouteState,
        route_depth: float,
        help_count: int
    ) -> float:
        """
        Calculate expected EPA of throwing at current frame.
        
        Parameters
        ----------
        state : RouteState
            Current state
        route_depth : float
            Air yards if thrown now
        help_count : int
            Help defenders present
            
        Returns
        -------
        epa : float
            Expected Points Added
        """
        p_complete = self.predict_completion_probability(state)
        p_int = self.predict_interception_risk(state, help_count)
        p_incomplete = 1.0 - p_complete - p_int
        
        # EPA outcomes (league averages)
        epa_complete = 0.5 + 0.05 * route_depth  # Yards + bonus
        epa_incomplete = -0.3
        epa_int = -3.5
        
        expected = (
            p_complete * epa_complete +
            p_incomplete * epa_incomplete +
            p_int * epa_int
        )
        
        return expected


class OptimalTimingFinder:
    """
    Determines the best frame to release the pass for maximum EPA.
    """
    
    def __init__(self, probability_model: LiveProbabilityModel):
        self.model = probability_model
    
    def find_optimal_release_frame(
        self,
        route_states: List[RouteState],
        help_count_series: List[int]
    ) -> Tuple[int, float, Dict]:
        """
        Search for frame with maximum expected EPA.
        """
        if not route_states:
            return 0, 0.0, {}
        
        epa_curve = []
        prob_curve = []
        
        for state, help_count in zip(route_states, help_count_series):
            epa = self.model.expected_epa(state, state.route_depth, help_count)
            prob = self.model.predict_completion_probability(state)
            
            epa_curve.append(epa)
            prob_curve.append(prob)
        
        optimal_idx = np.argmax(epa_curve)
        optimal_frame = route_states[optimal_idx].frame_id
        max_epa = epa_curve[optimal_idx]
        
        diagnostics = {
            'epa_at_optimal': max_epa,
            'prob_at_optimal': prob_curve[optimal_idx],
            'separation_at_optimal': route_states[optimal_idx].separation,
            'time_at_optimal': route_states[optimal_idx].time_since_snap,
            'epa_curve': epa_curve,
            'prob_curve': prob_curve,
        }
        
        return optimal_frame, max_epa, diagnostics

    # --- Backwards-compatible alias expected by tests ---
    def find_optimal_throw_window(
        self,
        route_states: List[RouteState],
        help_count_series: List[int]
    ) -> Tuple[int, float]:
        """Return (optimal_frame, probability_at_optimal).

        Older callers expect probability as the second return value.
        """
        optimal_frame, max_epa, diagnostics = self.find_optimal_release_frame(route_states, help_count_series)
        prob_at_opt = diagnostics.get('prob_at_optimal', 0.0)
        return optimal_frame, prob_at_opt
    
    def calculate_throw_urgency(
        self,
        current_frame: int,
        optimal_frame: int,
        epa_curve: List[float]
    ) -> str:
        """
        Classify urgency of throw decision.
        
        Returns
        -------
        urgency : str
            'Immediate', 'Ready', 'Wait', 'Abort'
        """
        if current_frame >= optimal_frame:
            # Past optimal window
            if epa_curve[current_frame] < 0:
                return 'Abort'
            else:
                return 'Immediate'
        
        frames_to_optimal = optimal_frame - current_frame
        
        if frames_to_optimal <= 2:
            return 'Ready'
        else:
            return 'Wait'


class UncertaintyQuantifier:
    """
    Provides confidence intervals around probability predictions.
    """
    
    @staticmethod
    def bootstrap_confidence_interval(
        predictions: List[float],
        n_bootstrap: int = 1000,
        confidence: float = 0.90
    ) -> Tuple[float, float]:
        """
        Compute confidence interval via bootstrap resampling.
        """
        if not predictions:
            return 0.0, 1.0
        
        bootstrap_means = []
        for _ in range(n_bootstrap):
            sample = np.random.choice(predictions, size=len(predictions), replace=True)
            bootstrap_means.append(np.mean(sample))
        
        alpha = 1 - confidence
        lower = np.percentile(bootstrap_means, 100 * alpha / 2)
        upper = np.percentile(bootstrap_means, 100 * (1 - alpha / 2))
        
        return lower, upper

    @staticmethod
    def compute_total_uncertainty(epistemic: float, aleatoric: float) -> float:
        """Compatibility helper returning scalar total uncertainty."""
        return float(np.sqrt(epistemic ** 2 + aleatoric ** 2))
    
    @staticmethod
    def prediction_entropy(prob: float) -> float:
        """
        Calculate uncertainty via entropy.
        
        High entropy = uncertain prediction (prob ≈ 0.5)
        Low entropy = confident prediction (prob ≈ 0 or 1)
        
        Returns
        -------
        entropy : float
            Binary entropy in [0, 1]
        """
        prob = np.clip(prob, 1e-10, 1 - 1e-10)
        entropy = -(prob * np.log2(prob) + (1 - prob) * np.log2(1 - prob))
        return entropy


def generate_realtime_recommendation(
    route_states: List[RouteState],
    help_count_series: List[int],
    current_frame: int,
    model: LiveProbabilityModel,
    timing_finder: OptimalTimingFinder
) -> Dict:
    """
    Main pipeline: generate real-time throw recommendation.
    
    Parameters
    ----------
    route_states : list
        Route execution trajectory
    help_count_series : list
        Help coverage at each frame
    current_frame : int
        Current frame index
    model : LiveProbabilityModel
        Trained probability model
    timing_finder : OptimalTimingFinder
        Optimal timing calculator
        
    Returns
    -------
    recommendation : dict
        Contains: action, prob, epa, urgency, confidence_interval
    """
    if current_frame >= len(route_states):
        return {'action': 'ABORT', 'reason': 'Route complete'}
    
    current_state = route_states[current_frame]
    
    # Find optimal frame
    optimal_frame, max_epa, diagnostics = timing_finder.find_optimal_release_frame(
        route_states,
        help_count_series
    )
    
    # Current probabilities
    current_prob = model.predict_completion_probability(current_state)
    current_epa = model.expected_epa(
        current_state,
        current_state.route_depth,
        help_count_series[current_frame]
    )
    
    # Urgency
    urgency = timing_finder.calculate_throw_urgency(
        current_frame,
        optimal_frame,
        diagnostics['epa_curve']
    )
    
    # Uncertainty
    ci_lower, ci_upper = UncertaintyQuantifier.bootstrap_confidence_interval(
        model.prediction_history
    )
    
    entropy = UncertaintyQuantifier.prediction_entropy(current_prob)
    
    return {
        'frame': current_frame,
        'action': urgency,
        'throw_probability': current_prob,
        'expected_epa': current_epa,
        'optimal_frame': optimal_frame,
        'max_epa': max_epa,
        'confidence_interval': (ci_lower, ci_upper),
        'uncertainty_entropy': entropy,
        'diagnostics': diagnostics
    }
