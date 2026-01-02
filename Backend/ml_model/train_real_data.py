import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import accuracy_score, roc_auc_score
import pickle
import os
from datetime import datetime, timedelta
import yfinance as yf


# =========================================================
# Download real stock data
# =========================================================
def download_real_stock_data(symbol="AAPL", years=2):
    print(f"Downloading {years} years of real {symbol} data...")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=365 * years)

    df = yf.download(symbol, start=start_date, end=end_date, progress=False)

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] for c in df.columns]

    required_cols = ["Open", "High", "Low", "Close", "Volume"]
    if not all(c in df.columns for c in required_cols):
        raise ValueError("Missing required OHLCV columns")

    print(f"✅ Rows: {len(df)} | From {df.index[0].date()} → {df.index[-1].date()}")
    return df


# =========================================================
# Feature Engineering
# =========================================================
def create_features(df, target_days=5):
    df = df.copy()

    df["Returns"] = df["Close"].pct_change()

    df["MA_5"] = df["Close"].rolling(5).mean()
    df["MA_20"] = df["Close"].rolling(20).mean()

    df["Volatility"] = df["Returns"].rolling(20).std()

    df["Volume_MA"] = df["Volume"].rolling(20).mean()
    df["Volume_Ratio"] = df["Volume"] / df["Volume_MA"]

    df["High_Low_Pct"] = (df["High"] - df["Low"]) / df["Low"] * 100
    df["Close_Open_Pct"] = (df["Close"] - df["Open"]) / df["Open"] * 100

    for lag in [1, 2, 3]:
        df[f"Close_Lag_{lag}"] = df["Close"].shift(lag)

    # Target: price increase after N days (direction)
    df["Target"] = (df["Close"].shift(-target_days) > df["Close"]).astype(int)

    df.dropna(inplace=True)
    return df


# =========================================================
# Training with TimeSeries Cross Validation
# =========================================================
def train_model_with_cv(symbol="AAPL", years=2):
    df = download_real_stock_data(symbol, years)

    print("\n🔧 Creating features...")
    df = create_features(df)

    feature_columns = [
        "Open", "High", "Low", "Close", "Volume",
        "Returns", "MA_5", "MA_20", "Volatility",
        "Volume_MA", "Volume_Ratio",
        "High_Low_Pct", "Close_Open_Pct",
        "Close_Lag_1", "Close_Lag_2", "Close_Lag_3"
    ]

    X = df[feature_columns].values
    y = df["Target"].values

    print(f"Samples: {len(X)} | Positives: {y.sum()} | Negatives: {len(y)-y.sum()}")

    # =====================================================
    # TimeSeries Cross Validation
    # =====================================================
    tscv = TimeSeriesSplit(n_splits=5)

    cv_train_scores = []
    cv_val_scores = []
    cv_auc_scores = []

    print("\n📊 Running TimeSeries Cross-Validation...\n")

    for fold, (train_idx, val_idx) in enumerate(tscv.split(X), 1):
        X_train, X_val = X[train_idx], X[val_idx]
        y_train, y_val = y[train_idx], y[val_idx]

        model = xgb.XGBClassifier(
            n_estimators=400,
            max_depth=5,
            learning_rate=0.03,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            tree_method="hist",
            eval_metric="logloss"
        )

        model.fit(X_train, y_train)

        train_pred = model.predict(X_train)
        val_pred = model.predict(X_val)

        train_acc = accuracy_score(y_train, train_pred)
        val_acc = accuracy_score(y_val, val_pred)

        val_probs = model.predict_proba(X_val)[:, 1]
        val_auc = roc_auc_score(y_val, val_probs)

        cv_train_scores.append(train_acc)
        cv_val_scores.append(val_acc)
        cv_auc_scores.append(val_auc)

        print(
            f"Fold {fold} | "
            f"Train Acc: {train_acc:.4f} | "
            f"Val Acc: {val_acc:.4f} | "
            f"AUC: {val_auc:.4f}"
        )

    print("\n📈 CV Summary")
    print(f"Mean Train Acc: {np.mean(cv_train_scores):.4f}")
    print(f"Mean Val Acc  : {np.mean(cv_val_scores):.4f}")
    print(f"Mean AUC      : {np.mean(cv_auc_scores):.4f}")

    # =====================================================
    # Train final model on all data
    # =====================================================
    final_model = xgb.XGBClassifier(
        n_estimators=400,
        max_depth=5,
        learning_rate=0.03,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        tree_method="hist",
        eval_metric="logloss"
    )

    final_model.fit(X, y)

    # =====================================================
    # Save model + metadata
    # =====================================================
    os.makedirs("ml_model", exist_ok=True)

    model_path = f"ml_model/{symbol.lower()}_xgb_model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(final_model, f)

    with open("ml_model/feature_columns.pkl", "wb") as f:
        pickle.dump(feature_columns, f)

    print(f"\n✅ Model saved to: {model_path}")

    # =====================================================
    # Save experiment results
    # =====================================================
    results_row = {
        "timestamp": datetime.now().isoformat(),
        "symbol": symbol,
        "rows": len(df),
        "cv_train_mean": np.mean(cv_train_scores),
        "cv_val_mean": np.mean(cv_val_scores),
        "cv_auc_mean": np.mean(cv_auc_scores),
        "n_splits": 5,
        "n_estimators": 400,
        "max_depth": 5,
        "learning_rate": 0.03,
        "subsample": 0.8,
        "colsample_bytree": 0.8
    }

    results_df = pd.DataFrame([results_row])

    csv_path = "model_results.csv"
    if os.path.exists(csv_path):
        results_df.to_csv(csv_path, mode="a", header=False, index=False)
    else:
        results_df.to_csv(csv_path, index=False)

    print("📁 Experiment results saved to model_results.csv")

    # =====================================================
    # Feature importance
    # =====================================================
    importance = pd.DataFrame({
        "Feature": feature_columns,
        "Importance": final_model.feature_importances_
    }).sort_values("Importance", ascending=False)

    print("\n🎯 Top 10 Feature Importances:")
    print(importance.head(10).to_string(index=False))

    return final_model, feature_columns


# =========================================================
# Run
# =========================================================
if __name__ == "__main__":
    try:
        model, features = train_model_with_cv(symbol="AAPL", years=2)
        print("\n🎉 Training completed successfully.")
    except Exception as e:
        print("\n❌ Error during training:")
        import traceback
        traceback.print_exc()