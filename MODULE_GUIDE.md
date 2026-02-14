# Production Modules Guide
## NFL Route Outcome Prediction System

Complete reference for all 7 production-grade analytics modules.

---

## Table of Contents

1. [Contextual Features](#1-contextual-features)
2. [Defensive Context](#2-defensive-context)
3. [Real-Time Prediction](#3-real-time-prediction)
4. [Explainability](#4-explainability)
5. [Player Archetypes](#5-player-archetypes)
6. [Coaching Outputs](#6-coaching-outputs)
7. [Injury & Fatigue](#7-injury--fatigue)
8. [Integration Patterns](#8-integration-patterns)

---

## 1. Contextual Features

**File:** `contextual_features.py`

### Purpose
Extract game situation intelligence, detect coverage shells, and classify pre-snap motion.

### Key Components

#### 1.1 GameContext
Dataclass representing game state with leverage indexing.

```python
from contextual_features import GameContext

context = GameContext(
    down=3,
    distance=7,
    quarter=4,
    seconds_remaining=180,
    score_differential=-4  # Losing by 4
)

print(context.leverage_index)  # 2.35 (high-leverage)
print(context.expected_pass_rate)  # 0.78 (likely pass)
```

**Properties:**
- `leverage_index`: Importance of play (0-4 scale)
- `expected_pass_rate`: Historical pass probability

#### 1.2 CoverageDetector
Identify defensive coverage shell from pre-snap alignment.

```python
from contextual_features import CoverageDetector
import pandas as pd

detector = CoverageDetector()

# Defenders DataFrame: nflId, x, y, position
defenders_pre_snap = pd.DataFrame({
    'nflId': [1, 2, 3, 4, 5, 6, 7],
    'x': [50, 55, 45, 60, 40, 53, 47],
    'y': [26.65, 26.65, 26.65, 35, 35, 40, 40],
    'position': ['CB', 'CB', 'CB', 'S', 'S', 'LB', 'LB']
})

coverage = detector.detect_coverage_shell(defenders_pre_snap)
print(coverage)  # 'Cover 3' (3-deep, 4-under shell)
```

**Supported Coverages:**
- Cover 0 (no deep safety)
- Cover 1 (single-high)
- Cover 2 (2-deep)
- Cover 3 (3-deep, 4-under)
- Cover 4 (quarters)
- Cover 6 (split coverage)

#### 1.3 MotionAnalyzer
Detect and classify pre-snap motion.

```python
from contextual_features import MotionAnalyzer

analyzer = MotionAnalyzer()

# Tracking data: frame, x, y for WR during pre-snap
motion_tracking = pd.DataFrame({
    'frameId': range(1, 11),
    'x': [20, 21, 22, 23, 24, 25, 26, 27, 28, 29],
    'y': [10, 10, 10, 10, 10, 10, 10, 10, 10, 10]
})

motion_event = analyzer.detect_motion_event(motion_tracking)
print(motion_event['motion_type'])  # 'Jet' (horizontal motion)
print(motion_event['motion_speed'])  # 5.2 mph
```

**Motion Types:**
- **Orbit**: Arc motion around formation
- **Shift**: Walk-up repositioning
- **Jet**: Fast horizontal sweep
- **Quick**: Short jab motion

#### 1.4 Full Pipeline

```python
from contextual_features import extract_contextual_features

# Input: plays DataFrame + tracking DataFrame
augmented_plays = extract_contextual_features(plays_df, tracking_df)

# New columns added:
# - leverage_index
# - expected_pass_rate
# - coverage_shell
# - has_motion
# - motion_type
# - defensive_reaction_time
```

---

## 2. Defensive Context

**File:** `defensive_context.py`

### Purpose
Adjust metrics for defender quality and help coverage.

### Key Components

#### 2.1 DefenderProfile
Statistical profile with quality classification.

```python
from defensive_context import DefenderProfile

profile = DefenderProfile(
    player_id='DB_456',
    coverage_grade=85.3,
    separation_allowed=1.8,
    avg_epa_against=-0.15,
    completion_pct_allowed=55.2,
    targets=120
)

print(profile.quality_tier)  # 'Elite' (grade > 80)
```

**Quality Tiers:**
- **Elite**: Grade > 80
- **Above Average**: 70-80
- **Average**: 60-70
- **Below Average**: < 60

#### 2.2 DefenderQualityAdjuster
Difficulty multipliers for opponent-adjusted metrics.

```python
from defensive_context import DefenderQualityAdjuster

adjuster = DefenderQualityAdjuster()

# Raw separation vs Elite defender
adjusted_sep = adjuster.adjust_separation_for_quality(
    raw_separation=2.5,
    defender_quality='Elite'
)
print(adjusted_sep)  # 3.2 (25% adjustment)

# Expected success rate
expected_success = adjuster.expected_success_vs_quality(
    base_success_rate=0.65,
    defender_quality='Elite'
)
print(expected_success)  # 0.52 (harder matchup)
```

#### 2.3 HelpCoverageAnalyzer
Detect help defenders and coverage pressure.

```python
from defensive_context import HelpCoverageAnalyzer

analyzer = HelpCoverageAnalyzer()

# All defenders positions at route break
all_defenders = pd.DataFrame({
    'nflId': [1, 2, 3, 4],
    'x': [50, 55, 48, 52],
    'y': [10, 12, 25, 30]
})

# Route location
route_x, route_y = 50, 15

help_analysis = analyzer.detect_help_coverage(
    route_x=route_x,
    route_y=route_y,
    all_defenders=all_defenders,
    primary_defender_id=1,
    help_radius=8.0
)

print(help_analysis['help_count'])  # 2
print(help_analysis['nearest_help_distance'])  # 5.3 yards
print(help_analysis['coverage_pressure'])  # 0.72 (high pressure)
```

---

## 3. Real-Time Prediction

**File:** `realtime_prediction.py`

### Purpose
Live frame-by-frame probability updates and optimal throw timing.

### Key Components

#### 3.1 LiveProbabilityModel
Frame-level completion probability.

```python
from realtime_prediction import LiveProbabilityModel, RouteState

model = LiveProbabilityModel(calibration_offset=0.02)

state_frame_15 = RouteState(
    frame_id=15,
    time_since_snap=1.8,
    separation=2.3,
    separation_velocity=0.5,  # Opening
    wr_speed=20.5,
    db_speed=19.8,
    vector_mismatch=12.5,
    lean_efficiency=0.85,
    route_depth=12.0
)

prob = model.predict_completion_probability(state_frame_15)
print(f"P(Completion): {prob:.1%}")  # 73.2%

int_risk = model.predict_interception_risk(state_frame_15, help_count=1)
print(f"P(INT): {int_risk:.1%}")  # 2.8%

epa = model.expected_epa(state_frame_15, route_depth=12.0, help_count=1)
print(f"Expected EPA: {epa:+.2f}")  # +0.45
```

#### 3.2 OptimalTimingFinder
Find best throw release frame.

```python
from realtime_prediction import OptimalTimingFinder

finder = OptimalTimingFinder(model)

# Full route trajectory
route_trajectory = [
    RouteState(...),  # Frame 10
    RouteState(...),  # Frame 11
    # ... frames 12-25
]

help_count_per_frame = [2, 2, 1, 1, 0, 1, 1, ...]

optimal_frame, max_epa, diagnostics = finder.find_optimal_release_frame(
    route_states=route_trajectory,
    help_count_series=help_count_per_frame
)

print(f"Optimal Frame: {optimal_frame}")  # 18
print(f"Max EPA: {max_epa:+.2f}")  # +0.62
print(f"Probability at optimal: {diagnostics['prob_at_optimal']:.1%}")  # 78%
```

#### 3.3 Real-Time Recommendation

```python
from realtime_prediction import generate_realtime_recommendation

recommendation = generate_realtime_recommendation(
    route_states=route_trajectory,
    help_count_series=help_count_per_frame,
    current_frame=17,
    model=model,
    timing_finder=finder
)

print(recommendation['action'])  # 'Ready' | 'Wait' | 'Immediate' | 'Abort'
print(recommendation['throw_probability'])  # 0.76
print(recommendation['expected_epa'])  # +0.58
print(recommendation['optimal_frame'])  # 18
print(recommendation['confidence_interval'])  # (0.68, 0.84)
```

---

## 4. Explainability

**File:** `explainability.py`

### Purpose
SHAP-based feature attribution and actionable coaching insights.

### Key Components

#### 4.1 SHAPExplainer
Explain individual predictions.

```python
from explainability import SHAPExplainer

explainer = SHAPExplainer(background_data=training_set, n_samples=100)

# Feature vector for one route
route_features = pd.Series({
    'separation': 2.5,
    'jerk_max': 17.3,
    'vector_mismatch': 14.2,
    'lean_efficiency': 0.82,
    'entrance_velocity': 19.8
})

shap_values = explainer.compute_shap_values(
    instance=route_features,
    predict_fn=model.predict
)

print(shap_values)
# {'separation': +0.15, 'jerk_max': +0.12, 'vector_mismatch': +0.08, ...}
```

#### 4.2 Full Explanation Report

```python
from explainability import generate_explanation_report

report = generate_explanation_report(
    instance=route_features,
    prediction=0.73,
    predict_fn=model.predict,
    background_data=training_set,
    feature_distributions=feature_dists
)

print("Top Contributors:")
for contrib in report['top_contributors']:
    print(f"  {contrib['feature']}: {contrib['contribution']:+.3f} ({contrib['importance']})")

# Output:
# separation: +0.152 (Critical)
# jerk_max: +0.118 (Significant)
# vector_mismatch: +0.085 (Moderate)

print("\nCoaching Tips:")
for tip in report['coaching_tips']:
    print(f"  - {tip}")

# Output:
# - Create more separation at the break point (currently 45th percentile)
# - Target jerk_max = 18.5 to improve success rate by 12%
```

---

## 5. Player Archetypes

**File:** `player_archetypes.py`

### Purpose
Classify WRs and DBs into style archetypes, model matchup advantages.

### Key Components

#### 5.1 Player Classification

```python
from player_archetypes import classify_player_archetype

# Player statistics (aggregated)
player_stats = pd.DataFrame({
    'player_id': ['WR_123'],
    'avg_speed': [18.5],
    'max_speed': [21.2],
    'avg_acceleration': [3.8],
    'avg_jerk': [16.8],
    'avg_route_angle': [28.5],
    'avg_separation': [2.4],
    'break_separation': [2.7],
    'route_entropy': [2.8],
    'deep_rate': [0.25]
})

wr_archetype, wr_profile = classify_player_archetype(
    player_stats=player_stats,
    player_id='WR_123',
    position='WR'
)

print(wr_archetype)  # 'Phantom'
print(wr_profile.agility_score)  # 18.3
```

**WR Archetypes:**
- **Phantom**: High jerk (>15), sharp routes (>25°), elite break separation (>2.5 yards)
- **Track Star**: Max speed >21 mph, deep rate >30%
- **Technician**: Consistent separation (>2.0 yards), route diversity (entropy >2.5)
- **Possession**: Low deep rate (<15%), moderate separation

**DB Archetypes:**
- **Lockdown**: Separation allowed <1.5 yards, press rate >40%
- **Ball Hawk**: Fast closing speed, aggressive
- **Zone Specialist**: Zone/man ratio >1.5
- **Physical**: Press rate >60%

#### 5.2 Matchup Advantage

```python
from player_archetypes import MatchupAdvantageMatrix

advantage = MatchupAdvantageMatrix.get_matchup_advantage(
    wr_archetype='Phantom',
    db_archetype='Zone Specialist'
)

print(f"Expected advantage: {advantage:+.1f} yards")  # +0.8
```

**Matchup Matrix (yards of expected advantage):**

|   | Lockdown | Ball Hawk | Zone Spec | Physical |
|---|----------|-----------|-----------|----------|
| **Phantom** | -0.3 | +0.5 | +0.8 | +0.2 |
| **Track Star** | +0.1 | +0.3 | +1.2 | -0.5 |
| **Technician** | 0.0 | +0.4 | +0.6 | +0.3 |
| **Possession** | -0.4 | +0.2 | +0.3 | -0.2 |

#### 5.3 Matchup Report

```python
from player_archetypes import generate_matchup_report

report = generate_matchup_report(
    wr_archetype='Phantom',
    db_archetype='Zone Specialist',
    wr_profile=wr_profile,
    db_profile=db_profile
)

print(report['expected_advantage_yards'])  # 0.8
print(report['key_factors'])
# ['WR quickness creates separation', 'Archetype matchup favors WR (+0.8 yards)']

print(report['recommendations'])
# ['Target sharp-breaking routes to exploit DB's style']
```

---

## 6. Coaching Outputs

**File:** `coaching_outputs.py`

### Purpose
Generate game plans, route recommendations, and film study tags.

### Key Components

#### 6.1 Game Plan Generator

```python
from coaching_outputs import GamePlanGenerator

planner = GamePlanGenerator(historical_data=opponent_last_5_games)

route_recs = planner.recommend_routes(
    situation='3rd & 5-7',
    coverage_shell='Cover 3',
    wr_archetype='Phantom',
    db_archetype='Zone Specialist',
    top_n=5
)

for rec in route_recs:
    print(f"{rec.route_concept}: {rec.success_probability:.1%} ({rec.priority})")
    print(f"  {rec.reasoning}")

# Output:
# Corner: 68% (High)
#   Corner exploits Cover 3 hole; Phantom strength
# Dig: 63% (High)
#   Dig exploits Cover 3 hole; Phantom strength
```

#### 6.2 Pre-Snap Reads

```python
from coaching_outputs import PreSnapReadGenerator

progression_tree = PreSnapReadGenerator.generate_progression_tree(
    primary_coverage='Cover 3',
    secondary_coverage='Cover 2'
)

print(progression_tree['decision_logic'])
# "If 3-deep, 4-under shell, expect Cover 3; else check for Cover 2"

print(progression_tree['primary_read']['hot_routes'])
# ['Corner or Dig', 'Hitch or Quick Out']
```

#### 6.3 Full Game Plan

```python
from coaching_outputs import generate_game_plan_package

game_plan = generate_game_plan_package(
    opponent_data=opponent_games,
    wr_archetype='Phantom',
    db_archetype='Zone Specialist',
    coverage_tendencies={'Cover 3': 0.45, 'Cover 2': 0.30, 'Cover 1': 0.25}
)

print("Route Recommendations:")
for rec in game_plan['route_recommendations']:
    print(f"  {rec['route']}: {rec['success_prob']:.1%} ({rec['priority']})")

print("\nCoverage Tendencies:")
for cov, freq in game_plan['coverage_tendencies'].items():
    print(f"  {cov}: {freq:.1%}")

print(f"\nSummary: {game_plan['game_plan_summary']}")
```

---

## 7. Injury & Fatigue

**File:** `injury_fatigue.py`

### Purpose
Monitor velocity decay, biomechanical degradation, and workload.

### Key Components

#### 7.1 Velocity Decay Analysis

```python
from injury_fatigue import VelocityDecayAnalyzer

analyzer = VelocityDecayAnalyzer(baseline_window=5)

# Player velocities over game (chronological)
velocities = np.array([20.5, 20.3, 20.1, 19.8, 19.5, 19.2, 18.9, 18.7])
snap_numbers = np.arange(len(velocities))

decay_analysis = analyzer.detect_decay(velocities, snap_numbers)

print(decay_analysis['baseline_velocity'])  # 20.24
print(decay_analysis['current_velocity'])  # 18.8
print(decay_analysis['decay_percentage'])  # 7.1%
print(decay_analysis['severity'])  # 'Moderate'
```

#### 7.2 Biomechanical Flags

```python
from injury_fatigue import BiomechanicalFlagDetector

detector = BiomechanicalFlagDetector()

# Jerk values over plays
jerk_values = np.array([15.2, 16.1, 14.8, 22.5, 15.5, 24.1, 16.2])
timestamps = np.array([0, 2, 4, 6, 8, 10, 12])

spikes = detector.detect_jerk_spikes(jerk_values, timestamps)

print(f"Detected {len(spikes)} spikes")
for spike in spikes:
    print(f"  Frame {spike['timestamp']}: {spike['jerk_value']:.1f} (z={spike['z_score']:.2f})")
```

#### 7.3 Workload Monitoring

```python
from injury_fatigue import WorkloadMonitor

monitor = WorkloadMonitor()

# Add daily sessions (workload = distance * intensity)
for day in range(28):
    workload = np.random.normal(1000, 150)  # Arbitrary units
    monitor.add_session(f"Day{day}", workload)

acwr = monitor.compute_acwr(acute_window=7, chronic_window=28)
print(f"ACWR: {acwr:.2f}")  # 1.62 (elevated risk if >1.5)

if monitor.detect_spike():
    print(f"⚠️ {monitor.recommend_load_adjustment()}")
    # "Moderate risk: Reduce volume by 15-20%"
```

#### 7.4 Comprehensive Health Report

```python
from injury_fatigue import monitor_player_health

health_report = monitor_player_health(
    player_id='WR_123',
    tracking_data=player_season_tracking,
    workload_history=recent_28_days_workload
)

print(f"Overall Risk: {health_report['risk_profile']['overall_risk']}")
print(f"ACWR: {health_report['workload']['acwr']:.2f}")

print("\nRisk Factors:")
for factor in health_report['risk_profile']['risk_factors']:
    print(f"  - {factor}")

print("\nRecommendations:")
for rec in health_report['risk_profile']['recommendations']:
    print(f"  - {rec}")

# Output:
# Overall Risk: Medium
# ACWR: 1.62
# Risk Factors:
#   - Velocity decay: 7.1%
#   - ACWR elevated: 1.62
# Recommendations:
#   - Monitor for fatigue; consider rest interval
#   - Moderate risk: Reduce volume by 15-20%
```

---

## 8. Integration Patterns

### Pattern 1: Scouting Report Pipeline

```python
def generate_scouting_report(player_id, opponent_id, game_data):
    # 1. Classify archetypes
    from player_archetypes import classify_player_archetype, generate_matchup_report
    
    wr_type, wr_prof = classify_player_archetype(stats, player_id, 'WR')
    db_type, db_prof = classify_player_archetype(stats, opponent_id, 'DB')
    
    # 2. Matchup analysis
    matchup = generate_matchup_report(wr_type, db_type, wr_prof, db_prof)
    
    # 3. Game plan
    from coaching_outputs import generate_game_plan_package
    plan = generate_game_plan_package(game_data, wr_type, db_type, coverage_probs)
    
    return {
        'matchup': matchup,
        'game_plan': plan
    }
```

### Pattern 2: In-Game Decision Support

```python
def live_throw_recommendation(current_frame, route_history):
    # 1. Real-time prediction
    from realtime_prediction import generate_realtime_recommendation
    
    rec = generate_realtime_recommendation(
        route_states=route_history,
        help_count_series=help_counts,
        current_frame=current_frame,
        model=model,
        timing_finder=finder
    )
    
    # 2. Explainability
    from explainability import generate_explanation_report
    
    explanation = generate_explanation_report(
        instance=route_history[current_frame].to_series(),
        prediction=rec['throw_probability'],
        predict_fn=model.predict,
        background_data=train_data,
        feature_distributions=dists
    )
    
    return {
        'action': rec['action'],
        'probability': rec['throw_probability'],
        'epa': rec['expected_epa'],
        'reasons': explanation['top_contributors']
    }
```

### Pattern 3: Health Monitoring Dashboard

```python
def weekly_health_update(player_id, week_data):
    # 1. Injury risk
    from injury_fatigue import monitor_player_health
    
    health = monitor_player_health(
        player_id,
        week_data['tracking'],
        week_data['workload_history']
    )
    
    # 2. Performance tracking
    from coaching_outputs import PerformanceTracker
    
    tracker = PerformanceTracker(player_id)
    for w in range(1, current_week + 1):
        tracker.add_weekly_stats(w, weekly_stats[w])
    
    perf_report = tracker.generate_performance_report()
    
    return {
        'health': health,
        'performance': perf_report,
        'alert': health['workload']['alert'] or 'Declining' in perf_report['trends'].values()
    }
```

---

## Quick Reference

### Import Cheat Sheet

```python
# Contextual
from contextual_features import extract_contextual_features, CoverageDetector, MotionAnalyzer

# Defensive
from defensive_context import DefenderQualityAdjuster, build_matchup_matrix

# Real-Time
from realtime_prediction import LiveProbabilityModel, generate_realtime_recommendation

# Explainability
from explainability import generate_explanation_report

# Archetypes
from player_archetypes import classify_player_archetype, MatchupAdvantageMatrix

# Coaching
from coaching_outputs import generate_game_plan_package, PreSnapReadGenerator

# Injury
from injury_fatigue import monitor_player_health
```

### Typical Workflow

1. **Load data** → tracking, plays, player stats
2. **Augment context** → `extract_contextual_features()`
3. **Classify players** → `classify_player_archetype()`
4. **Real-time prediction** → `generate_realtime_recommendation()`
5. **Explain** → `generate_explanation_report()`
6. **Game plan** → `generate_game_plan_package()`
7. **Monitor health** → `monitor_player_health()`

---

*For questions or issues, see main README.md or create a GitHub issue.*
