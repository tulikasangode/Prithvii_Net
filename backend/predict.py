"""
PrithviNet — Prediction Module
Uses scikit-learn LinearRegression + polynomial features for
AQI & noise forecasting.

Called by app.py — never run directly in production.
For charts: also exports matplotlib figures as base64 PNG.
"""

import numpy as np
from datetime import datetime, timedelta

try:
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import PolynomialFeatures
    from sklearn.pipeline import make_pipeline
    SKLEARN_OK = True
except ImportError:
    SKLEARN_OK = False

try:
    import matplotlib
    matplotlib.use("Agg")          # non-interactive backend
    import matplotlib.pyplot as plt
    import io, base64
    MPL_OK = True
except ImportError:
    MPL_OK = False


# ── AQI 24-hour forecast ─────────────────────────────────────────────────────

def forecast_aqi(history: list[float], horizon: int = 24) -> dict:
    """
    history : list of daily average AQI values (at least 7, ideally 30)
    horizon : hours to forecast (default 24)

    Returns:
    {
      labels: ["00:00", "01:00", ...],
      predicted: [float, ...],
      upper: [float, ...],          # +1 std dev
      lower: [float, ...],          # -1 std dev
      trend: "rising" | "falling" | "stable"
    }
    """
    if not SKLEARN_OK:
        return _fallback_aqi(history, horizon)

    # Use last value and trend to make hourly projection
    n = len(history)
    X = np.array(range(n)).reshape(-1, 1)
    y = np.array(history)

    # Polynomial degree 2 to capture curved trends
    model = make_pipeline(PolynomialFeatures(degree=2), LinearRegression())
    model.fit(X, y)

    # Predict next 24 hours (fractional days)
    future_X = np.array([n + i / 24 for i in range(horizon)]).reshape(-1, 1)
    preds = model.predict(future_X)

    # Residuals for uncertainty estimate
    residuals = y - model.predict(X)
    std = float(np.std(residuals))

    # Clamp to sensible range
    preds = np.clip(preds, 20, 500)

    now = datetime.now()
    labels = [(now + timedelta(hours=i)).strftime("%H:%M") for i in range(horizon)]

    trend = "rising" if preds[-1] > preds[0] + 5 else (
            "falling" if preds[-1] < preds[0] - 5 else "stable")

    return {
        "labels":    labels,
        "predicted": [round(float(v), 1) for v in preds],
        "upper":     [round(float(v) + std, 1) for v in preds],
        "lower":     [round(max(0, float(v) - std), 1) for v in preds],
        "trend":     trend
    }


def _fallback_aqi(history, horizon):
    """Simple moving average fallback when sklearn not available."""
    avg = sum(history[-7:]) / min(7, len(history))
    now = datetime.now()
    labels = [(now + timedelta(hours=i)).strftime("%H:%M") for i in range(horizon)]
    return {
        "labels":    labels,
        "predicted": [round(avg + (i * 0.3), 1) for i in range(horizon)],
        "upper":     [round(avg + 20, 1)] * horizon,
        "lower":     [round(max(0, avg - 20), 1)] * horizon,
        "trend":     "stable"
    }


# ── Noise 4-week forecast ─────────────────────────────────────────────────────

def forecast_noise(day_history: list[float], night_history: list[float],
                   horizon_weeks: int = 4) -> dict:
    """
    Returns 4-week forecast for day and night noise levels.
    {
      labels: ["Wk1 Day", "Wk1 Night", ...],
      day:    [float, ...],
      night:  [float, ...]
    }
    """
    def predict_series(hist, horizon):
        if not SKLEARN_OK or len(hist) < 3:
            avg = sum(hist[-4:]) / max(1, len(hist[-4:]))
            return [round(avg + np.random.uniform(-2, 2), 1) for _ in range(horizon)]
        n = len(hist)
        X = np.arange(n).reshape(-1, 1)
        y = np.array(hist)
        model = make_pipeline(PolynomialFeatures(degree=1), LinearRegression())
        model.fit(X, y)
        future = np.arange(n, n + horizon).reshape(-1, 1)
        preds = np.clip(model.predict(future), 20, 110)
        return [round(float(v), 1) for v in preds]

    day_pred   = predict_series(day_history, horizon_weeks)
    night_pred = predict_series(night_history, horizon_weeks)

    labels = []
    for w in range(1, horizon_weeks + 1):
        labels += [f"Wk{w} Day", f"Wk{w} Night"]

    # Interleave day/night
    day_out   = []
    night_out = []
    for i in range(horizon_weeks):
        day_out   += [day_pred[i], 0]
        night_out += [0, night_pred[i]]

    return {"labels": labels, "day": day_out, "night": night_out}


# ── Matplotlib chart export (optional, for server-side PNG) ──────────────────

def aqi_chart_png(history: list[float], region: str = "") -> str:
    """
    Returns a base64-encoded PNG of AQI trend + 24h forecast.
    Embed in HTML: <img src="data:image/png;base64,{result}">
    """
    if not MPL_OK:
        return ""

    forecast = forecast_aqi(history)
    days = [f"Day {i+1}" for i in range(len(history))]
    hours = forecast["labels"]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    fig.patch.set_facecolor("#e8f5f0")

    # Left: historical
    ax1 = axes[0]
    ax1.set_facecolor("#f0fdf4")
    ax1.plot(days, history, color="#0d6e4a", linewidth=2, marker="o",
             markersize=4, markerfacecolor="#fff")
    ax1.fill_between(days, history, alpha=0.1, color="#0d6e4a")
    ax1.set_title(f"Historical AQI — {region}", fontsize=11,
                  color="#0f2d1e", pad=8)
    ax1.set_xlabel("Day", color="#5a8a72", fontsize=9)
    ax1.set_ylabel("AQI", color="#5a8a72", fontsize=9)
    ax1.tick_params(colors="#5a8a72", labelsize=8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for sp in ax1.spines.values():
        sp.set_color("#b2e8d5")
    ax1.grid(color="#b2e8d5", linestyle="--", alpha=0.5)

    # Right: forecast
    ax2 = axes[1]
    ax2.set_facecolor("#f0fdf4")
    pred = forecast["predicted"]
    upper = forecast["upper"]
    lower = forecast["lower"]

    # Only show every 2nd label for clarity
    tick_labels = [h if i % 4 == 0 else "" for i, h in enumerate(hours)]

    ax2.plot(range(len(pred)), pred, color="#0d6e4a", linewidth=2,
             marker="o", markersize=3, markerfacecolor="#fff", label="Forecast")
    ax2.fill_between(range(len(pred)), lower, upper,
                     alpha=0.12, color="#0d6e4a", label="Uncertainty")
    ax2.axhline(y=150, color="#dc2626", linestyle="--", linewidth=1,
                alpha=0.7, label="Danger limit")
    ax2.axhline(y=100, color="#ca8a04", linestyle="--", linewidth=1,
                alpha=0.7, label="Warning limit")
    ax2.set_xticks(range(0, len(pred), 4))
    ax2.set_xticklabels(hours[::4], rotation=45, fontsize=7, color="#5a8a72")
    ax2.set_title(f"24-Hour AQI Forecast — {region}", fontsize=11,
                  color="#0f2d1e", pad=8)
    ax2.set_ylabel("AQI", color="#5a8a72", fontsize=9)
    ax2.tick_params(colors="#5a8a72", labelsize=8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for sp in ax2.spines.values():
        sp.set_color("#b2e8d5")
    ax2.grid(color="#b2e8d5", linestyle="--", alpha=0.5)
    ax2.legend(fontsize=8, framealpha=0.7)

    plt.tight_layout(pad=2)

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")
