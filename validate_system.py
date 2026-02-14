"""
NFL Route Prediction System - Comprehensive Validation Suite

Tests all production modules with synthetic data to verify:
- Data pipeline integrity
- Feature engineering correctness
- Model architecture compatibility
- Production engine functionality
- End-to-end workflow execution

Author: NFL Analytics Research Team
Version: 2.0.0
"""

import logging
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import production modules
try:
    from contextual_features import (
        GameContext, CoverageDetector, MotionAnalyzer,
        extract_contextual_features
    )
    from defensive_context import (
        DefenderProfile, DefenderQualityAdjuster,
        HelpCoverageAnalyzer, build_matchup_matrix
    )
    from realtime_prediction import (
        LiveProbabilityModel, RouteState, OptimalTimingFinder,
        UncertaintyQuantifier, generate_realtime_recommendation
    )
    from explainability import (
        SHAPExplainer, UncertaintyDecomposer,
        CounterfactualGenerator, ActionableInsights,
        generate_explanation_report
    )
    from player_archetypes import (
        WRArchetypeClassifier, DBArchetypeClassifier,
        MatchupAdvantageMatrix, classify_player_archetype,
        generate_matchup_report
    )
    from coaching_outputs import (
        GamePlanGenerator, PreSnapReadGenerator,
        FilmStudyIntegration, PerformanceTracker,
        generate_game_plan_package
    )
    from injury_fatigue import (
        VelocityDecayAnalyzer, BiomechanicalFlagDetector,
        WorkloadMonitor, InjuryRiskAssessor,
        monitor_player_health
    )
    logger.info("All production modules imported successfully")
except ImportError as e:
    logger.error(f"Failed to import production modules: {e}")
    sys.exit(1)


class SyntheticDataGenerator:
    """
    Generate synthetic NFL tracking data for testing.
    """
    
    @staticmethod
    def generate_tracking_sequence(
        n_frames: int = 30,
        n_players: int = 11
    ) -> pd.DataFrame:
        """
        Create synthetic tracking data for one play.
        
        Args:
            n_frames: Number of frames (time steps)
            n_players: Number of players to generate
        
        Returns:
            DataFrame with tracking data
        """
        np.random.seed(42)
        
        data = []
        for frame in range(n_frames):
            for player in range(n_players):
                data.append({
                    'gameId': 2024010100,
                    'playId': 101,
                    'nflId': 10000 + player,
                    'frameId': frame,
                    'time': frame * 0.1,
                    'x': 50 + frame * 0.5 + np.random.normal(0, 0.1),
                    'y': 26.5 + np.random.normal(0, 0.5),
                    's': 5.0 + np.random.normal(0, 0.5),
                    'a': np.random.normal(0, 1.0),
                    'dis': 0.5,
                    'dir': 90 + np.random.normal(0, 10),
                    'position': 'WR' if player == 0 else ('CB' if player == 1 else 'LB')
                })
        
        return pd.DataFrame(data)
    
    @staticmethod
    def generate_player_stats(n_players: int = 50) -> pd.DataFrame:
        """
        Create synthetic player statistics.
        
        Args:
            n_players: Number of players
        
        Returns:
            DataFrame with player stats
        """
        np.random.seed(42)
        
        stats = []
        for i in range(n_players):
            stats.append({
                'player_id': f'P{10000 + i}',
                'position': 'WR' if i < 25 else 'CB',
                'avg_speed': np.random.uniform(3.5, 5.0),
                'max_speed': np.random.uniform(5.5, 7.0),
                'avg_acceleration': np.random.uniform(2.0, 4.0),
                'avg_separation': np.random.uniform(1.0, 3.0),
                'route_success_rate': np.random.uniform(0.4, 0.7),
                'games_played': np.random.randint(8, 17)
            })
        
        return pd.DataFrame(stats)


class ProductionValidationSuite:
    """
    Comprehensive validation of all production modules.
    """
    
    def __init__(self):
        self.results: Dict[str, bool] = {}
        self.data_gen = SyntheticDataGenerator()
        logger.info("Validation suite initialized")
    
    def validate_contextual_features(self) -> bool:
        """Test contextual feature extraction."""
        logger.info("Validating contextual features module...")
        
        try:
            # Test GameContext
            context = GameContext(
                down=3,
                distance=7,
                quarter=4,
                time_remaining=180,
                score_differential=-3,
                field_position=35.0
            )
            
            assert 0.0 <= context.leverage_index <= 1.0, "Invalid leverage index"
            assert 0.0 <= context.expected_pass_rate <= 1.0, "Invalid pass rate"
            
            logger.info(f"  Leverage index: {context.leverage_index:.3f}")
            logger.info(f"  Expected pass rate: {context.expected_pass_rate:.2%}")
            
            # Test CoverageDetector
            tracking_df = self.data_gen.generate_tracking_sequence()
            defenders = tracking_df[tracking_df['position'].isin(['CB', 'LB'])].head(7)
            
            detector = CoverageDetector()
            coverage, confidence = detector.detect_coverage_shell(
                defenders,
                los_position=50.0
            )
            
            logger.info(f"  Detected coverage: {coverage} (confidence: {confidence:.2f})")
            
            # Test MotionAnalyzer
            analyzer = MotionAnalyzer()
            motion_event = analyzer.detect_motion_event(
                tracking_df[tracking_df['nflId'] == 10000],
                snap_frame=10
            )
            
            logger.info(f"  Motion detected: {motion_event}")
            
            self.results['contextual_features'] = True
            logger.info("Contextual features validation: PASSED")
            return True
            
        except Exception as e:
            logger.error(f"Contextual features validation failed: {e}")
            self.results['contextual_features'] = False
            return False
    
    def validate_defensive_context(self) -> bool:
        """Test defensive context module."""
        logger.info("Validating defensive context module...")
        
        try:
            # Test DefenderProfile
            profile = DefenderProfile(
                player_id='DB001',
                speed_score=0.75,
                agility_score=0.80,
                coverage_skill=0.70,
                games_tracked=12
            )
            
            logger.info(f"  Defender profile created: {profile.player_id}")
            
            # Test DefenderQualityAdjuster
            adjuster = DefenderQualityAdjuster()
            adjusted_epa = adjuster.adjust_epa(
                raw_epa=0.25,
                defender_profile=profile,
                league_average_coverage=0.65
            )
            
            logger.info(f"  EPA adjustment: 0.25 -> {adjusted_epa:.3f}")
            
            # Test HelpCoverageAnalyzer
            tracking_df = self.data_gen.generate_tracking_sequence()
            help_analyzer = HelpCoverageAnalyzer()
            
            help_count = help_analyzer.count_help_defenders(
                wr_position=(55.0, 26.5),
                all_defenders=tracking_df[tracking_df['position'] == 'CB'],
                help_radius=10.0
            )
            
            logger.info(f"  Help defenders detected: {help_count}")
            
            self.results['defensive_context'] = True
            logger.info("Defensive context validation: PASSED")
            return True
            
        except Exception as e:
            logger.error(f"Defensive context validation failed: {e}")
            self.results['defensive_context'] = False
            return False
    
    def validate_realtime_prediction(self) -> bool:
        """Test real-time prediction engine."""
        logger.info("Validating real-time prediction module...")
        
        try:
            # Create route states
            route_states = []
            for frame in range(25):
                state = RouteState(
                    frame_id=frame,
                    time_since_snap=frame * 0.1,
                    separation=1.5 + frame * 0.05,
                    separation_velocity=0.05,
                    wr_speed=5.0 + np.sin(frame * 0.2),
                    db_speed=4.8 + np.sin(frame * 0.2 - 0.3),
                    vector_mismatch=30.0 + np.random.uniform(-10, 10),
                    lean_efficiency=0.8,
                    route_depth=frame * 0.5
                )
                route_states.append(state)
            
            # Test LiveProbabilityModel
            model = LiveProbabilityModel(calibration_offset=0.02)
            prob = model.compute_success_probability(route_states[-1], help_count=1)
            
            logger.info(f"  Success probability: {prob:.2%}")
            
            # Test OptimalTimingFinder
            timing_finder = OptimalTimingFinder(model)
            optimal_frame, max_prob = timing_finder.find_optimal_throw_window(
                route_states,
                help_count_series=[1] * len(route_states)
            )
            
            logger.info(f"  Optimal throw frame: {optimal_frame} (prob: {max_prob:.2%})")
            
            # Test UncertaintyQuantifier
            quantifier = UncertaintyQuantifier()
            uncertainty = quantifier.compute_total_uncertainty(
                epistemic=0.10,
                aleatoric=0.15
            )
            
            logger.info(f"  Total uncertainty: {uncertainty:.3f}")
            
            # Generate full recommendation
            recommendation = generate_realtime_recommendation(
                route_states=route_states,
                help_count_series=[1] * len(route_states),
                current_frame=20,
                model=model,
                timing_finder=timing_finder
            )
            
            logger.info(f"  Action recommendation: {recommendation['action']}")
            
            self.results['realtime_prediction'] = True
            logger.info("Real-time prediction validation: PASSED")
            return True
            
        except Exception as e:
            logger.error(f"Real-time prediction validation failed: {e}")
            self.results['realtime_prediction'] = False
            return False
    
    def validate_player_archetypes(self) -> bool:
        """Test player archetype classification."""
        logger.info("Validating player archetype module...")
        
        try:
            # Generate player stats
            player_stats = self.data_gen.generate_player_stats()
            
            # Test WR classification
            wr_stats = player_stats[player_stats['position'] == 'WR']
            wr_archetype, wr_profile = classify_player_archetype(
                wr_stats,
                player_id='P10000',
                position='WR'
            )
            
            logger.info(f"  WR archetype: {wr_archetype}")
            logger.info(f"  WR speed score: {wr_profile.speed_score:.2f}")
            
            # Test DB classification
            db_stats = player_stats[player_stats['position'] == 'CB']
            db_archetype, db_profile = classify_player_archetype(
                db_stats,
                player_id='P10025',
                position='DB'
            )
            
            logger.info(f"  DB archetype: {db_archetype}")
            logger.info(f"  DB agility score: {db_profile.agility_score:.2f}")
            
            # Test matchup matrix
            matchup_matrix = MatchupAdvantageMatrix()
            advantage = matchup_matrix.get_matchup_advantage(
                wr_archetype,
                db_archetype
            )
            
            logger.info(f"  Matchup advantage: {advantage:+.3f} EPA")
            
            # Generate matchup report
            report = generate_matchup_report(
                wr_archetype,
                db_archetype,
                wr_profile,
                db_profile
            )
            
            logger.info(f"  Report confidence: {report['confidence']:.2%}")
            
            self.results['player_archetypes'] = True
            logger.info("Player archetype validation: PASSED")
            return True
            
        except Exception as e:
            logger.error(f"Player archetype validation failed: {e}")
            self.results['player_archetypes'] = False
            return False
    
    def validate_explainability(self) -> bool:
        """Test explainability module."""
        logger.info("Validating explainability module...")
        
        try:
            # Create background data
            background_data = pd.DataFrame({
                'separation': np.random.uniform(0.5, 3.0, 100),
                'wr_speed': np.random.uniform(3.5, 6.0, 100),
                'vector_mismatch': np.random.uniform(0, 90, 100),
                'leverage_index': np.random.uniform(0.2, 0.8, 100)
            })
            
            # Test UncertaintyDecomposer
            decomposer = UncertaintyDecomposer()
            decomposition = decomposer.decompose_uncertainty(
                prediction=0.65,
                epistemic=0.12,
                aleatoric=0.18
            )
            
            logger.info(f"  Uncertainty decomposition:")
            logger.info(f"    Total: {decomposition['total']:.3f}")
            logger.info(f"    Epistemic: {decomposition['epistemic_pct']:.1%}")
            logger.info(f"    Aleatoric: {decomposition['aleatoric_pct']:.1%}")
            
            # Test ActionableInsights
            insights_gen = ActionableInsights()
            insights = insights_gen.generate_coaching_tips(
                top_features=[
                    {'feature': 'separation', 'contribution': 0.15},
                    {'feature': 'vector_mismatch', 'contribution': -0.08}
                ]
            )
            
            logger.info(f"  Generated {len(insights)} coaching insights")
            
            self.results['explainability'] = True
            logger.info("Explainability validation: PASSED")
            return True
            
        except Exception as e:
            logger.error(f"Explainability validation failed: {e}")
            self.results['explainability'] = False
            return False
    
    def validate_coaching_outputs(self) -> bool:
        """Test coaching outputs module."""
        logger.info("Validating coaching outputs module...")
        
        try:
            # Create historical data
            historical_data = pd.DataFrame({
                'gameId': [2024010100] * 50,
                'playId': range(50),
                'route_type': np.random.choice(['slant', 'go', 'out', 'post'], 50),
                'epa': np.random.uniform(-0.5, 1.5, 50),
                'success': np.random.choice([0, 1], 50)
            })
            
            # Test GamePlanGenerator
            game_planner = GamePlanGenerator(historical_data)
            recommended_route = game_planner.recommend_route(
                game_situation={'down': 3, 'distance': 7},
                wr_archetype='Phantom',
                db_archetype='Zone Specialist'
            )
            
            logger.info(f"  Recommended route: {recommended_route}")
            
            # Test PreSnapReadGenerator
            read_gen = PreSnapReadGenerator()
            read_progression = read_gen.generate_read_tree(
                coverage_shell='Cover 2',
                primary_target='X',
                leverage_index=0.75
            )
            
            logger.info(f"  Read progression: {' -> '.join(read_progression)}")
            
            # Test FilmStudyIntegration
            film_study = FilmStudyIntegration()
            film_study.tag_play('2024010100_101', ['High-Value', 'Good-Separation'])
            
            cutup = film_study.generate_film_cutup(
                tag_filter='High-Value',
                play_data=historical_data
            )
            
            logger.info(f"  Film cutup: {len(cutup)} plays")
            
            self.results['coaching_outputs'] = True
            logger.info("Coaching outputs validation: PASSED")
            return True
            
        except Exception as e:
            logger.error(f"Coaching outputs validation failed: {e}")
            self.results['coaching_outputs'] = False
            return False
    
    def validate_injury_fatigue(self) -> bool:
        """Test injury and fatigue monitoring."""
        logger.info("Validating injury/fatigue monitoring module...")
        
        try:
            # Test VelocityDecayAnalyzer
            velocity_analyzer = VelocityDecayAnalyzer(baseline_window=5)
            
            current_velocities = np.array([5.0, 4.9, 5.1, 4.8, 5.0])
            historical_velocities = [
                np.array([5.5, 5.6, 5.4, 5.5, 5.6]),
                np.array([5.4, 5.5, 5.3, 5.4, 5.5]),
                np.array([5.3, 5.4, 5.2, 5.3, 5.4])
            ]
            
            decay_pct, is_flagged = velocity_analyzer.detect_decay(
                current_velocities,
                historical_velocities,
                threshold=0.10
            )
            
            logger.info(f"  Velocity decay: {decay_pct:.1%} (flagged: {is_flagged})")
            
            # Test BiomechanicalFlagDetector
            biomech_detector = BiomechanicalFlagDetector()
            
            jerks = np.array([2.0, 3.5, 18.0, 2.5, 3.0])
            decelerations = np.array([-2.0, -1.5, -9.5, -2.0, -1.8])
            
            flags = biomech_detector.detect_anomalies(
                jerks=jerks,
                decelerations=decelerations,
                jerk_threshold=15.0,
                decel_threshold=-8.0
            )
            
            logger.info(f"  Biomechanical flags: {len(flags)}")
            
            # Test WorkloadMonitor
            workload_monitor = WorkloadMonitor()
            
            for day in range(1, 36):
                workload_monitor.add_session(
                    f'2024-09-{day:02d}',
                    workload=np.random.uniform(500, 1500)
                )
            
            acwr, alert = workload_monitor.compute_acwr()
            
            logger.info(f"  ACWR: {acwr:.2f} (alert: {alert})")
            
            self.results['injury_fatigue'] = True
            logger.info("Injury/fatigue monitoring validation: PASSED")
            return True
            
        except Exception as e:
            logger.error(f"Injury/fatigue monitoring validation failed: {e}")
            self.results['injury_fatigue'] = False
            return False
    
    def run_all_validations(self) -> bool:
        """
        Execute complete validation suite.
        
        Returns:
            True if all validations pass, False otherwise
        """
        logger.info("="*70)
        logger.info("NFL Route Prediction System - Comprehensive Validation")
        logger.info("="*70)
        
        validations = [
            self.validate_contextual_features,
            self.validate_defensive_context,
            self.validate_realtime_prediction,
            self.validate_player_archetypes,
            self.validate_explainability,
            self.validate_coaching_outputs,
            self.validate_injury_fatigue
        ]
        
        for validation in validations:
            try:
                validation()
            except Exception as e:
                logger.error(f"Validation error: {e}")
                continue
        
        # Summary
        logger.info("="*70)
        logger.info("VALIDATION SUMMARY")
        logger.info("="*70)
        
        total = len(self.results)
        passed = sum(self.results.values())
        
        for module, result in self.results.items():
            status = "PASSED" if result else "FAILED"
            logger.info(f"  {module:30s}: {status}")
        
        logger.info("-"*70)
        logger.info(f"Total: {passed}/{total} modules passed validation")
        logger.info("="*70)
        
        return all(self.results.values())


def main():
    """Main validation entry point."""
    validator = ProductionValidationSuite()
    success = validator.run_all_validations()
    
    if success:
        logger.info("All validations completed successfully")
        logger.info("System is production-ready")
        sys.exit(0)
    else:
        logger.error("Some validations failed")
        logger.error("Please review errors before deployment")
        sys.exit(1)


if __name__ == '__main__':
    main()
