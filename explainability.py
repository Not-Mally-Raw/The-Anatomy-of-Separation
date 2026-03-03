"""
Model Explainability & Interpretability
========================================

SHAP values, feature attribution, uncertainty quantification, and
actionable insights for coaches and analysts.

Author: Spandan Kewte
Date: 2026-03-01
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import warnings


@dataclass
class FeatureAttribution:
    """Individual feature's contribution to a prediction."""
    feature_name: str
    value: float
    contribution: float  # SHAP value
    percentile_rank: float  # Where this value ranks (0-100)
    
    @property
    def importance_category(self) -> str:
        """Classify importance level."""
        abs_contrib = abs(self.contribution)
        if abs_contrib > 0.3:
            return 'Critical'
        elif abs_contrib > 0.15:
            return 'Significant'
        elif abs_contrib > 0.05:
            return 'Moderate'
        else:
            return 'Minimal'


class SHAPExplainer:
    """
    Approximates SHAP values for model interpretability.
    
    Uses TreeExplainer-like approach for ensemble models.
    """
    
    def __init__(self, background_data: pd.DataFrame, n_samples: int = 100):
        """
        Parameters
        ----------
        background_data : DataFrame
            Representative sample for baseline expectations
        n_samples : int
            Number of samples for kernel SHAP approximation
        """
        self.background = background_data.sample(min(n_samples, len(background_data)))
        self.feature_names = list(background_data.columns)
        self.baseline_prediction = None
    
    def compute_shap_values(
        self,
        instance: pd.Series,
        predict_fn: Any,
        method: str = 'kernel'
    ) -> Dict[str, float]:
        """
        Calculate SHAP values for a single instance.
        
        Parameters
        ----------
        instance : Series
            Feature vector to explain
        predict_fn : callable
            Model prediction function
        method : str
            'kernel' or 'tree' approximation
            
        Returns
        -------
        shap_values : dict
            {feature_name: shap_value}
        """
        # Baseline prediction (average over background)
        if self.baseline_prediction is None:
            baseline_preds = [predict_fn(self.background.iloc[i]) for i in range(len(self.background))]
            self.baseline_prediction = np.mean(baseline_preds)
        
        # Current instance prediction
        instance_pred = predict_fn(instance)
        
        # Attribution via permutation importance approximation
        shap_values = {}
        
        for feature in self.feature_names:
            # Create perturbed versions
            perturbed_scores = []
            
            for _ in range(20):  # Monte Carlo samples
                perturbed = instance.copy()
                # Replace feature with random background value
                perturbed[feature] = self.background[feature].sample(1).values[0]
                perturbed_pred = predict_fn(perturbed)
                perturbed_scores.append(perturbed_pred)
            
            # SHAP ≈ prediction - average(perturbed predictions)
            shap_value = instance_pred - np.mean(perturbed_scores)
            shap_values[feature] = shap_value
        
        # Normalize to sum to (prediction - baseline)
        total_diff = instance_pred - self.baseline_prediction
        shap_sum = sum(shap_values.values())
        
        if abs(shap_sum) > 1e-6:
            scale_factor = total_diff / shap_sum
            shap_values = {k: v * scale_factor for k, v in shap_values.items()}
        
        return shap_values
    
    def explain_prediction(
        self,
        instance: pd.Series,
        predict_fn: Any,
        feature_distributions: Dict[str, np.ndarray]
    ) -> List[FeatureAttribution]:
        """
        Generate full attribution report.
        
        Parameters
        ----------
        instance : Series
            Instance to explain
        predict_fn : callable
            Model function
        feature_distributions : dict
            {feature: array of values} for percentile calculation
            
        Returns
        -------
        attributions : list of FeatureAttribution
            Sorted by absolute contribution
        """
        shap_values = self.compute_shap_values(instance, predict_fn)
        
        attributions = []
        for feature, contrib in shap_values.items():
            value = instance[feature]
            
            # Calculate percentile rank
            if feature in feature_distributions:
                dist = feature_distributions[feature]
                percentile = (dist < value).mean() * 100
            else:
                percentile = 50.0
            
            attr = FeatureAttribution(
                feature_name=feature,
                value=value,
                contribution=contrib,
                percentile_rank=percentile
            )
            attributions.append(attr)
        
        # Sort by absolute contribution
        attributions.sort(key=lambda x: abs(x.contribution), reverse=True)
        
        return attributions


class UncertaintyDecomposer:
    """
    Decomposes prediction uncertainty into epistemic and aleatoric components.
    """
    
    @staticmethod
    def epistemic_uncertainty(
        predictions: List[float],
        n_bootstrap: int = 50
    ) -> float:
        """Model uncertainty (standard deviation of ensemble predictions)."""
        if len(predictions) < 2:
            return 0.0
        return float(np.std(predictions))
    
    @staticmethod
    def aleatoric_uncertainty(
        probability: float,
        smoothing: float = 0.01
    ) -> float:
        """Data uncertainty via Bernoulli entropy."""
        p = np.clip(probability, smoothing, 1 - smoothing)
        entropy = -p * np.log(p) - (1 - p) * np.log(1 - p)
        return float(entropy)
    
    @staticmethod
    def total_uncertainty(
        probability: float,
        ensemble_predictions: List[float]
    ) -> Dict[str, float]:
        """Return decomposition dict containing epistemic, aleatoric and total."""
        epistemic = UncertaintyDecomposer.epistemic_uncertainty(ensemble_predictions)
        aleatoric = UncertaintyDecomposer.aleatoric_uncertainty(probability)
        total = float(np.sqrt(epistemic**2 + aleatoric**2))
        return {
            'epistemic': epistemic,
            'aleatoric': aleatoric,
            'total': total,
            'reducible_fraction': epistemic / total if total > 0 else 0.0
        }

    @staticmethod
    def decompose_uncertainty(prediction: float, epistemic: float, aleatoric: float) -> Dict[str, float]:
        """Compatibility method expected by validation tests.

        Returns a small decomposition summary with percentages.
        """
        total = float(np.sqrt(epistemic**2 + aleatoric**2))
        if total > 0:
            epistemic_pct = float(epistemic / total)
            aleatoric_pct = float(aleatoric / total)
        else:
            epistemic_pct = 0.0
            aleatoric_pct = 0.0
        return {
            'total': total,
            'epistemic_pct': epistemic_pct,
            'aleatoric_pct': aleatoric_pct
        }


class CounterfactualGenerator:
    """
    Generates 'what-if' scenarios showing how to improve outcomes.
    """
    
    def __init__(self, feature_constraints: Dict[str, Tuple[float, float]]):
        """
        Parameters
        ----------
        feature_constraints : dict
            {feature: (min, max)} for realistic bounds
        """
        self.constraints = feature_constraints
    
    def find_minimal_change(
        self,
        instance: pd.Series,
        predict_fn: Any,
        target_outcome: float = 0.8,
        max_features_changed: int = 3
    ) -> Dict[str, Any]:
        """
        Find smallest change to reach target prediction.
        
        Parameters
        ----------
        instance : Series
            Current feature vector
        predict_fn : callable
            Model function
        target_outcome : float
            Desired probability
        max_features_changed : int
            Complexity limit
            
        Returns
        -------
        counterfactual : dict
            changes, new_prediction, feasibility
        """
        current_pred = predict_fn(instance)
        
        if current_pred >= target_outcome:
            return {
                'changes': {},
                'new_prediction': current_pred,
                'feasibility': 'Already met'
            }
        
        # Greedy search: change most impactful features
        best_changes = {}
        best_pred = current_pred
        
        # Try single-feature changes
        for feature in instance.index:
            if feature not in self.constraints:
                continue
            
            min_val, max_val = self.constraints[feature]
            
            # Try optimal value within bounds
            for test_value in np.linspace(min_val, max_val, 10):
                modified = instance.copy()
                modified[feature] = test_value
                pred = predict_fn(modified)
                
                if pred > best_pred and pred >= target_outcome:
                    best_changes = {feature: test_value}
                    best_pred = pred
                    break
            
            if best_pred >= target_outcome:
                break
        
        # Assess feasibility
        if not best_changes:
            feasibility = 'Infeasible'
        elif len(best_changes) <= max_features_changed:
            feasibility = 'Actionable'
        else:
            feasibility = 'Complex'
        
        return {
            'changes': best_changes,
            'new_prediction': best_pred,
            'feasibility': feasibility,
            'improvement': best_pred - current_pred
        }


class ActionableInsights:
    """
    Translates technical explanations into coaching recommendations.
    """
    
    FEATURE_COACHING_MAP = {
        'separation_at_break': 'Create more separation at the break point',
        'vector_mismatch': 'Sharpen route angle to maximize DB misdirection',
        'lean_efficiency': 'Lower center of mass before cut',
        'entrance_velocity': 'Increase speed into the break',
        'jerk_max': 'More explosive directional change',
        'defender_speed': 'Attack slower defenders',
        'help_coverage_distance': 'Work into open zones',
        'motion_pre_snap': 'Use more pre-snap motion',
    }
    
    @staticmethod
    def generate_coaching_tips(
        attributions: Optional[List[Any]] = None,
        counterfactual: Optional[Dict[str, Any]] = None,
        top_n: int = 3,
        top_features: Optional[List[Dict[str, float]]] = None
    ) -> List[str]:
        """
        Generate actionable coaching recommendations.

        Backwards-compatible: accepts either a list of FeatureAttribution objects,
        a lightweight list of dicts, or the legacy `top_features` kwarg used in tests.
        """
        # Accept legacy `top_features` kwarg
        if top_features is not None and attributions is None:
            attributions = top_features

        tips: List[str] = []
        if attributions is None:
            attributions = []
        
        # Normalize input (dicts -> FeatureAttribution-like)
        normalized = []
        for item in attributions:
            if isinstance(item, FeatureAttribution):
                normalized.append(item)
            elif isinstance(item, dict):
                normalized.append(FeatureAttribution(
                    feature_name=item.get('feature', 'unknown'),
                    value=item.get('value', 0.0),
                    contribution=item.get('contribution', 0.0),
                    percentile_rank=item.get('percentile', 50.0)
                ))
        
        # Focus on negative contributors (areas to improve)
        negative_attrs = [a for a in normalized if a.contribution < -0.05]
        negative_attrs.sort(key=lambda x: x.contribution)
        
        for attr in negative_attrs[:top_n]:
            if attr.feature_name in ActionableInsights.FEATURE_COACHING_MAP:
                tip = ActionableInsights.FEATURE_COACHING_MAP[attr.feature_name]
                tips.append(f"{tip} (currently {attr.percentile_rank:.0f}th percentile)")
        
        # Add counterfactual suggestions if provided
        if counterfactual and counterfactual.get('feasibility') == 'Actionable':
            for feature, value in counterfactual.get('changes', {}).items():
                if feature in ActionableInsights.FEATURE_COACHING_MAP:
                    improvement = counterfactual.get('improvement', 0.0)
                    tip = f"Target {feature} = {value:.2f} to improve success rate by {improvement:.1%}"
                    tips.append(tip)
        
        return tips


def generate_explanation_report(
    instance: pd.Series,
    prediction: float,
    predict_fn: Any,
    background_data: pd.DataFrame,
    feature_distributions: Dict[str, np.ndarray],
    ensemble_predictions: Optional[List[float]] = None
) -> Dict[str, Any]:
    """
    Main pipeline: Generate comprehensive explanation.
    
    Parameters
    ----------
    instance : Series
        Feature vector to explain
    prediction : float
        Model's prediction
    predict_fn : callable
        Model prediction function
    background_data : DataFrame
        Training/background data
    feature_distributions : dict
        Feature value distributions
    ensemble_predictions : list, optional
        Multiple model predictions for uncertainty
        
    Returns
    -------
    report : dict
        Complete explanation with attributions, uncertainty, tips
    """
    # SHAP explanation
    explainer = SHAPExplainer(background_data)
    attributions = explainer.explain_prediction(
        instance,
        predict_fn,
        feature_distributions
    )
    
    # Uncertainty decomposition
    if ensemble_predictions:
        uncertainty = UncertaintyDecomposer.total_uncertainty(
            prediction,
            ensemble_predictions
        )
    else:
        uncertainty = {
            'epistemic': 0.0,
            'aleatoric': UncertaintyDecomposer.aleatoric_uncertainty(prediction),
            'total': UncertaintyDecomposer.aleatoric_uncertainty(prediction)
        }
    
    # Counterfactual analysis
    constraints = {
        feature: (
            feature_distributions[feature].min(),
            feature_distributions[feature].max()
        )
        for feature in instance.index if feature in feature_distributions
    }
    
    cf_gen = CounterfactualGenerator(constraints)
    counterfactual = cf_gen.find_minimal_change(
        instance,
        predict_fn,
        target_outcome=0.80
    )
    
    # Coaching insights
    coaching_tips = ActionableInsights.generate_coaching_tips(
        attributions,
        counterfactual,
        top_n=3
    )
    
    return {
        'prediction': prediction,
        'attributions': attributions,
        'uncertainty': uncertainty,
        'counterfactual': counterfactual,
        'coaching_tips': coaching_tips,
        'top_contributors': [
            {
                'feature': attr.feature_name,
                'value': attr.value,
                'contribution': attr.contribution,
                'importance': attr.importance_category
            }
            for attr in attributions[:5]
        ]
    }
