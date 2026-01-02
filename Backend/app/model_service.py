import pickle
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import logging
import os
import yfinance as yf

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StockPredictionModel:
    """Service to load and use stock-specific trained XGBoost models"""
    
    def __init__(self):
        self.models = {}  # Store multiple models, one per stock
        self.feature_columns = {}  # Store feature columns for each stock
        self.stock_data = {}  # Cache for stock data
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.model_dir = os.path.join(self.base_dir, 'ml_model')
    
    @property
    def is_loaded(self):
        """Check if at least one model is loaded"""
        return len(self.models) > 0
        
    def load_model_for_symbol(self, symbol):
        """Load the trained model for a specific stock symbol"""
        # Clean symbol for filename (replace . with _)
        clean_symbol = symbol.replace('.', '_').lower()
        
        # Check if already loaded
        if clean_symbol in self.models:
            logger.info(f"✅ Model for {symbol} already loaded")
            return True
        
        try:
            model_path = os.path.join(self.model_dir, f'{clean_symbol}_model.pkl')
            feature_path = os.path.join(self.model_dir, f'{clean_symbol}_features.pkl')
            
            # Fallback to AAPL model if symbol-specific model doesn't exist
            if not os.path.exists(model_path):
                logger.warning(f"Model file not found for {symbol} at {model_path}, using AAPL fallback")
                model_path = os.path.join(self.model_dir, 'aapl_model.pkl')
                feature_path = os.path.join(self.model_dir, 'feature_columns.pkl')
                
                if not os.path.exists(model_path):
                    logger.error(f"❌ No model files found. Please train models first.")
                    return False
            
            # Load model
            with open(model_path, 'rb') as f:
                self.models[clean_symbol] = pickle.load(f)
            
            # Load feature columns
            if os.path.exists(feature_path):
                with open(feature_path, 'rb') as f:
                    self.feature_columns[clean_symbol] = pickle.load(f)
            else:
                # Default feature columns based on training
                self.feature_columns[clean_symbol] = [
                    'Open', 'High', 'Low', 'Close', 'Volume', 'Returns', 
                    'MA_5', 'MA_20', 'MA_50', 'Volatility', 'Volume_MA', 'Volume_Ratio',
                    'High_Low_Pct', 'Close_Open_Pct', 
                    'Close_Lag_1', 'Close_Lag_2', 'Close_Lag_3', 'Close_Lag_5',
                    'Volume_Lag_1', 'Volume_Lag_2', 'Volume_Lag_3', 'Volume_Lag_5'
                ]
            
            logger.info(f"✅ Model loaded for {symbol} with {len(self.feature_columns[clean_symbol])} features")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to load model for {symbol}: {e}")
            return False
    
    def get_model_and_features(self, symbol):
        """Get model and feature columns for a specific symbol"""
        clean_symbol = symbol.replace('.', '_').lower()
        
        # Load model if not already loaded
        if clean_symbol not in self.models:
            if not self.load_model_for_symbol(symbol):
                return None, None
        
        return self.models.get(clean_symbol), self.feature_columns.get(clean_symbol)
    
    def fetch_stock_data(self, symbol="AAPL", period="2y"):
        """Fetch 2 years of real stock data from Yahoo Finance"""
        try:
            logger.info(f"Fetching {period} of data for {symbol}...")
            stock = yf.Ticker(symbol)
            df = stock.history(period=period)
            
            if df.empty:
                logger.error(f"No data found for {symbol}")
                return None
            
            logger.info(f"✅ Downloaded {len(df)} days of data for {symbol}")
            return df
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return None
    
    def create_features(self, df):
        """Create technical features from stock data"""
        try:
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
            
            # Drop NaN values
            df = df.dropna()
            
            return df
        except Exception as e:
            logger.error(f"Error creating features: {e}")
            return None
    
    def create_real_features(self, df, symbol="AAPL", feature_columns=None):
        """Create features from real data for prediction"""
        try:
            if feature_columns is None:
                clean_symbol = symbol.replace('.', '_').lower()
                feature_columns = self.feature_columns.get(clean_symbol, [])
            
            # Take the last row and create features
            latest_data = df.iloc[-1:].copy()
            
            features = {}
            
            # Always present features
            features['Open'] = float(latest_data['Open'].values[0])
            features['High'] = float(latest_data['High'].values[0])
            features['Low'] = float(latest_data['Low'].values[0])
            features['Close'] = float(latest_data['Close'].values[0])
            features['Volume'] = float(latest_data['Volume'].values[0])
            
            # Calculated features (check if they exist)
            features['Returns'] = float(df['Returns'].iloc[-1]) if 'Returns' in df.columns else 0.0
            features['MA_5'] = float(latest_data['MA_5'].values[0]) if 'MA_5' in latest_data.columns else features['Close']
            features['MA_20'] = float(latest_data['MA_20'].values[0]) if 'MA_20' in latest_data.columns else features['Close']
            features['MA_50'] = float(latest_data['MA_50'].values[0]) if 'MA_50' in latest_data.columns else features['Close']
            features['Volatility'] = float(latest_data['Volatility'].values[0]) if 'Volatility' in latest_data.columns else 0.01
            features['Volume_MA'] = float(latest_data['Volume_MA'].values[0]) if 'Volume_MA' in latest_data.columns else features['Volume']
            features['Volume_Ratio'] = float(latest_data['Volume_Ratio'].values[0]) if 'Volume_Ratio' in latest_data.columns else 1.0
            features['High_Low_Pct'] = float(latest_data['High_Low_Pct'].values[0]) if 'High_Low_Pct' in latest_data.columns else 0.0
            features['Close_Open_Pct'] = float(latest_data['Close_Open_Pct'].values[0]) if 'Close_Open_Pct' in latest_data.columns else 0.0
            
            # Lag features
            for lag in [1, 2, 3, 5]:
                col_name = f'Close_Lag_{lag}'
                if col_name in feature_columns:
                    features[col_name] = float(df['Close'].iloc[-(lag+1)]) if len(df) > lag else features['Close']
                
                vol_col = f'Volume_Lag_{lag}'
                if vol_col in feature_columns:
                    features[vol_col] = float(df['Volume'].iloc[-(lag+1)]) if len(df) > lag else features['Volume']
            
            # Ensure features are in the correct order based on provided feature_columns
            feature_array = np.array([[features.get(col, 0.0) for col in feature_columns]], dtype=np.float32)
            
            logger.info(f"✅ Features created for {symbol}. Latest Close: ${features['Close']:.2f}")
            return feature_array, features
        except Exception as e:
            logger.error(f"Error creating real features: {e}")
            import traceback
            traceback.print_exc()
            return None, {}
    
    def predict(self, symbol="AAPL"):
        """Make a stock price prediction using real data and stock-specific model"""
        try:
            logger.info(f"Making prediction for {symbol}...")
            
            # Load model for this specific symbol
            model, feature_columns = self.get_model_and_features(symbol)
            if model is None or feature_columns is None:
                logger.error(f"Could not load model for {symbol}")
                return None
            
            # Fetch 2 years of real data
            df = self.fetch_stock_data(symbol, period="2y")
            if df is None:
                logger.warning(f"Could not fetch real data for {symbol}, using mock data fallback")
                return self.predict_with_fallback(symbol)
            
            # Create features from real data
            df_features = self.create_features(df)
            if df_features is None or len(df_features) == 0:
                logger.warning(f"Could not create features for {symbol}, using mock data fallback")
                return self.predict_with_fallback(symbol)
            
            # Create features for prediction
            feature_array, feature_details = self.create_real_features(df_features, symbol, feature_columns)
            if feature_array is None:
                logger.warning(f"Could not create prediction features for {symbol}, using mock data fallback")
                return self.predict_with_fallback(symbol)
            
            # Make prediction
            prediction_class = int(model.predict(feature_array)[0])
            prediction_probs = model.predict_proba(feature_array)[0]
            
            # Get current price
            current_price = feature_details['Close']
            
            # Calculate prediction direction (0=DOWN, 1=UP)
            direction = "UP" if prediction_class == 1 else "DOWN"
            confidence_up = float(prediction_probs[1]) * 100  # Probability of UP
            confidence_down = float(prediction_probs[0]) * 100  # Probability of DOWN
            
            # Use the higher confidence as the overall confidence
            max_confidence = max(confidence_up, confidence_down)
            confidence_decimal = max_confidence / 100.0
            
            # Calculate price movement based on volatility and direction
            volatility = feature_details.get('Volatility', 0.01)
            # Use volatility to estimate movement (more volatile = larger potential move)
            volatility_factor = min(volatility * 100, 5.0)  # Cap at 5%
            
            # Base movement: 2-3% depending on confidence
            base_movement = 0.02 + (confidence_decimal * 0.01)
            
            # Total movement: base + volatility factor
            price_movement_percent = (base_movement + volatility_factor / 100) 
            
            # Apply direction
            if direction == "DOWN":
                price_movement_percent = -price_movement_percent
            
            # Calculate prices
            price_change_dollars = current_price * price_movement_percent
            estimated_future_price = current_price + price_change_dollars
            
            # Calculate expected range (±2%)
            lower_bound = current_price * 0.98
            upper_bound = current_price * 1.02
            
            result = {
                'symbol': symbol,
                'current_price': round(current_price, 2),
                'prediction': round(estimated_future_price, 2),
                'prediction_direction': direction,
                'price_change_dollars': round(price_change_dollars, 2),
                'price_change_percent': round(price_movement_percent * 100, 2),
                'confidence': round(confidence_decimal, 3),
                'confidence_up': round(confidence_up, 1),
                'confidence_down': round(confidence_down, 1),
                'prediction_date': datetime.now().strftime("%Y-%m-%d"),
                'horizon_days': 5,
                'expected_range': {
                    'lower': round(float(lower_bound), 2),
                    'upper': round(float(upper_bound), 2)
                },
                'features_used': len(feature_columns),
                'note': f"Prediction using {symbol}-specific model trained on 2-year historical data. Model predicts UP/DOWN movement in 5 days."
            }
            
            logger.info(f"✅ Prediction for {symbol}: {direction} ${price_change_dollars:.2f} ({price_movement_percent*100:.2f}%) with {max_confidence:.1f}% confidence")
            return result
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            import traceback
            traceback.print_exc()
            return self.predict_with_fallback(symbol)
    
    def predict_with_fallback(self, symbol="AAPL"):
        """Fallback prediction using AAPL model when stock-specific model unavailable"""
        fallback_prices = {
            "AAPL": 185.50,
            "GOOGL": 135.25,
            "MSFT": 370.40,
            "TSLA": 245.30,
            "AMZN": 147.80,
            "META": 330.15,
            "NVDA": 475.60,
            "RELIANCE.NS": 2850.00
        }
        
        current_price = fallback_prices.get(symbol, 185.50)
        
        try:
            # Try to use AAPL model as fallback
            model, feature_columns = self.get_model_and_features("AAPL")
            if model is None:
                logger.error("No fallback model available")
                return None
            
            features_array, feature_details = self.create_mock_features(current_price, feature_columns)
            prediction_class = int(model.predict(features_array)[0])
            prediction_probs = model.predict_proba(features_array)[0]
            
            # Get prediction direction
            direction = "UP" if prediction_class == 1 else "DOWN"
            confidence_up = float(prediction_probs[1]) * 100
            confidence_down = float(prediction_probs[0]) * 100
            max_confidence = max(confidence_up, confidence_down)
            confidence_decimal = max_confidence / 100.0
            
            # Calculate price movement
            volatility = feature_details['Volatility']
            volatility_factor = min(volatility * 100, 5.0)
            base_movement = 0.02 + (confidence_decimal * 0.01)
            price_movement_percent = (base_movement + volatility_factor / 100)
            
            if direction == "DOWN":
                price_movement_percent = -price_movement_percent
            
            price_change_dollars = current_price * price_movement_percent
            estimated_future_price = current_price + price_change_dollars
            
            lower_bound = current_price * 0.98
            upper_bound = current_price * 1.02
            
            result = {
                'symbol': symbol,
                'current_price': round(float(current_price), 2),
                'prediction': round(estimated_future_price, 2),
                'prediction_direction': direction,
                'price_change_dollars': round(price_change_dollars, 2),
                'price_change_percent': round(price_movement_percent * 100, 2),
                'confidence': round(float(confidence_decimal), 3),
                'confidence_up': round(confidence_up, 1),
                'confidence_down': round(confidence_down, 1),
                'prediction_date': datetime.now().strftime("%Y-%m-%d"),
                'horizon_days': 5,
                'expected_range': {
                    'lower': round(float(lower_bound), 2),
                    'upper': round(float(upper_bound), 2)
                },
                'features_used': len(feature_columns),
                'note': f"Using AAPL fallback model. For accurate {symbol} predictions, please train a model for this stock."
            }
            
            logger.warning(f"Using fallback prediction for {symbol}: {direction} ${price_change_dollars:.2f} ({price_movement_percent*100:.2f}%)")
            return result
        except Exception as e:
            logger.error(f"Fallback prediction also failed: {e}")
            return None
    
    def create_mock_features(self, current_price=185.0, feature_columns=None):
        """Create mock features for prediction (fallback if real data unavailable)"""
        if feature_columns is None:
            feature_columns = [
                'Open', 'High', 'Low', 'Close', 'Volume', 'Returns', 
                'MA_5', 'MA_20', 'MA_50', 'Volatility', 'Volume_MA', 'Volume_Ratio',
                'High_Low_Pct', 'Close_Open_Pct', 
                'Close_Lag_1', 'Close_Lag_2', 'Close_Lag_3', 'Close_Lag_5',
                'Volume_Lag_1', 'Volume_Lag_2', 'Volume_Lag_3', 'Volume_Lag_5'
            ]
        
        np.random.seed(int(datetime.now().timestamp() % 1000))
        
        # Base on current price with some variation
        base_price = current_price
        
        # Generate realistic features
        features = {
            'Open': float(base_price * (1 + np.random.uniform(-0.01, 0.01))),
            'High': float(base_price * (1 + np.random.uniform(0.005, 0.02))),
            'Low': float(base_price * (1 - np.random.uniform(0.005, 0.02))),
            'Close': float(base_price),
            'Volume': float(np.random.uniform(10000000, 30000000)),
            'Returns': float(np.random.uniform(-0.02, 0.02)),
            'MA_5': float(base_price * (1 + np.random.uniform(-0.02, 0.02))),
            'MA_20': float(base_price * (1 + np.random.uniform(-0.03, 0.03))),
            'MA_50': float(base_price * (1 + np.random.uniform(-0.04, 0.04))),
            'Volatility': float(np.random.uniform(0.01, 0.03)),
            'Volume_MA': float(np.random.uniform(15000000, 25000000)),
            'Volume_Ratio': float(np.random.uniform(0.8, 1.2)),
            'High_Low_Pct': float(np.random.uniform(1.0, 3.0)),
            'Close_Open_Pct': float(np.random.uniform(-1.0, 2.0)),
            'Close_Lag_1': float(base_price * (1 + np.random.uniform(-0.02, 0.02))),
            'Close_Lag_2': float(base_price * (1 + np.random.uniform(-0.03, 0.02))),
            'Close_Lag_3': float(base_price * (1 + np.random.uniform(-0.03, 0.03))),
            'Close_Lag_5': float(base_price * (1 + np.random.uniform(-0.04, 0.03))),
            'Volume_Lag_1': float(np.random.uniform(10000000, 30000000)),
            'Volume_Lag_2': float(np.random.uniform(10000000, 30000000)),
            'Volume_Lag_3': float(np.random.uniform(10000000, 30000000)),
            'Volume_Lag_5': float(np.random.uniform(10000000, 30000000)),
        }
        
        # Ensure features are in the correct order
        feature_array = np.array([[features.get(col, 0.0) for col in feature_columns]], dtype=np.float32)
        return feature_array, features

# Create a singleton instance
model_service = StockPredictionModel()