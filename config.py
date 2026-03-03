"""
NFL Route Prediction System - Configuration Module

Centralized configuration management for production deployment.
Supports environment-specific settings and parameter tuning.

Author: Spandan Kewte
Version: 1.0.0
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import yaml


@dataclass
class DataConfig:
    """Data source and preprocessing configuration."""
    base_dir: Path = Path('/opt/anaconda3/nfl-ieee-paper')
    data_dir: Path = base_dir / 'data' / '114239_nfl_competition_files_published_analytics_final'
    output_dir: Path = base_dir / 'output'
    model_dir: Path = base_dir / 'models'
    
    # Data loading
    tracking_pattern: str = 'train/input_2023_w*.csv'
    supplementary_file: str = 'supplementary_data.csv'
    
    # Preprocessing
    smoothing_window: int = 7
    smoothing_order: int = 3
    max_sequence_length: int = 40
    min_sequence_length: int = 5
    
    # Validation
    train_ratio: float = 0.70
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    
    random_seed: int = 42
    
    def __post_init__(self):
        """Create directories if they don't exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.model_dir.mkdir(parents=True, exist_ok=True)


@dataclass
class PhysicsConfig:
    """Physics-informed feature engineering parameters."""
    
    friction_coefficient: float = 0.65
    gravity: float = 9.81
    
    # Lean efficiency
    lean_efficiency_k: float = 5.0
    
    # Control efficiency limits
    control_efficiency_cap: float = 2.0
    
    # Jerk calculation
    jerk_dt: float = 0.1
    
    # Turning radius
    min_turning_radius: float = 0.5
    max_turning_radius: float = 50.0
    
    # Feature aggregation
    aggregation_functions: List[str] = field(
        default_factory=lambda: ['mean', 'max', 'std', 'min']
    )


@dataclass
class ModelConfig:
    """Neural network and ensemble model configuration."""
    
    # Device
    device: str = 'cuda'  # 'cuda' or 'cpu'
    
    # Transformer architecture
    d_model: int = 128
    nhead: int = 8
    num_encoder_layers: int = 4
    dim_feedforward: int = 512
    transformer_dropout: float = 0.1
    
    # Training hyperparameters
    batch_size: int = 64
    learning_rate: float = 0.001
    weight_decay: float = 1e-5
    max_epochs: int = 100
    early_stopping_patience: int = 15
    gradient_clip_norm: float = 1.0
    
    # Learning rate scheduling
    scheduler_mode: str = 'min'
    scheduler_factor: float = 0.5
    scheduler_patience: int = 5
    
    # LightGBM stacking
    lgb_objective: str = 'regression'
    lgb_metric: str = 'rmse'
    lgb_boosting_type: str = 'gbdt'
    lgb_num_leaves: int = 31
    lgb_learning_rate: float = 0.05
    lgb_feature_fraction: float = 0.8
    lgb_bagging_fraction: float = 0.8
    lgb_bagging_freq: int = 5
    lgb_max_rounds: int = 1000
    lgb_early_stopping_rounds: int = 50
    
    # Ensemble weights (if using weighted averaging)
    transformer_weight: float = 0.6
    lgb_weight: float = 0.4
    
    # Model checkpointing
    checkpoint_frequency: int = 10  # epochs
    save_best_only: bool = True


@dataclass
class ContextualConfig:
    """Contextual feature extraction configuration."""
    
    # Coverage detection (mapping from supplementary_data.team_coverage_type)
    coverage_types: List[str] = field(
        default_factory=lambda: [
            'COVER_0_MAN', 'COVER_1_MAN', 'COVER_2_MAN', 'COVER_2_ZONE',
            'COVER_3_ZONE', 'COVER_4_ZONE', 'COVER_6_ZONE', 'PREVENT'
        ]
    )
    
    # Pre-snap motion detection
    motion_threshold_speed: float = 1.5  # yards/sec
    motion_threshold_distance: float = 2.0  # yards
    pre_snap_window: int = 10  # frames before snap
    
    # Leverage index parameters
    leverage_weights: Dict[str, float] = field(
        default_factory=lambda: {
            'score_diff': 0.3,
            'time_remaining': 0.2,
            'down_distance': 0.3,
            'field_position': 0.2
        }
    )
    
    # Expected pass rate model
    epr_base_rate: float = 0.50
    epr_down_factors: Dict[int, float] = field(
        default_factory=lambda: {1: -0.1, 2: 0.0, 3: 0.3, 4: 0.5}
    )


@dataclass
class ArchetypeConfig:
    """Player archetype classification configuration."""
    
    # WR archetypes (maps to Offensive Coverage roles in pff_role where applicable, or custom tracking logic)
    wr_archetypes: List[str] = field(
        default_factory=lambda: [
            'Phantom', 'Track Star', 'Possession', 'Jump Ball'
        ]
    )
    
    # DB archetypes (maps to Defensive Coverage roles)
    db_archetypes: List[str] = field(
        default_factory=lambda: [
            'Lockdown', 'Zone Specialist', 'Press Man', 'Ball Hawk'
        ]
    )
    
    # Classification thresholds
    speed_threshold_high: float = 4.0  # yards/sec
    speed_threshold_low: float = 3.0
    
    agility_threshold_high: float = 0.8
    agility_threshold_low: float = 0.5
    
    separation_threshold_high: float = 2.5  # yards
    separation_threshold_low: float = 1.5
    
    # Matchup advantage matrix (EPA differential estimates)
    matchup_advantages: Dict[str, Dict[str, float]] = field(
        default_factory=lambda: {
            'Phantom': {
                'Lockdown': 0.05, 'Zone Specialist': 0.15,
                'Press Man': -0.10, 'Ball Hawk': 0.08
            },
            'Track Star': {
                'Lockdown': -0.05, 'Zone Specialist': 0.20,
                'Press Man': 0.10, 'Ball Hawk': 0.05
            },
            'Possession': {
                'Lockdown': -0.15, 'Zone Specialist': 0.05,
                'Press Man': -0.05, 'Ball Hawk': -0.10
            },
            'Jump Ball': {
                'Lockdown': 0.00, 'Zone Specialist': 0.10,
                'Press Man': 0.15, 'Ball Hawk': -0.20
            }
        }
    )


@dataclass
class RealTimeConfig:
    """Real-time prediction engine configuration."""
    
    # Probability calibration
    calibration_offset: float = 0.02
    calibration_scale: float = 1.0
    
    # Uncertainty quantification
    epistemic_weight: float = 0.6
    aleatoric_weight: float = 0.4
    
    # Optimal timing thresholds
    min_acceptable_prob: float = 0.60
    ideal_prob_target: float = 0.75
    separation_weight: float = 0.4
    
    # Action classification thresholds
    abort_threshold_prob: float = 0.40
    wait_threshold_prob: float = 0.55
    ready_threshold_prob: float = 0.65
    immediate_threshold_prob: float = 0.75
    
    # Windowing
    probability_lookback: int = 5  # frames


@dataclass
class ExplainabilityConfig:
    """Model explainability configuration."""
    
    # SHAP parameters
    shap_n_samples: int = 100
    shap_kernel_type: str = 'linear'  # 'linear' or 'kernel'
    
    # Feature importance
    top_n_features: int = 20
    
    # Counterfactual generation
    cf_max_iterations: int = 100
    cf_learning_rate: float = 0.01
    cf_feature_ranges: Optional[Dict[str, tuple]] = None
    
    # Uncertainty decomposition
    uncertainty_components: List[str] = field(
        default_factory=lambda: ['epistemic', 'aleatoric', 'total']
    )


@dataclass
class HealthConfig:
    """Player health monitoring configuration."""
    
    # Velocity decay
    velocity_baseline_window: int = 5  # games
    velocity_decay_threshold: float = 0.10  # 10% drop
    
    # Biomechanical flags
    biomech_jerk_threshold: float = 15.0  # m/s³
    biomech_deceleration_threshold: float = -8.0  # m/s²
    biomech_turning_radius_threshold: float = 1.0  # meters
    
    # Workload monitoring
    workload_acute_window: int = 7  # days
    workload_chronic_window: int = 28  # days
    acwr_safe_low: float = 0.8
    acwr_safe_high: float = 1.3
    acwr_danger_low: float = 0.5
    acwr_danger_high: float = 1.5
    
    # Risk assessment
    risk_levels: List[str] = field(
        default_factory=lambda: ['Low', 'Moderate', 'High', 'Critical']
    )


@dataclass
class ProductionConfig:
    """Production deployment configuration."""
    
    # API settings
    api_host: str = '0.0.0.0'
    api_port: int = 8000
    api_workers: int = 4
    
    # Batch processing
    batch_size: int = 1000
    parallel_workers: int = 8
    
    # Caching
    cache_enabled: bool = True
    cache_ttl: int = 3600  # seconds
    
    # Logging
    log_level: str = 'INFO'
    log_file: str = 'nfl_route_prediction.log'
    log_rotation: str = 'daily'
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090
    
    # Performance
    inference_timeout: float = 0.5  # seconds
    max_concurrent_requests: int = 100


class ConfigManager:
    """
    Centralized configuration manager with environment support.
    """
    
    def __init__(self, env: str = 'development'):
        """
        Initialize configuration manager.
        
        Args:
            env: Environment name ('development', 'staging', 'production')
        """
        self.env = env
        
        # Initialize all configs
        self.data = DataConfig()
        self.physics = PhysicsConfig()
        self.model = ModelConfig()
        self.contextual = ContextualConfig()
        self.archetype = ArchetypeConfig()
        self.realtime = RealTimeConfig()
        self.explainability = ExplainabilityConfig()
        self.health = HealthConfig()
        self.production = ProductionConfig()
        
        # Load environment-specific overrides
        self._load_env_config()
    
    def _load_env_config(self):
        """Load environment-specific configuration from YAML if exists."""
        config_file = Path(f'config_{self.env}.yaml')
        
        if config_file.exists():
            with open(config_file, 'r') as f:
                env_config = yaml.safe_load(f)
            
            # Apply overrides (simplified - would need recursive update)
            for section, params in env_config.items():
                if hasattr(self, section):
                    config_obj = getattr(self, section)
                    for key, value in params.items():
                        if hasattr(config_obj, key):
                            setattr(config_obj, key, value)
    
    def get_all_config(self) -> dict:
        """Get all configuration as dictionary."""
        return {
            'environment': self.env,
            'data': self.data.__dict__,
            'physics': self.physics.__dict__,
            'model': self.model.__dict__,
            'contextual': self.contextual.__dict__,
            'archetype': self.archetype.__dict__,
            'realtime': self.realtime.__dict__,
            'explainability': self.explainability.__dict__,
            'health': self.health.__dict__,
            'production': self.production.__dict__
        }
    
    def export_yaml(self, output_path: str):
        """Export configuration to YAML file."""
        config_dict = self.get_all_config()
        
        with open(output_path, 'w') as f:
            yaml.dump(config_dict, f, default_flow_style=False, indent=2)
        
        print(f"Configuration exported to {output_path}")
    
    def validate(self) -> bool:
        """Validate configuration parameters."""
        errors = []
        
        # Data validation
        if not 0 < self.data.train_ratio < 1:
            errors.append("train_ratio must be between 0 and 1")
        
        if abs(self.data.train_ratio + self.data.val_ratio + self.data.test_ratio - 1.0) > 0.01:
            errors.append("train/val/test ratios must sum to 1.0")
        
        # Model validation
        if self.model.d_model % self.model.nhead != 0:
            errors.append("d_model must be divisible by nhead")
        
        # Physics validation
        if not 0 < self.physics.friction_coefficient < 1:
            errors.append("friction_coefficient must be between 0 and 1")
        
        # Report errors
        if errors:
            print("Configuration validation errors:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        print("Configuration validation passed.")
        return True


# Default configuration instance
config = ConfigManager(env=os.getenv('NFL_ENV', 'development'))


# Validate on import
if __name__ == '__main__':
    print("NFL Route Prediction System - Configuration Module")
    print("=" * 70)
    print(f"Environment: {config.env}")
    print(f"Data directory: {config.data.data_dir}")
    print(f"Model directory: {config.data.model_dir}")
    print(f"Device: {config.model.device}")
    print("\nValidating configuration...")
    config.validate()
    print("\nConfiguration ready for production use.")
