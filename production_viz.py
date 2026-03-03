"""
Production Visualizations for NFL Route Analysis
==================================================
Creates publication-quality figures for the three key insights.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy.stats import gaussian_kde

# Set style
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")


def create_phantom_zone_viz(features_df, output_path):
    """
    Figure 1: The Phantom Zone
    
    2D scatter showing separation vs EPA with highlighted "phantom" region.
    """
    fig = plt.figure(figsize=(12, 8))
    
    # Define zones
    phantom = features_df[
        (features_df['min_separation'] < 2.0) &
        (features_df['epa'] > 0.5)
    ]
    regular_success = features_df[
        (features_df['min_separation'] >= 2.0) &
        (features_df['epa'] > 0.5)
    ]
    failures = features_df[features_df['epa'] <= 0]
    
    # Plot
    plt.scatter(failures['min_separation'], failures['epa'], 
               alpha=0.15, s=30, c='gray', label='Failure/Incompletion')
    plt.scatter(regular_success['min_separation'], regular_success['epa'],
               alpha=0.3, s=40, c='steelblue', label='Traditional Success')
    plt.scatter(phantom['min_separation'], phantom['epa'],
               alpha=0.6, s=60, c='crimson', edgecolors='darkred', 
               linewidths=1, label='Phantom Zone', zorder=10)
    
    # Highlight phantom zone
    plt.axvline(2.0, color='red', linestyle='--', linewidth=2, alpha=0.5)
    plt.axhline(0.5, color='red', linestyle='--', linewidth=2, alpha=0.5)
    
    # Add annotation
    plt.annotate('PHANTOM ZONE\n(Low Sep, High EPA)', 
                xy=(1.0, 1.5), fontsize=14, fontweight='bold',
                color='crimson', ha='center',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white', 
                         edgecolor='crimson', linewidth=2))
    
    plt.xlabel('Minimum Separation (yards)', fontsize=14, fontweight='bold')
    plt.ylabel('Expected Points Added (EPA)', fontsize=14, fontweight='bold')
    plt.title('The Phantom Zone: Winning in Tight Windows', 
             fontsize=16, fontweight='bold', pad=20)
    plt.legend(fontsize=11, loc='lower right')
    plt.grid(alpha=0.3)
    
    # Add stats
    stats_text = f\"Phantom Zone: {len(phantom)} plays ({len(phantom)/len(features_df)*100:.1f}%)\\n\" + \
                 f\"Mean EPA: {phantom['epa'].mean():.3f}\\n\" + \
                 f\"Mean Lean Efficiency: {phantom['lean_efficiency'].mean():.3f}\"
    plt.text(0.02, 0.98, stats_text, transform=plt.gca().transAxes,
            fontsize=10, verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f\"✓ Phantom Zone visualization saved to {output_path}\"


def create_roi_movement_viz(features_df, roi_results, output_path):
    """
    Figure 2: ROI of Movement
    
    Comparison of technique vs speed contribution to EPA.
    """
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    
    # Left: Correlation comparison
    technique_features = ['lean_efficiency', 'control_efficiency', 
                         'efficiency_ratio', 'alignment']
    speed_features = ['avg_speed_wr', 'max_speed_wr']
    
    tech_r2 = [roi_results['correlations'][f]['r_squared'] 
               for f in technique_features if f in roi_results['correlations']]
    speed_r2 = [roi_results['correlations'][f]['r_squared']
                for f in speed_features if f in roi_results['correlations']]
    
    x = np.arange(len(tech_r2))
    width = 0.35
    
    axes[0].bar(x - width/2, tech_r2, width, label='Technique Features', 
               color='crimson', alpha=0.7)
    axes[0].bar([len(tech_r2)], [np.mean(speed_r2)], width*2, 
               label='Speed (avg)', color='steelblue', alpha=0.7)
    
    axes[0].set_ylabel('R² with EPA', fontsize=13, fontweight='bold')
    axes[0].set_title('Feature Importance: Technique vs Speed', 
                     fontsize=14, fontweight='bold')
    axes[0].set_xticks(list(x) + [len(tech_r2)])
    axes[0].set_xticklabels([f.replace('_', ' ').title() for f in technique_features] + ['Speed'], 
                           rotation=45, ha='right')
    axes[0].legend()
    axes[0].grid(axis='y', alpha=0.3)
    
    # Right: Marginal EPA gain by percentile
    for feat in ['lean_efficiency', 'avg_speed_wr']:
        if feat in features_df.columns:
            # Bin into percentiles
            features_df[f'{feat}_pctl'] = pd.qcut(features_df[feat], q=10, labels=False, duplicates='drop')
            
            pctl_epa = features_df.groupby(f'{feat}_pctl')['epa'].mean()
            
            label = 'Technique (Lean Efficiency)' if feat == 'lean_efficiency' else 'Raw Speed'
            color = 'crimson' if feat == 'lean_efficiency' else 'steelblue'
            marker = 'o' if feat == 'lean_efficiency' else 's'
            
            axes[1].plot(pctl_epa.index * 10, pctl_epa.values, 
                        marker=marker, linewidth=2.5, markersize=8,
                        label=label, color=color, alpha=0.8)
    
    axes[1].set_xlabel('Percentile', fontsize=13, fontweight='bold')
    axes[1].set_ylabel('Mean EPA', fontsize=13, fontweight='bold')
    axes[1].set_title('Marginal EPA Gain by Percentile', fontsize=14, fontweight='bold')
    axes[1].legend(fontsize=11)
    axes[1].grid(alpha=0.3)
    
    # Add annotation
    advantage = roi_results['technique_advantage']
    axes[1].text(0.05, 0.95, f'Technique Advantage: {advantage:.1f}x',
                transform=axes[1].transAxes, fontsize=12, fontweight='bold',
                verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.5))
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f\"✓ ROI of Movement visualization saved to {output_path}\")


def create_limit_of_control_viz(features_df, output_path, mu=0.65, g=9.81):
    \"\"\"
    Figure 3: Limit of Control
    
    Shows theoretical friction boundary vs actual player trajectories.
    \"\"\"
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    
    # Left: Theoretical boundary
    speeds = np.linspace(0, 12, 100)  # yards/s
    curvatures = np.linspace(0.1, 3, 100)  # rad/s
    
    Speed, Curv = np.meshgrid(speeds, curvatures)
    
    # Convert speed to m/s
    Speed_ms = Speed * 0.9144
    
    # Max radius for given curvature
    Radius = Speed_ms / Curv
    
    # Friction limit: v_max = sqrt(mu * g * r)
    V_max = np.sqrt(mu * g * Radius)
    V_max_yards = V_max / 0.9144
    
    # Efficiency
    Efficiency = Speed / V_max_yards
    
    # Plot
    contour = axes[0].contourf(Speed, Curv, Efficiency, 
                               levels=20, cmap='RdYlGn_r', alpha=0.8)
    axes[0].contour(Speed, Curv, Efficiency, levels=[1.0], 
                   colors='red', linewidths=3, linestyles='--')
    
    cbar = plt.colorbar(contour, ax=axes[0])
    cbar.set_label('Control Efficiency', fontsize=12, fontweight='bold')
    
    axes[0].set_xlabel('Speed (yards/s)', fontsize=13, fontweight='bold')
    axes[0].set_ylabel('Turn Sharpness (rad/s)', fontsize=13, fontweight='bold')
    axes[0].set_title('Theoretical Limit of Control\\n(Friction Boundary)', 
                     fontsize=14, fontweight='bold')
    
    # Add annotation
    axes[0].text(0.5, 0.95, f'μ = {mu} (turf friction)',
                transform=axes[0].transAxes, fontsize=11,
                verticalalignment='top', ha='center',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    # Right: Player distribution
    if 'control_efficiency' in features_df.columns:
        control_eff = features_df['control_efficiency'].dropna()
        
        # Histogram
        axes[1].hist(control_eff, bins=50, color='steelblue', 
                    alpha=0.6, edgecolor='black')
        
        # Add vertical lines for key percentiles
        axes[1].axvline(control_eff.median(), color='red', 
                       linestyle='--', linewidth=2, label='Median')
        axes[1].axvline(1.0, color='darkred', linestyle='-', 
                       linewidth=3, alpha=0.7, label='Theoretical Limit')
        
        axes[1].set_xlabel('Control Efficiency', fontsize=13, fontweight='bold')
        axes[1].set_ylabel('Number of Plays', fontsize=13, fontweight='bold')
        axes[1].set_title('Player Distribution Relative to Limit', 
                         fontsize=14, fontweight='bold')
        axes[1].legend(fontsize=11)
        axes[1].grid(axis='y', alpha=0.3)
        
        # Stats
        pct_near = ((control_eff > 0.85) & (control_eff < 1.15)).sum() / len(control_eff) * 100
        pct_above = (control_eff > 1.1).sum() / len(control_eff) * 100
        
        stats_text = f\"Near Limit (85-115%): {pct_near:.1f}%\\n\" + \
                     f\"Above Limit (>110%): {pct_above:.1f}%\\n\" + \
                     f\"Median: {control_eff.median():.3f}\"
        axes[1].text(0.98, 0.98, stats_text, transform=axes[1].transAxes,
                    fontsize=10, verticalalignment='top', ha='right',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f\"✓ Limit of Control visualization saved to {output_path}\")


def create_3d_manifold_viz(features_df, output_path):
    \"\"\"
    Interactive 3D visualization of the separation manifold.
    \"\"\"
    fig = go.Figure(data=[go.Scatter3d(
        x=features_df['max_sep_gain'],
        y=features_df['lean_efficiency'],
        z=features_df['recovery_eff'],
        mode='markers',
        marker=dict(
            size=3,
            color=features_df['epa'],
            colorscale='RdBu',
            showscale=True,
            colorbar=dict(title=\"EPA\"),
            opacity=0.6
        ),
        text=features_df['route_of_targeted_receiver_wr'],
        hovertemplate='<b>%{text}</b><br>' +
                     'Sep Gain: %{x:.2f}<br>' +
                     'Lean Eff: %{y:.2f}<br>' +
                     'Recovery: %{z:.2f}<br>' +
                     '<extra></extra>'
    )])
    
    fig.update_layout(
        title='The Separation Manifold: Physics vs Outcome',
        scene=dict(
            xaxis_title='Separation Gain (yds)',
            yaxis_title='Lean Efficiency',
            zaxis_title='Recovery Efficiency',
            camera=dict(eye=dict(x=1.5, y=1.5, z=1.3))
        ),
        width=1000,
        height=800,
        template='plotly_white'
    )
    
    fig.write_html(output_path)
    print(f\"✓ 3D manifold visualization saved to {output_path}\")


# ============================================================================
# USAGE
# ============================================================================

if __name__ == \"__main__\":
    print(\"Production Visualization Module\")
    print(\"Use create_phantom_zone_viz(), create_roi_movement_viz(), etc.\")
