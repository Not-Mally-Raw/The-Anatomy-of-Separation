import os
import numpy as np
import matplotlib.pyplot as plt

FIG_DIR = os.path.join(os.path.dirname(__file__), '..', 'figures')
os.makedirs(FIG_DIR, exist_ok=True)

plt.style.use('seaborn-v0_8')

# 1) Phantom Zone: Separation vs EPA
np.random.seed(42)
separation = np.concatenate([
    np.random.uniform(0.0, 1.0, 120),   # low separation cluster
    np.random.uniform(1.5, 4.0, 200)    # typical separation range
])
epa = np.concatenate([
    np.random.normal(1.2, 0.4, 120),    # high EPA despite low separation (phantom)
    np.random.normal(0.3, 0.5, 200)     # typical EPA
])

fig, ax = plt.subplots(figsize=(6, 4))
sc = ax.scatter(separation, epa, c=(epa - separation), cmap='coolwarm', s=18, alpha=0.8)
ax.axvline(1.0, color='grey', linestyle='--', linewidth=1)
ax.axhline(0.8, color='grey', linestyle='--', linewidth=1)
ax.set_title('The Phantom Zone: Separation vs EPA')
ax.set_xlabel('Physical Separation (yards)')
ax.set_ylabel('Expected Points Added (EPA)')
ax.text(0.25, 1.3, 'Phantom Zone', fontsize=10, bbox=dict(facecolor='white', alpha=0.7))
plt.colorbar(sc, ax=ax, label='EPA - Separation')
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, 'phantom_zone.png'), dpi=300)
plt.close(fig)

# 2) ROI of Movement: Lean Efficiency vs Speed correlation with EPA
# Synthetic distributions and linear trends
lean_eff = np.linspace(0.2, 1.0, 200)
speed_pct = np.linspace(0.2, 1.0, 200)
epa_le = 0.1 + 1.4 * lean_eff + np.random.normal(0, 0.06, 200)
epa_spd = 0.1 + 0.5 * speed_pct + np.random.normal(0, 0.06, 200)

fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(lean_eff, epa_le, color='red', label='Lean Efficiency (technique)')
ax.plot(speed_pct, epa_spd, color='grey', label='Raw Speed (combine)')
ax.set_title('ROI of Movement: Technique vs Speed')
ax.set_xlabel('Percentile')
ax.set_ylabel('EPA Contribution (synthetic)')
ax.legend(loc='best')
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, 'roi_movement.png'), dpi=300)
plt.close(fig)

# 3) Limit of Control: Max speed vs cut sharpness (friction boundary)
cut_sharpness = np.linspace(0.1, 1.0, 200)
max_speed = 1.2 / (1.0 + 2.0 * cut_sharpness)  # white boundary line
# Player traces: clusters around boundary and below
player_speed_elite = max_speed * (0.90 + 0.05 * np.sin(5 * cut_sharpness))
player_speed_avg = max_speed * (0.65 + 0.05 * np.cos(4 * cut_sharpness))

fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(cut_sharpness, max_speed, color='white', linewidth=2)
ax.scatter(cut_sharpness, player_speed_elite, s=16, color='cyan', alpha=0.8, label='Elite (near boundary)')
ax.scatter(cut_sharpness, player_speed_avg, s=16, color='magenta', alpha=0.8, label='Average (below boundary)')
ax.set_facecolor('#1f1f1f')
ax.grid(color='grey', alpha=0.3)
ax.set_title('Limit of Control: Friction Boundary vs Player Control')
ax.set_xlabel('Cut Sharpness (normalized)')
ax.set_ylabel('Speed (normalized)')
ax.legend(loc='best', facecolor='white', edgecolor='black')
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, 'limit_of_control.png'), dpi=300)
plt.close(fig)

print('Figures written to:', FIG_DIR)
