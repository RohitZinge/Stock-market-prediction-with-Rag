import pickle
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import yfinance as yf

def load_model_and_features():
    """Load trained model and features"""
    try:
        with open('ml_model/aapl_model.pkl', 'rb') as f:
            model = pickle.load(f)
        
        with open('ml_model/feature_columns.pkl', 'rb') as f:
            feature_columns = pickle.load(f)
        
        print("✅ Model and features loaded successfully")
        return model, feature_columns
    except FileNotFoundError:
        print("❌ Model files not found. Please run train_real_data.py first")
        return None, None

def get_latest_features(symbol='AAPL', days=90):
    """Get latest stock data and calculate features for prediction"""
    print(f"\n📊 Fetching latest {symbol} data...")
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    try:
        # Download data
        df = yf.download(symbol, start=start_date, end=end_date, progress=False)
        
        # Handle MultiIndex columns if present (yfinance may return different formats)
        if isinstance(df.columns, pd.MultiIndex):
            # Flatten the MultiIndex columns
            df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]
        
        if df.empty:
            raise Exception("No data downloaded")
        
        # Calculate features (same as training)
        df['Returns'] = df['Close'].pct_change()
        df['MA_5'] = df['Close'].rolling(window=5).mean()
        df['MA_20'] = df['Close'].rolling(window=20).mean()
        df['Volatility'] = df['Returns'].rolling(window=20).std()
        df['Volume_MA'] = df['Volume'].rolling(window=20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_MA']
        df['High_Low_Pct'] = (df['High'] - df['Low']) / df['Low'] * 100
        df['Close_Open_Pct'] = (df['Close'] - df['Open']) / df['Open'] * 100
        
        for lag in [1, 2, 3]:
            df[f'Close_Lag_{lag}'] = df['Close'].shift(lag)
        
        # Drop NaN rows
        df = df.dropna()
        
        print(f"✅ Downloaded {len(df)} days of data")
        return df
    
    except Exception as e:
        print(f"❌ Error downloading data: {e}")
        return None

def make_prediction(model, feature_columns, df):
    """Make prediction using the latest data"""
    if df is None or df.empty:
        return None
    
    # Get latest row
    latest_data = df[feature_columns].iloc[-1:].values
    
    # Get probabilities for both classes
    probabilities = model.predict_proba(latest_data)[0]
    prediction = model.predict(latest_data)[0]
    
    return latest_data, prediction, probabilities

def test_model_with_real_data():
    """Test the trained model with real data"""
    
    # Load model
    model, feature_columns = load_model_and_features()
    if model is None:
        return
    
    print(f"\n📈 Model Info:")
    print(f"   Model type: {type(model).__name__}")
    print(f"   Number of features: {model.n_features_in_}")
    print(f"   Expected features: {len(feature_columns)}")
    print(f"   Features: {feature_columns}")
    
    # Get latest data
    df = get_latest_features(symbol='AAPL', days=90)
    
    if df is None:
        return
    
    print(f"\n💰 Latest Price Data:")
    print(f"   Current Close: ${df['Close'].iloc[-1]:.2f}")
    print(f"   5-Day MA: ${df['MA_5'].iloc[-1]:.2f}")
    print(f"   20-Day MA: ${df['MA_20'].iloc[-1]:.2f}")
    print(f"   Volatility: {df['Volatility'].iloc[-1]:.4f}")
    
    # Make prediction
    latest_data, prediction, probabilities = make_prediction(model, feature_columns, df)
    
    if latest_data is not None:
        print(f"\n🎯 5-Day Price Prediction:")
        print(f"   Prediction: {'📈 UP' if prediction == 1 else '📉 DOWN'}")
        print(f"   Confidence (DOWN): {probabilities[0]:.2%}")
        print(f"   Confidence (UP): {probabilities[1]:.2%}")
        
        # Feature values for prediction
        print(f"\n🔧 Features used for prediction:")
        for i, feature in enumerate(feature_columns):
            print(f"   {feature}: {latest_data[0][i]:.4f}")
    
    return model, feature_columns, df

if __name__ == "__main__":
    try:
        test_model_with_real_data()
        print("\n🎉 Prediction completed!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
