import os
import json
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

plt.style.use('seaborn-v0_8')

FIG_DIR = os.path.join(os.path.dirname(__file__), '..', 'figures')
OUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'metrics')
os.makedirs(FIG_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)


def r2_score_np(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    sst = np.sum((y_true - np.mean(y_true)) ** 2)
    sse = np.sum((y_true - y_pred) ** 2)
    if sst == 0:
        return float('nan')
    return 1.0 - sse / sst


def pearson_corr(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    if np.std(y_true) == 0 or np.std(y_pred) == 0:
        return float('nan')
    return float(np.corrcoef(y_true, y_pred)[0, 1])


def spearman_corr(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    # Use pandas rank for Spearman
    yt_rank = pd.Series(y_true).rank(method='average').to_numpy()
    yp_rank = pd.Series(y_pred).rank(method='average').to_numpy()
    return pearson_corr(yt_rank, yp_rank)


def decile_lift(df: pd.DataFrame, y_true_col: str, y_pred_col: str) -> pd.DataFrame:
    # Bin predictions into deciles
    try:
        df['decile'] = pd.qcut(df[y_pred_col], 10, labels=False, duplicates='drop')
    except ValueError:
        # If insufficient unique values, fall back to quantiles with fewer bins
        bins = min(5, df[y_pred_col].nunique())
        df['decile'] = pd.qcut(df[y_pred_col], bins, labels=False, duplicates='drop')
    overall_mean = df[y_true_col].mean()
    lift = df.groupby('decile')[y_true_col].mean().to_frame('mean_actual')
    lift['lift'] = lift['mean_actual'] / overall_mean if overall_mean != 0 else np.nan
    lift.reset_index(inplace=True)
    return lift


def plot_pred_vs_actual(y_true: np.ndarray, y_pred: np.ndarray, path: str):
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(y_pred, y_true, s=16, alpha=0.7)
    minv = float(min(np.min(y_true), np.min(y_pred)))
    maxv = float(max(np.max(y_true), np.max(y_pred)))
    ax.plot([minv, maxv], [minv, maxv], 'k--', linewidth=1)
    ax.set_title('Predicted vs Actual EPA')
    ax.set_xlabel('Predicted EPA')
    ax.set_ylabel('Actual EPA')
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def plot_residuals(y_true: np.ndarray, y_pred: np.ndarray, path_hist: str, path_scatter: str):
    residuals = y_true - y_pred
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist(residuals, bins=30, color='steelblue', alpha=0.85)
    ax.set_title('Residuals Histogram (Actual - Pred)')
    ax.set_xlabel('Residual')
    ax.set_ylabel('Count')
    fig.tight_layout()
    fig.savefig(path_hist, dpi=300)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(y_pred, residuals, s=16, alpha=0.7)
    ax.axhline(0, color='k', linestyle='--', linewidth=1)
    ax.set_title('Residuals vs Predicted')
    ax.set_xlabel('Predicted EPA')
    ax.set_ylabel('Residual (Actual - Pred)')
    fig.tight_layout()
    fig.savefig(path_scatter, dpi=300)
    plt.close(fig)


def plot_calibration(df: pd.DataFrame, y_true_col: str, y_pred_col: str, path: str):
    # Regression calibration via binning
    try:
        df['cal_bin'] = pd.qcut(df[y_pred_col], 10, labels=False, duplicates='drop')
    except ValueError:
        bins = min(5, df[y_pred_col].nunique())
        df['cal_bin'] = pd.qcut(df[y_pred_col], bins, labels=False, duplicates='drop')
    cal = df.groupby('cal_bin').agg(
        mean_pred=(y_pred_col, 'mean'),
        mean_actual=(y_true_col, 'mean'),
        count=(y_true_col, 'size')
    ).reset_index()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(cal['mean_pred'], cal['mean_actual'], 'o-', color='darkorange', label='Binned means')
    lo = min(cal['mean_pred'].min(), cal['mean_actual'].min())
    hi = max(cal['mean_pred'].max(), cal['mean_actual'].max())
    ax.plot([lo, hi], [lo, hi], 'k--', label='Ideal')
    ax.set_title('Calibration Plot (Regression)')
    ax.set_xlabel('Mean Predicted EPA (bin)')
    ax.set_ylabel('Mean Actual EPA (bin)')
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def plot_decile_lift(lift_df: pd.DataFrame, path: str):
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(lift_df['decile'].astype(str), lift_df['lift'], color='slateblue', alpha=0.85)
    ax.set_title('Decile Lift (Actual EPA / Overall Mean)')
    ax.set_xlabel('Prediction Decile')
    ax.set_ylabel('Lift')
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description='Evaluate regression metrics for EPA predictions.')
    parser.add_argument('--csv', type=str, default='/opt/anaconda3/final_profile_features_with_preds.csv',
                        help='Path to CSV with columns for y_true and y_pred.')
    parser.add_argument('--y_true', type=str, default='epa', help='Column name for ground-truth EPA.')
    parser.add_argument('--y_pred', type=str, default='stacked_pred', help='Column name for predicted EPA.')
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    y_true_col = args.y_true
    y_pred_col = args.y_pred

    if y_pred_col not in df.columns:
        fallback = 'lgb_oof'
        if fallback in df.columns:
            print(f'[warn] {y_pred_col} not found. Falling back to {fallback}.')
            y_pred_col = fallback
        else:
            raise ValueError(f'Prediction column {y_pred_col} not found and no fallback available.')

    if y_true_col not in df.columns:
        raise ValueError(f'Truth column {y_true_col} not found in CSV.')

    y_true = df[y_true_col].to_numpy(dtype=float)
    y_pred = df[y_pred_col].to_numpy(dtype=float)

    mse = float(np.mean((y_pred - y_true) ** 2))
    mae = float(np.mean(np.abs(y_pred - y_true)))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score_np(y_true, y_pred))
    pear = float(pearson_corr(y_true, y_pred))
    spear = float(spearman_corr(y_true, y_pred))

    # Plots
    plot_pred_vs_actual(y_true, y_pred, os.path.join(FIG_DIR, 'pred_vs_actual.png'))
    plot_residuals(y_true, y_pred, os.path.join(FIG_DIR, 'residuals_hist.png'), os.path.join(FIG_DIR, 'residuals_vs_pred.png'))
    plot_calibration(df.copy(), y_true_col, y_pred_col, os.path.join(FIG_DIR, 'calibration_regression.png'))
    lift_df = decile_lift(df.copy(), y_true_col, y_pred_col)
    plot_decile_lift(lift_df, os.path.join(FIG_DIR, 'decile_lift.png'))

    metrics = {
        'count': int(len(y_true)),
        'mse': mse,
        'mae': mae,
        'rmse': rmse,
        'r2': r2,
        'pearson': pear,
        'spearman': spear,
    }

    out_path = os.path.join(OUT_DIR, 'metrics.json')
    with open(out_path, 'w') as f:
        json.dump(metrics, f, indent=2)

    print('Metrics summary:', json.dumps(metrics, indent=2))
    print('Wrote plots to:', FIG_DIR)
    print('Wrote metrics to:', out_path)


if __name__ == '__main__':
    main()
