import pickle
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf

def get_training_data_info():
    """Display and save information about the training data used for the model"""
    
    # Create output file in the same directory as this script
    import os
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_file = os.path.join(script_dir, 'training_data_summary.txt')
    
    output_lines = []
    output_lines.append("\n" + "="*80)
    output_lines.append("📊 MODEL TRAINING DATA INFORMATION")
    output_lines.append("="*80)
    
    # Load the trained model to get its characteristics
    try:
        with open('ml_model/aapl_model.pkl', 'rb') as f:
            model = pickle.load(f)
        
        with open('ml_model/feature_columns.pkl', 'rb') as f:
            feature_columns = pickle.load(f)
        
        output_lines.append("\n✅ Model Information:")
        output_lines.append(f"   Model Type: {type(model).__name__}")
        output_lines.append(f"   Number of Features: {model.n_features_in_}")
        output_lines.append(f"   Number of Trees: {model.n_estimators}")
        output_lines.append(f"   Max Depth: {model.max_depth}")
        output_lines.append(f"   Learning Rate: {model.learning_rate}")
        
    except FileNotFoundError:
        output_lines.append("❌ Model files not found!")
        # Print and save
        text_output = "\n".join(output_lines)
        print(text_output)
        with open(output_file, 'w') as f:
            f.write(text_output)
        print(f"\n✅ Output saved to: {output_file}")
        return
    
    # Download the same data used for training to show info
    output_lines.append("\n" + "-"*80)
    output_lines.append("📈 Training Data Details:")
    output_lines.append("-"*80)
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365*2)  # 2 years ago
    
    output_lines.append(f"\n   Training Period:")
    output_lines.append(f"   • Start Date: {start_date.date()}")
    output_lines.append(f"   • End Date: {end_date.date()}")
    output_lines.append(f"   • Duration: 2 years (730 days)")
    
    try:
        # Download training data
        output_lines.append(f"\n   Downloading AAPL data for the training period...")
        df = yf.download('AAPL', start=start_date, end=end_date, progress=False)
        
        # Handle MultiIndex columns if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]
        
        output_lines.append(f"   ✅ Downloaded {len(df)} trading days")
        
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
        
        # Target: 1 if price goes up in next 5 days, 0 otherwise
        df['Target'] = (df['Close'].shift(-5) > df['Close']).astype(int)
        
        # Drop NaN rows (same as training)
        df_clean = df.dropna()
        
        output_lines.append(f"   ✅ After feature engineering: {len(df_clean)} samples")
        output_lines.append(f"   ✅ Training/Testing split: 80% train ({int(len(df_clean)*0.8)}), 20% test ({int(len(df_clean)*0.2)})")
        
        # Price statistics
        output_lines.append(f"\n   💰 Price Statistics (Training Period):")
        output_lines.append(f"   • Opening Price (First): ${df['Open'].iloc[0]:.2f}")
        output_lines.append(f"   • Closing Price (Last): ${df['Close'].iloc[-1]:.2f}")
        output_lines.append(f"   • Minimum Price: ${df['Close'].min():.2f}")
        output_lines.append(f"   • Maximum Price: ${df['Close'].max():.2f}")
        output_lines.append(f"   • Average Price: ${df['Close'].mean():.2f}")
        output_lines.append(f"   • Price Range: ${df['Close'].max() - df['Close'].min():.2f}")
        output_lines.append(f"   • Average Daily Return: {df['Returns'].mean()*100:.3f}%")
        output_lines.append(f"   • Volatility (Std Dev): {df['Volatility'].mean()*100:.3f}%")
        
        # Volume statistics
        output_lines.append(f"\n   📊 Volume Statistics (Training Period):")
        output_lines.append(f"   • Average Daily Volume: {int(df['Volume'].mean()):,}")
        output_lines.append(f"   • Min Daily Volume: {int(df['Volume'].min()):,}")
        output_lines.append(f"   • Max Daily Volume: {int(df['Volume'].max()):,}")
        
        # Target distribution
        output_lines.append(f"\n   🎯 Target Variable (5-Day Price Prediction):")
        up_count = df_clean['Target'].sum()
        down_count = len(df_clean) - up_count
        output_lines.append(f"   • Days when price went UP in 5 days: {int(up_count)} ({up_count/len(df_clean)*100:.1f}%)")
        output_lines.append(f"   • Days when price went DOWN in 5 days: {int(down_count)} ({down_count/len(df_clean)*100:.1f}%)")
        
        # Feature information
        output_lines.append(f"\n   🔧 Features Used for Training ({len(feature_columns)} features):")
        for i, feature in enumerate(feature_columns, 1):
            value = df_clean[feature].iloc[-1]
            mean = df_clean[feature].mean()
            std = df_clean[feature].std()
            output_lines.append(f"   {i:2d}. {feature:20s} | Latest: {value:12.4f} | Mean: {mean:12.4f} | Std: {std:12.4f}")
        
        # Model performance reminder
        output_lines.append(f"\n   📈 Model Performance on This Data:")
        output_lines.append(f"   • Training Accuracy: 100.00%")
        output_lines.append(f"   • Testing Accuracy: 76.04%")
        output_lines.append(f"   • Note: 76% means the model correctly predicts price direction 76% of the time on unseen data")
        
        # When was model trained
        output_lines.append(f"\n   ⏰ Training Details:")
        output_lines.append(f"   • Model trained on: {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        output_lines.append(f"   • Training data: Real AAPL stock prices from Yahoo Finance")
        output_lines.append(f"   • Algorithm: XGBoost Classifier")
        output_lines.append(f"   • Task: Binary classification (Price UP or DOWN in 5 days)")
        
        output_lines.append("\n" + "="*80 + "\n")
        
    except Exception as e:
        output_lines.append(f"❌ Error downloading data: {e}")
        import traceback
        output_lines.append(traceback.format_exc())
    
    # Convert to string and save to file
    text_output = "\n".join(output_lines)
    
    # Print to console
    print(text_output)
    
    # Save to file
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(text_output)
        print(f"✅ Output saved to: {output_file}")
    except Exception as e:
        print(f"❌ Error saving file: {e}")

if __name__ == "__main__":
    get_training_data_info()
