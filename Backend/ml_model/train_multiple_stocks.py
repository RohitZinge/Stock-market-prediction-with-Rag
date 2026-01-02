"""
Train XGBoost models for multiple stock symbols
This script will download data and train separate models for each stock
"""

import yfinance as yf
import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error
import pickle
import os
from datetime import datetime

# Define the stocks to train on
STOCKS = ["AAPL", "GOOGL", "MSFT", "TSLA", "RELIANCE.NS"]  # RELIANCE.NS is for NSE India

def download_stock_data(symbol, period="2y", interval="1d"):
    """Download stock data from Yahoo Finance"""
    print(f"\n{'='*60}")
    print(f"📊 Downloading {symbol} data...")
    print(f"{'='*60}")
    
    try:
        stock = yf.Ticker(symbol)
        df = stock.history(period=period, interval=interval)
        
        if df.empty:
            raise ValueError(f"No data found for {symbol}")
        
        print(f"✅ Downloaded {len(df)} days of data")
        print(f"   Date range: {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
        print(f"   Current price: ${df['Close'].iloc[-1]:.2f}")
        return df
    except Exception as e:
        print(f"❌ Error downloading {symbol}: {e}")
        return None

def create_features(df, target_days=5):
    """Create features for stock prediction"""
    print("\n🔧 Creating features...")
    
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
    
    print(f"✅ Created features with {len(df)} valid samples")
    return df

def train_xgboost_model(df, test_size=0.2):
    """Train XGBoost model on the data"""
    print("\n🤖 Training XGBoost model...")
    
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
    
    print(f"\n📈 Model Performance:")
    print(f"   MAE:  ${mae:.2f}")
    print(f"   RMSE: ${rmse:.2f}")
    print(f"   MAPE: {mape:.2f}%")
    print(f"   Training samples: {len(X_train)}")
    print(f"   Testing samples:  {len(X_test)}")
    
    return model, X_train.columns.tolist(), mae, rmse, mape

def save_model(model, feature_columns, symbol):
    """Save trained model and feature columns to file"""
    # Clean symbol name for filename (remove special characters)
    clean_symbol = symbol.replace('.', '_').lower()
    
    # Use current directory (we're already in ml_model/)
    model_path = f'{clean_symbol}_model.pkl'
    features_path = f'{clean_symbol}_features.pkl'
    
    # Save model
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    
    # Save feature columns
    with open(features_path, 'wb') as f:
        pickle.dump(feature_columns, f)
    
    model_size = os.path.getsize(model_path) / 1024
    print(f"\n💾 Model saved:")
    print(f"   Model file: {model_path} ({model_size:.1f} KB)")
    print(f"   Features file: {features_path}")
    
    return model_path

def train_all_stocks():
    """Train models for all stocks in the list"""
    print("\n" + "="*70)
    print("🚀 MULTI-STOCK MODEL TRAINING PIPELINE")
    print("="*70)
    print(f"Training models for: {', '.join(STOCKS)}")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = []
    successful = 0
    failed = 0
    
    for i, symbol in enumerate(STOCKS, 1):
        print(f"\n\n{'#'*70}")
        print(f"# Stock {i}/{len(STOCKS)}: {symbol}")
        print(f"{'#'*70}")
        
        try:
            # Step 1: Download data
            df = download_stock_data(symbol, period="2y", interval="1d")
            if df is None:
                failed += 1
                results.append({
                    'symbol': symbol,
                    'status': 'FAILED',
                    'error': 'Failed to download data'
                })
                continue
            
            # Step 2: Create features
            df_features = create_features(df, target_days=5)
            
            # Step 3: Train model
            model, feature_columns, mae, rmse, mape = train_xgboost_model(df_features)
            
            # Step 4: Save model
            model_path = save_model(model, feature_columns, symbol)
            
            successful += 1
            results.append({
                'symbol': symbol,
                'status': 'SUCCESS',
                'mae': mae,
                'rmse': rmse,
                'mape': mape,
                'samples': len(df_features),
                'model_path': model_path
            })
            
            print(f"\n✅ {symbol} training completed successfully!")
            
        except Exception as e:
            failed += 1
            results.append({
                'symbol': symbol,
                'status': 'FAILED',
                'error': str(e)
            })
            print(f"\n❌ {symbol} training failed: {e}")
    
    # Print summary
    print("\n\n" + "="*70)
    print("📊 TRAINING SUMMARY")
    print("="*70)
    print(f"Total stocks: {len(STOCKS)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    print("\n" + "-"*70)
    print("Detailed Results:")
    print("-"*70)
    for result in results:
        symbol = result['symbol']
        status = result['status']
        if status == 'SUCCESS':
            print(f"\n✅ {symbol}:")
            print(f"   MAE:  ${result['mae']:.2f}")
            print(f"   RMSE: ${result['rmse']:.2f}")
            print(f"   MAPE: {result['mape']:.2f}%")
            print(f"   Samples: {result['samples']}")
        else:
            print(f"\n❌ {symbol}: {result.get('error', 'Unknown error')}")
    
    print("\n" + "="*70)
    
    # Save summary to file
    summary_path = 'training_summary.txt'
    with open(summary_path, 'w') as f:
        f.write(f"Training Summary - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("="*70 + "\n\n")
        for result in results:
            f.write(f"{result['symbol']}: {result['status']}\n")
            if result['status'] == 'SUCCESS':
                f.write(f"  MAE: ${result['mae']:.2f}, RMSE: ${result['rmse']:.2f}, MAPE: {result['mape']:.2f}%\n")
            else:
                f.write(f"  Error: {result.get('error', 'Unknown')}\n")
            f.write("\n")
    
    print(f"📄 Summary saved to: {summary_path}")
    return results

if __name__ == "__main__":
    results = train_all_stocks()
    
    print("\n🎉 All training tasks completed!")
    print("You can now use these models in your prediction service.")
