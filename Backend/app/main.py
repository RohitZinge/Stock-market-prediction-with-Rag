from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import logging
import os
import sys

# Add the parent directory to path so we can import model_service
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to import model_service, but handle if it fails
try:
    from app.model_service import model_service
    MODEL_SERVICE_AVAILABLE = True
    logger.info("✅ Model service imported successfully")
except ImportError as e:
    logger.warning(f"Model service not available: {e}")
    MODEL_SERVICE_AVAILABLE = False

app = FastAPI(title="Stock RAG API")

# Allow frontend to call backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "message": "Welcome to Stock RAG API",
        "endpoints": {
            "docs": "/docs",
            "stock_prediction": "/api/stocks/predict",
            "stock_prediction_with_symbol": "/api/stocks/predict/{symbol}",
            "model_status": "/api/stocks/model-status",
            "health": "/health"
        },
        "model_loaded": MODEL_SERVICE_AVAILABLE and model_service.is_loaded if MODEL_SERVICE_AVAILABLE else False
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "FastAPI",
        "model_available": MODEL_SERVICE_AVAILABLE,
        "model_loaded": model_service.is_loaded if MODEL_SERVICE_AVAILABLE else False
    }

@app.get("/api/stocks/model-status")
def get_model_status():
    """Check if the ML model is loaded"""
    if not MODEL_SERVICE_AVAILABLE:
        return {
            "model_loaded": False,
            "error": "Model service not available",
            "message": "Run the model training script first"
        }
    
    return {
        "model_loaded": model_service.is_loaded,
        "model_type": str(type(model_service.model).__name__) if model_service.model else None,
        "features_count": len(model_service.feature_columns) if model_service.feature_columns else 0,
        "features": model_service.feature_columns if model_service.feature_columns else []
    }

@app.get("/api/stocks/predict")
def predict_stock_default():
    """Predict stock price for default symbol (AAPL)"""
    try:
        if not MODEL_SERVICE_AVAILABLE or not model_service.is_loaded:
            current_price = 185.50
            prediction = 191.01
            price_change = prediction - current_price
            price_change_percent = (price_change / current_price) * 100
            
            return {
                "symbol": "AAPL",
                "current_price": current_price,
                "prediction": prediction,
                "prediction_direction": "UP",
                "price_change_dollars": price_change,
                "price_change_percent": price_change_percent,
                "confidence": 0.85,
                "confidence_up": 85.0,
                "confidence_down": 15.0,
                "prediction_date": datetime.now().strftime("%Y-%m-%d"),
                "horizon_days": 5,
                "expected_range": {
                    "lower": current_price * 0.98,
                    "upper": current_price * 1.02
                },
                "features_used": 16,
                "note": "Using fallback data - model service not loaded. Please train models using train_multiple_stocks.py"
            }
        
        result = model_service.predict("AAPL")
        if result:
            return result
        else:
            current_price = 185.50
            prediction = 191.01
            price_change = prediction - current_price
            price_change_percent = (price_change / current_price) * 100
            
            return {
                "symbol": "AAPL",
                "current_price": current_price,
                "prediction": prediction,
                "prediction_direction": "UP",
                "price_change_dollars": price_change,
                "price_change_percent": price_change_percent,
                "confidence": 0.85,
                "confidence_up": 85.0,
                "confidence_down": 15.0,
                "prediction_date": datetime.now().strftime("%Y-%m-%d"),
                "horizon_days": 5,
                "expected_range": {
                    "lower": current_price * 0.98,
                    "upper": current_price * 1.02
                },
                "features_used": 16,
                "note": "Using fallback data - model prediction failed"
            }
    except Exception as e:
        logger.error(f"Error in prediction: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stocks/predict/{symbol}")
def predict_stock_with_symbol(symbol: str):
    """Predict stock price for a specific symbol"""
    try:
        # Convert to uppercase for consistency
        symbol = symbol.upper()
        
        if not MODEL_SERVICE_AVAILABLE or not model_service.is_loaded:
            # Fallback data for different symbols
            fallback_data = {
                "AAPL": {"current": 185.50, "prediction": 191.01},
                "GOOGL": {"current": 135.25, "prediction": 139.80},
                "MSFT": {"current": 370.40, "prediction": 382.15},
                "TSLA": {"current": 245.30, "prediction": 252.75},
                "AMZN": {"current": 147.80, "prediction": 152.40},
                "META": {"current": 330.15, "prediction": 339.25},
                "NVDA": {"current": 475.60, "prediction": 488.30}
            }
            
            symbol_data = fallback_data.get(symbol, fallback_data["AAPL"])
            
            current_price = symbol_data["current"]
            prediction = symbol_data["prediction"]
            price_change = prediction - current_price
            price_change_percent = (price_change / current_price) * 100
            direction = "UP" if price_change >= 0 else "DOWN"
            
            return {
                "symbol": symbol,
                "current_price": current_price,
                "prediction": prediction,
                "prediction_direction": direction,
                "price_change_dollars": price_change,
                "price_change_percent": price_change_percent,
                "confidence": 0.82,
                "confidence_up": 82.0 if direction == "UP" else 18.0,
                "confidence_down": 18.0 if direction == "UP" else 82.0,
                "prediction_date": datetime.now().strftime("%Y-%m-%d"),
                "horizon_days": 5,
                "expected_range": {
                    "lower": current_price * 0.98,
                    "upper": current_price * 1.02
                },
                "features_used": 16,
                "note": "Using fallback data - model service not loaded. Please train models using train_multiple_stocks.py"
            }
        
        # List of supported symbols
        supported_symbols = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN", "META", "NVDA"]
        
        if symbol not in supported_symbols:
            return {
                "error": f"Symbol {symbol} not in supported list",
                "supported_symbols": supported_symbols,
                "note": "Using AAPL as default"
            }
        
        result = model_service.predict(symbol)
        if result:
            return result
        else:
            return {
                "symbol": symbol,
                "current_price": 180.0,
                "prediction": 185.0,
                "confidence": 0.75,
                "prediction_date": datetime.now().strftime("%Y-%m-%d"),
                "horizon_days": 5,
                "expected_range": {
                    "lower": 181.3,
                    "upper": 188.7
                },
                "features_used": 16,
                "note": "Model prediction failed, using default values"
            }
    except Exception as e:
        logger.error(f"Error predicting stock {symbol}: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")