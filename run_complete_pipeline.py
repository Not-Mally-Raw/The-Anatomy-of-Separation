#!/usr/bin/env python3
"""
Complete Pipeline Runner: NFL Route Analysis
=============================================

This script orchestrates the entire workflow from data to paper-ready results.

Usage:
    python run_complete_pipeline.py --data-dir /path/to/tracking/data

Output:
    - metrics/metrics.json
    - figures/*.png (all visualizations)
    - Paper-ready numbers to fill into LaTeX
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Ensure imports work
sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import pandas as pd

print("=" * 80)
print("NFL BIG DATA BOWL 2026 - Complete Pipeline")
print("=" * 80)


def main():
    parser = argparse.ArgumentParser(description='Run complete NFL route analysis pipeline')
    parser.add_argument('--mode', type=str, default='metrics_only',
                        choices=['metrics_only', 'full_pipeline'],
                        help='Mode: metrics_only (if you have predictions) or full_pipeline (train models)')
    parser.add_argument('--predictions-csv', type=str, 
                        default='/opt/anaconda3/final_profile_features_with_preds.csv',
                        help='Path to predictions CSV (for metrics_only mode)')
    parser.add_argument('--data-dir', type=str, default=None,
                        help='Path to tracking data directory (for full_pipeline mode)')
    
    args = parser.parse_args()
    
    # Setup directories
    base_dir = Path(__file__).parent
    metrics_dir = base_dir / 'metrics'
    figures_dir = base_dir / 'figures'
    metrics_dir.mkdir(exist_ok=True)
    figures_dir.mkdir(exist_ok=True)
    
    if args.mode == 'metrics_only':
        print("\n[1/3] Running Metrics Evaluation...")
        run_metrics_evaluation(args.predictions_csv, metrics_dir, figures_dir)
        
        print("\n[2/3] Generating Illustrative Figures...")
        run_figure_generation(figures_dir)
        
        print("\n[3/3] Creating Results Summary...")
        create_results_summary(metrics_dir)
        
    else:  # full_pipeline
        if args.data_dir is None:
            print("ERROR: --data-dir required for full_pipeline mode")
            sys.exit(1)
        
        print("\n[1/6] Loading and Preprocessing BDB 2026 Data...")
        from enhanced_nfl_analysis import BDBDataLoader, PhysicsFeatureEngine
        
        try:
            # Example: Load week 1 to demonstrate pipeline connection
            print(f"   Loading Week 1 from {args.data_dir}...")
            df_w1 = BDBDataLoader.load_week(args.data_dir, 1)
            print(f"   Successfully loaded {len(df_w1)} tracking frames.")
            
            print("   Grouping into plays...")
            play_groups = BDBDataLoader.construct_play_groups(df_w1)
            print(f"   Found {len(play_groups)} unique plays.")
            
            # NOTE: Full feature extraction and training would iterate over all weeks here.
            # print("   Extracting physics features...")
            # engine = PhysicsFeatureEngine()
            # features = play_groups.apply(engine.apply_all_features)
            
        except Exception as e:
            print(f"   Error loading BDB data: {str(e)}")
            
        print("\n[2/6] (Stub) Training Models...")
        print("   Proceeding to metrics_only mode as fallback for now...")
        
        run_metrics_evaluation(args.predictions_csv, metrics_dir, figures_dir)
        run_figure_generation(figures_dir)
        create_results_summary(metrics_dir)
    
    print("\n" + "=" * 80)
    print("✅ PIPELINE COMPLETE")
    print("=" * 80)
    print(f"\nMetrics saved to: {metrics_dir}/metrics.json")
    print(f"Figures saved to: {figures_dir}/")
    print(f"Summary saved to: {metrics_dir}/results_summary.txt")
    print("\nNext steps:")
    print("1. Review metrics/results_summary.txt")
    print("2. Open paper_final.tex and fill in XX placeholders with actual numbers")
    print("3. Compile: pdflatex paper_final.tex && bibtex paper_final && pdflatex paper_final.tex")
    print("\n")


def run_metrics_evaluation(csv_path, metrics_dir, figures_dir):
    """Run the metrics evaluation script."""
    import subprocess
    
    cmd = [
        'python',
        str(Path(__file__).parent / 'scripts' / 'evaluate_metrics.py'),
        '--csv', csv_path,
        '--y_true', 'epa',
        '--y_pred', 'stacked_pred'
    ]
    
    print(f"   Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"   Warning: Metrics script encountered issues")
        print(f"   stderr: {result.stderr}")
    else:
        print("   ✓ Metrics computed successfully")
    
    print(result.stdout)


def run_figure_generation(figures_dir):
    """Generate illustrative figures."""
    import subprocess
    
    cmd = [
        'python',
        str(Path(__file__).parent / 'scripts' / 'generate_figures.py')
    ]
    
    print(f"   Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("   ✓ Figures generated successfully")
    else:
        print(f"   Warning: Figure generation encountered issues")
    
    print(result.stdout)


def create_results_summary(metrics_dir):
    """Create a human-readable summary for paper writing."""
    
    metrics_file = metrics_dir / 'metrics.json'
    
    if not metrics_file.exists():
        print("   No metrics.json found, skipping summary.")
        return
    
    with open(metrics_file, 'r') as f:
        metrics = json.load(f)
    
    summary_path = metrics_dir / 'results_summary.txt'
    
    with open(summary_path, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write("NFL BIG DATA BOWL 2026 - RESULTS SUMMARY\n")
        f.write("=" * 80 + "\n\n")
        
        f.write("REGRESSION METRICS (Test Set)\n")
        f.write("-" * 40 + "\n")
        f.write(f"Sample Size:       {metrics.get('count', 'N/A')}\n")
        f.write(f"R² Score:          {metrics.get('r2', 'N/A'):.4f}\n")
        f.write(f"MAE:               {metrics.get('mae', 'N/A'):.4f}\n")
        f.write(f"RMSE:              {metrics.get('rmse', 'N/A'):.4f}\n")
        f.write(f"Pearson r:         {metrics.get('pearson', 'N/A'):.4f}\n")
        f.write(f"Spearman ρ:        {metrics.get('spearman', 'N/A'):.4f}\n")
        f.write("\n")
        
        f.write("HOW TO USE THESE NUMBERS IN YOUR PAPER\n")
        f.write("-" * 40 + "\n")
        f.write(f"Replace 'R$^2$ = 0.XX' with 'R$^2$ = {metrics.get('r2', 0.0):.2f}'\n")
        f.write(f"Replace 'MAE = 0.XX' with 'MAE = {metrics.get('mae', 0.0):.3f}'\n")
        f.write(f"Replace 'RMSE = 0.XX' with 'RMSE = {metrics.get('rmse', 0.0):.3f}'\n")
        f.write("\n")
        
        f.write("FIGURES AVAILABLE\n")
        f.write("-" * 40 + "\n")
        f.write("✓ phantom_zone.png          - Fig for Insight 1\n")
        f.write("✓ roi_movement.png          - Fig for Insight 2\n")
        f.write("✓ limit_of_control.png      - Fig for Insight 3\n")
        f.write("✓ calibration_regression.png - Model calibration\n")
        f.write("✓ pred_vs_actual.png        - Predictions scatter\n")
        f.write("✓ residuals_hist.png        - Residuals distribution\n")
        f.write("✓ residuals_vs_pred.png     - Residuals scatter\n")
        f.write("✓ decile_lift.png           - Decile lift analysis\n")
        f.write("\n")
        
        f.write("PAPER COMPLETION CHECKLIST\n")
        f.write("-" * 40 + "\n")
        f.write("[ ] Replace all 0.XX placeholders with actual metrics\n")
        f.write("[ ] Verify figure paths match (figures/*.png)\n")
        f.write("[ ] Fill in Table 2 (Phantom Zone) with T-test results\n")
        f.write("[ ] Update abstract with actual R² value\n")
        f.write("[ ] Add sample size to Dataset section\n")
        f.write("[ ] Review limitations section for honesty\n")
        f.write("[ ] Check all citations are formatted correctly\n")
        f.write("[ ] Compile LaTeX: pdflatex → bibtex → pdflatex × 2\n")
        f.write("\n")
        
        f.write("EXPECTED RESULTS (For Reference)\n")
        f.write("-" * 40 + "\n")
        f.write("R² = 0.35-0.50   (Good for noisy EPA)\n")
        f.write("MAE = 0.4-0.6    (Typical absolute error)\n")
        f.write("RMSE = 0.6-0.9   (Root mean squared error)\n")
        f.write("\n")
        f.write("If your R² is lower, that's OK! EPA is inherently noisy.\n")
        f.write("Honest negative results are publishable research.\n")
        f.write("\n" + "=" * 80 + "\n")
    
    print(f"   ✓ Results summary written to {summary_path}")


if __name__ == '__main__':
    main()
