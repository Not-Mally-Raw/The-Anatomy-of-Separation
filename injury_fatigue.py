"""
Injury Risk & Fatigue Detection
================================

Biomechanical degradation signals, velocity decay tracking,
and workload monitoring for player health analytics.

Author: Spandan Kewte
Date: 2026-03-01
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from scipy.stats import zscore
from scipy.signal import find_peaks


@dataclass
class FatigueSignal:
    """Fatigue indicator at specific timepoint."""
    timestamp: float
    metric: str
    baseline_value: float
    current_value: float
    degradation_pct: float
    severity: str  # 'Mild', 'Moderate', 'Severe'
    
    @property
    def is_actionable(self) -> bool:
        """Whether signal warrants intervention."""
        return self.degradation_pct > 15.0 and self.severity in ['Moderate', 'Severe']


@dataclass
class InjuryRiskProfile:
    """Comprehensive injury risk assessment."""
    player_id: str
    overall_risk: str  # 'Low', 'Medium', 'High', 'Critical'
    risk_factors: List[str]
    biomechanical_flags: List[str]
    workload_alert: bool
    recommended_actions: List[str]


class VelocityDecayAnalyzer:
    """
    Track velocity degradation over time as fatigue indicator.
    """
    
    def __init__(self, baseline_window: int = 5):
        """
        Parameters
        ----------
        baseline_window : int
            Number of early plays to establish baseline
        """
        self.baseline_window = baseline_window
    
    def compute_baseline(
        self,
        velocities: np.ndarray
    ) -> float:
        """
        Calculate baseline velocity from early plays.
        
        Parameters
        ----------
        velocities : array
            Velocity measurements (chronological)
            
        Returns
        -------
        baseline : float
            Average baseline velocity
        """
        if len(velocities) < self.baseline_window:
            return np.mean(velocities)
        
        return np.mean(velocities[:self.baseline_window])
    
    def detect_decay(
        self,
        velocities: np.ndarray,
        snap_numbers_or_history,
        threshold: float = 0.10
    ):
        """
        Detect velocity decay pattern.

        Backwards-compatible behavior:
        - If second argument is an array of snap numbers -> returns dict (modern API)
        - If second argument is a list/sequence of historical velocity arrays -> returns (decay_pct, flagged) (legacy tests expect this)
        """
        # Legacy call: (current_velocities, historical_velocities, threshold=0.10)
        if isinstance(snap_numbers_or_history, (list, tuple)) and len(snap_numbers_or_history) > 0 and isinstance(snap_numbers_or_history[0], (list, np.ndarray)):
            historical = snap_numbers_or_history
            # Baseline from historical series (mean of means)
            baseline = float(np.mean([np.mean(h) for h in historical]))
            current_avg = float(np.mean(velocities))
            decay_pct = (baseline - current_avg) / baseline if baseline > 0 else 0.0
            is_flagged = decay_pct >= float(threshold)
            return float(decay_pct), bool(is_flagged)
        
        # Modern signature: (velocities, snap_numbers)
        snap_numbers = snap_numbers_or_history
        baseline = self.compute_baseline(velocities)
        # Recent velocities (last 20%)
        recent_count = max(1, len(velocities) // 5)
        recent_vels = velocities[-recent_count:]
        current_avg = np.mean(recent_vels)
        # Decay percentage
        decay_pct = ((baseline - current_avg) / baseline) * 100 if baseline > 0 else 0.0
        # Linear decay rate
        if len(velocities) > 3:
            decay_rate = np.polyfit(snap_numbers, velocities, 1)[0]
        else:
            decay_rate = 0.0
        return {
            'baseline_velocity': baseline,
            'current_velocity': current_avg,
            'decay_percentage': decay_pct,
            'decay_rate_per_snap': decay_rate,
            'severity': self._classify_severity(decay_pct)
        }
    
    @staticmethod
    def _classify_severity(decay_pct: float) -> str:
        """Classify decay severity."""
        if decay_pct > 20:
            return 'Severe'
        elif decay_pct > 10:
            return 'Moderate'
        elif decay_pct > 5:
            return 'Mild'
        else:
            return 'Normal'


class BiomechanicalFlagDetector:
    """
    Detect abnormal biomechanics that may indicate injury risk.
    """
    
    # Threshold multipliers for anomaly detection
    JERK_SPIKE_THRESHOLD = 2.5  # Std devs above mean
    ASYMMETRY_THRESHOLD = 0.20  # 20% left-right difference
    STRIDE_IRREGULARITY_THRESHOLD = 0.15
    
    @staticmethod
    def detect_jerk_spikes(
        jerk_values: np.ndarray,
        timestamps: np.ndarray
    ) -> List[Dict]:
        """Identify sudden jerk spikes (potential injury risk)."""
        z_scores = zscore(jerk_values)
        spike_indices, properties = find_peaks(z_scores, height=BiomechanicalFlagDetector.JERK_SPIKE_THRESHOLD)
        spikes = []
        for idx in spike_indices:
            spikes.append({
                'timestamp': float(timestamps[idx]),
                'jerk_value': float(jerk_values[idx]),
                'z_score': float(z_scores[idx]),
                'severity': 'High' if z_scores[idx] > 3.5 else 'Moderate'
            })
        return spikes

    @staticmethod
    def detect_anomalies(
        jerks: np.ndarray,
        decelerations: np.ndarray,
        jerk_threshold: float = 15.0,
        decel_threshold: float = -8.0
    ) -> List[Dict[str, Any]]:
        """Compatibility method used by validation tests.

        Returns a list of anomaly records combining jerk spikes and extreme
        decelerations.
        """
        anomalies: List[Dict[str, Any]] = []
        # Jerk spikes
        try:
            spikes = BiomechanicalFlagDetector.detect_jerk_spikes(jerks, np.arange(len(jerks)))
            for s in spikes:
                if s['jerk_value'] >= jerk_threshold or s['z_score'] >= (jerk_threshold / 6.0):
                    anomalies.append({'type': 'jerk_spike', **s})
        except Exception:
            pass
        # Extreme decelerations
        decel_idxs = np.where(decelerations <= decel_threshold)[0]
        for idx in decel_idxs:
            anomalies.append({
                'type': 'extreme_decel',
                'index': int(idx),
                'value': float(decelerations[idx])
            })
        return anomalies
    
    @staticmethod
    def detect_movement_asymmetry(
        left_forces: np.ndarray,
        right_forces: np.ndarray
    ) -> Dict[str, Any]:
        """
        Detect left-right asymmetry (injury compensation).
        
        Parameters
        ----------
        left_forces : array
            Left limb force measurements
        right_forces : array
            Right limb force measurements
            
        Returns
        -------
        asymmetry : dict
            asymmetry_ratio, flag, interpretation
        """
        left_avg = np.mean(left_forces)
        right_avg = np.mean(right_forces)
        
        # Asymmetry ratio
        asymmetry_ratio = abs(left_avg - right_avg) / max(left_avg, right_avg)
        
        flagged = asymmetry_ratio > BiomechanicalFlagDetector.ASYMMETRY_THRESHOLD
        
        interpretation = 'Normal' if not flagged else 'Possible compensation pattern'
        
        return {
            'asymmetry_ratio': asymmetry_ratio,
            'flagged': flagged,
            'interpretation': interpretation,
            'dominant_side': 'Left' if left_avg > right_avg else 'Right'
        }
    
    @staticmethod
    def detect_stride_irregularity(
        stride_lengths: np.ndarray
    ) -> Dict[str, Any]:
        """
        Detect irregular stride patterns.
        
        Parameters
        ----------
        stride_lengths : array
            Stride length measurements
            
        Returns
        -------
        irregularity : dict
            cv, flagged, interpretation
        """
        # Coefficient of variation
        cv = np.std(stride_lengths) / np.mean(stride_lengths)
        
        flagged = cv > BiomechanicalFlagDetector.STRIDE_IRREGULARITY_THRESHOLD
        
        interpretation = 'Irregular gait pattern; possible pain avoidance' if flagged else 'Normal stride consistency'
        
        return {
            'coefficient_of_variation': cv,
            'flagged': flagged,
            'interpretation': interpretation
        }


class WorkloadMonitor:
    """
    Track cumulative workload and acute/chronic ratios.
    """
    
    def __init__(self):
        self.daily_loads: List[float] = []
        self.dates: List[str] = []
    
    def add_session(
        self,
        date: str,
        workload: float
    ):
        """
        Log training/game session.
        
        Parameters
        ----------
        date : str
            Session date
        workload : float
            Arbitrary workload units (e.g., distance * intensity)
        """
        self.dates.append(date)
        self.daily_loads.append(workload)
    
    def compute_acwr(
        self,
        acute_window: int = 7,
        chronic_window: int = 28
    ) -> Tuple[float, bool]:
        """
        Calculate Acute:Chronic Workload Ratio.
        
        ACWR > 1.5 associated with injury risk.
        
        Parameters
        ----------
        acute_window : int
            Recent days (default 7)
        chronic_window : int
            Long-term baseline (default 28)
            
        Returns
        -------
        acwr : float
            Acute workload / Chronic workload
        alert : bool
            True if ACWR > 1.5 (injury risk)
        """
        if len(self.daily_loads) < chronic_window:
            return 1.0, False  # Insufficient data
        
        acute = np.mean(self.daily_loads[-acute_window:])
        chronic = np.mean(self.daily_loads[-chronic_window:])
        
        if chronic == 0:
            return 1.0, False
        
        acwr = acute / chronic
        alert = acwr > 1.5  # Flag if exceeds injury risk threshold
        return acwr, alert
    
    def detect_spike(
        self,
        threshold: float = 1.5
    ) -> bool:
        """
        Check if ACWR exceeds injury risk threshold.
        
        Parameters
        ----------
        threshold : float
            Risk threshold (default 1.5)
            
        Returns
        -------
        spike_detected : bool
        """
        acwr, alert = self.compute_acwr()
        return acwr > threshold
    
    def recommend_load_adjustment(self) -> str:
        """
        Recommend workload modification.
        
        Returns
        -------
        recommendation : str
        """
        acwr, alert = self.compute_acwr()
        
        if acwr > 1.8:
            return 'Critical: Reduce training volume by 30-40%'
        elif acwr > 1.5:
            return 'Moderate risk: Reduce volume by 15-20%'
        elif acwr < 0.8:
            return 'Can increase training load safely'
        else:
            return 'Maintain current load'


class InjuryRiskAssessor:
    """
    Comprehensive injury risk assessment combining multiple factors.
    """
    
    def __init__(
        self,
        velocity_analyzer: VelocityDecayAnalyzer,
        biomech_detector: BiomechanicalFlagDetector,
        workload_monitor: WorkloadMonitor
    ):
        self.velocity_analyzer = velocity_analyzer
        self.biomech_detector = biomech_detector
        self.workload_monitor = workload_monitor
    
    def assess_risk(
        self,
        player_id: str,
        velocities: np.ndarray,
        snap_numbers: np.ndarray,
        jerk_values: np.ndarray,
        timestamps: np.ndarray
    ) -> InjuryRiskProfile:
        """
        Generate comprehensive risk profile.
        
        Parameters
        ----------
        player_id : str
            Player identifier
        velocities : array
            Velocity time series
        snap_numbers : array
            Snap counts
        jerk_values : array
            Jerk measurements
        timestamps : array
            Timestamps
            
        Returns
        -------
        profile : InjuryRiskProfile
        """
        risk_factors = []
        biomech_flags = []
        recommendations = []
        
        # Velocity decay
        decay_analysis = self.velocity_analyzer.detect_decay(velocities, snap_numbers)
        if decay_analysis['severity'] in ['Moderate', 'Severe']:
            risk_factors.append(f"Velocity decay: {decay_analysis['decay_percentage']:.1f}%")
            recommendations.append('Monitor for fatigue; consider rest interval')
        
        # Jerk spikes
        jerk_spikes = self.biomech_detector.detect_jerk_spikes(jerk_values, timestamps)
        if len(jerk_spikes) > 2:
            biomech_flags.append(f"{len(jerk_spikes)} abnormal jerk spikes detected")
            recommendations.append('Biomechanical assessment recommended')
        
        # Workload
        acwr, alert = self.workload_monitor.compute_acwr()
        workload_alert = acwr > 1.5
        if workload_alert:
            risk_factors.append(f"ACWR elevated: {acwr:.2f}")
            recommendations.append(self.workload_monitor.recommend_load_adjustment())
        
        # Overall risk classification
        risk_score = len(risk_factors) + len(biomech_flags)
        
        if risk_score >= 4:
            overall_risk = 'Critical'
        elif risk_score >= 2:
            overall_risk = 'High'
        elif risk_score == 1:
            overall_risk = 'Medium'
        else:
            overall_risk = 'Low'
        
        return InjuryRiskProfile(
            player_id=player_id,
            overall_risk=overall_risk,
            risk_factors=risk_factors,
            biomechanical_flags=biomech_flags,
            workload_alert=workload_alert,
            recommended_actions=recommendations
        )


def monitor_player_health(
    player_id: str,
    tracking_data: pd.DataFrame,
    workload_history: List[float]
) -> Dict[str, Any]:
    """
    Main pipeline: Comprehensive health monitoring.
    
    Parameters
    ----------
    player_id : str
        Player identifier
    tracking_data : DataFrame
        Tracking data with velocity, jerk, timestamps
    workload_history : list
        Recent workload values
        
    Returns
    -------
    health_report : dict
        risk_profile, fatigue_signals, recommendations
    """
    # Extract time series
    velocities = tracking_data['velocity'].values
    snap_numbers = np.arange(len(velocities))
    jerk_values = tracking_data.get('jerk', np.zeros(len(velocities))).values
    timestamps = tracking_data.get('timestamp', np.arange(len(velocities))).values
    
    # Initialize components
    velocity_analyzer = VelocityDecayAnalyzer()
    biomech_detector = BiomechanicalFlagDetector()
    workload_monitor = WorkloadMonitor()
    
    # Load workload history
    for i, load in enumerate(workload_history):
        workload_monitor.add_session(f"Day-{i}", load)
    
    # Assess risk
    assessor = InjuryRiskAssessor(velocity_analyzer, biomech_detector, workload_monitor)
    risk_profile = assessor.assess_risk(
        player_id,
        velocities,
        snap_numbers,
        jerk_values,
        timestamps
    )
    
    # Velocity decay details
    decay_analysis = velocity_analyzer.detect_decay(velocities, snap_numbers)
    
    # Jerk spikes
    jerk_spikes = biomech_detector.detect_jerk_spikes(jerk_values, timestamps)
    
    # Fatigue signals
    fatigue_signals = []
    if decay_analysis['decay_percentage'] > 5:
        signal = FatigueSignal(
            timestamp=timestamps[-1],
            metric='velocity',
            baseline_value=decay_analysis['baseline_velocity'],
            current_value=decay_analysis['current_velocity'],
            degradation_pct=decay_analysis['decay_percentage'],
            severity=decay_analysis['severity']
        )
        fatigue_signals.append(signal)
    
    # ACWR
    acwr, acwr_alert = workload_monitor.compute_acwr()
    
    return {
        'player_id': player_id,
        'risk_profile': {
            'overall_risk': risk_profile.overall_risk,
            'risk_factors': risk_profile.risk_factors,
            'biomechanical_flags': risk_profile.biomechanical_flags,
            'workload_alert': risk_profile.workload_alert,
            'recommendations': risk_profile.recommended_actions
        },
        'velocity_decay': {
            'baseline': decay_analysis['baseline_velocity'],
            'current': decay_analysis['current_velocity'],
            'decay_pct': decay_analysis['decay_percentage'],
            'severity': decay_analysis['severity']
        },
        'biomechanics': {
            'jerk_spike_count': len(jerk_spikes),
            'spikes': jerk_spikes[:3]  # Top 3
        },
        'workload': {
            'acwr': acwr,
            'alert': acwr_alert,
            'recommendation': workload_monitor.recommend_load_adjustment()
        },
        'fatigue_signals': [
            {
                'metric': s.metric,
                'degradation_pct': s.degradation_pct,
                'severity': s.severity,
                'actionable': s.is_actionable
            }
            for s in fatigue_signals
        ]
    }
