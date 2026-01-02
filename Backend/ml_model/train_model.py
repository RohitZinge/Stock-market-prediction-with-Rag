import yfinance as yf
import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error
import matplotlib.pyplot as plt
import pickle
import os

def download_stock_data(symbol="AAPL", period="1y", interval="1d"):
    """Download stock data from Yahoo Finance"""
    print(f"Downloading {symbol} data...")
    stock = yf.Ticker(symbol)
    df = stock.history(period=period, interval=interval)
    
    if df.empty:
        raise ValueError(f"No data found for {symbol}")
    
    print(f"Downloaded {len(df)} days of data")
    return df

def create_features(df, target_days=5):
    """Create features for stock prediction"""
    print("Creating features...")
    
    # Basic features
    df = df.copy()
    
    # Price features
    df['Returns'] = df['Close'].pct_change()
    df['MA_5'] = df['Close'].rolling(window=5).mean()
    df['MA_20'] = df['Close'].rolling(window=20).mean()
    df['MA_50'] = df['Close'].rolling(window=50).mean()
    df['Volatility'] = df['Returns'].rolling(window=20).std()
    
    # Volume features
    df['Volume_MA'] = df['Volume'].rolling(window=5).mean()
    df['Volume_Ratio'] = df['Volume'] / df['Volume_MA']
    
    # Technical indicators
    df['High_Low_Pct'] = (df['High'] - df['Low']) / df['Close'] * 100
    df['Close_Open_Pct'] = (df['Close'] - df['Open']) / df['Open'] * 100
    
    # Lag features
    for lag in [1, 2, 3, 5]:
        df[f'Close_Lag_{lag}'] = df['Close'].shift(lag)
        df[f'Volume_Lag_{lag}'] = df['Volume'].shift(lag)
    
    # Target: Future price (5 days ahead)
    df['Target'] = df['Close'].shift(-target_days)
    
    # Drop NaN values
    df = df.dropna()
    
    print(f"Created {len(df.columns)} features")
    return df

def train_xgboost_model(df, test_size=0.2):
    """Train XGBoost model on the data"""
    print("Training XGBoost model...")
    
    # Feature selection
    feature_columns = [col for col in df.columns if col not in ['Target', 'Date', 'Dividends', 'Stock Splits']]
    X = df[feature_columns]
    y = df['Target']
    
    # Train-test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, shuffle=False
    )
    
    # XGBoost parameters
    params = {
        'n_estimators': 100,
        'max_depth': 6,
        'learning_rate': 0.1,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
        'random_state': 42,
        'n_jobs': -1
    }
    
    # Create and train model
    model = xgb.XGBRegressor(**params)
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False
    )
    
    # Predictions
    y_pred = model.predict(X_test)
    
    # Calculate metrics
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100
    
    print(f"\nModel Performance:")
    print(f"MAE: ${mae:.2f}")
    print(f"RMSE: ${rmse:.2f}")
    print(f"MAPE: {mape:.2f}%")
    print(f"Training samples: {len(X_train)}")
    print(f"Testing samples: {len(X_test)}")
    
    return model, X_train, X_test, y_train, y_test, y_pred

def plot_predictions(y_test, y_pred, symbol):
    """Plot actual vs predicted prices"""
    plt.figure(figsize=(12, 6))
    plt.plot(y_test.values, label='Actual Price', alpha=0.7, linewidth=2)
    plt.plot(y_pred, label='Predicted Price', alpha=0.7, linewidth=2)
    plt.fill_between(range(len(y_test)), y_test.values, y_pred, alpha=0.2)
    
    plt.title(f'{symbol} Stock Price Prediction', fontsize=16)
    plt.xlabel('Days', fontsize=12)
    plt.ylabel('Price ($)', fontsize=12)
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Save plot
    plot_path = os.path.join('ml_model', 'prediction_plot.png')
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    print(f"Plot saved to {plot_path}")
    plt.show()

def save_model(model, symbol="AAPL"):
    """Save trained model to file"""
    model_path = os.path.join('ml_model', f'{symbol.lower()}_model.pkl')
    
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    
    print(f"\nModel saved to {model_path}")
    print(f"Model size: {os.path.getsize(model_path) / 1024:.1f} KB")
    
    return model_path

def main():
    """Main training function"""
    print("=" * 50)
    print("STOCK PREDICTION MODEL TRAINING")
    print("=" * 50)
    
    try:
        # Step 1: Download data
        symbol = "AAPL"  # You can change this to other symbols
        df = download_stock_data(symbol=symbol, period="2y", interval="1d")
        
        # Step 2: Create features
        df_features = create_features(df, target_days=5)
        
        # Step 3: Train model
        model, X_train, X_test, y_train, y_test, y_pred = train_xgboost_model(df_features)
        
        # Step 4: Plot results
        plot_predictions(y_test, y_pred, symbol)
        
        # Step 5: Save model
        model_path = save_model(model, symbol)
        
        # Step 6: Show feature importance
        feature_importance = pd.DataFrame({
            'feature': X_train.columns,
            'importance': model.feature_importances_
        }).sort_values('importance', ascending=False).head(10)
        
        print("\nTop 10 Feature Importance:")
        print(feature_importance.to_string(index=False))
        
        # Step 7: Make a sample prediction
        latest_features = X_test.iloc[-1:].values
        prediction = model.predict(latest_features)[0]
        actual = y_test.iloc[-1]
        
        print(f"\nSample Prediction:")
        print(f"Latest available price: ${df['Close'].iloc[-1]:.2f}")
        print(f"Predicted price (5 days ahead): ${prediction:.2f}")
        print(f"Actual price (5 days later): ${actual:.2f}")
        print(f"Prediction Error: ${abs(prediction-actual):.2f}")
        
        return model_path
        
    except Exception as e:
        print(f"Error during training: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    main()