"""
Real-Time Route Outcome Prediction
===================================

Live probability models and optimal throw-timing recommendations
for in-game decision support.

Author: NFL Analytics Research Team
Date: 2026-02-14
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
        
        Parameters
        ----------
        state : RouteState
            Current route execution state
            
        Returns
        -------
        prob : float
            P(Completion) ∈ [0, 1]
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
        
        Parameters
        ----------
        route_states : list of RouteState
            Trajectory of route execution
        help_count_series : list of int
            Help defender count at each frame
            
        Returns
        -------
        optimal_frame : int
            Best frame to throw
        max_epa : float
            Expected EPA at optimal frame
        diagnostics : dict
            Additional metrics for explanation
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
        
        Parameters
        ----------
        predictions : list
            Model predictions on validation set
        n_bootstrap : int
            Number of bootstrap samples
        confidence : float
            Confidence level (e.g., 0.90 for 90% CI)
            
        Returns
        -------
        lower, upper : float
            Confidence interval bounds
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
