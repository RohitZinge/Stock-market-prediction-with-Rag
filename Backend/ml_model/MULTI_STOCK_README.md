# Multi-Stock Model Training Guide

## Overview
This system trains separate XGBoost models for different stock symbols using real historical data from Yahoo Finance. Each stock gets its own model trained on 2 years of data.

## Currently Trained Stocks

### Successfully Trained (5 stocks):
1. **AAPL** (Apple Inc.) - MAE: $25.03, MAPE: 9.39%
2. **GOOGL** (Alphabet Inc.) - MAE: $83.07, MAPE: 29.67%
3. **MSFT** (Microsoft Corp.) - MAE: $10.61, MAPE: 2.14% ⭐ Best performer
4. **TSLA** (Tesla Inc.) - MAE: $55.42, MAPE: 12.62%
5. **RELIANCE.NS** (Reliance Industries) - MAE: $46.79, MAPE: 3.16%

## How It Works

### Training Process:
1. **Data Collection**: Downloads 2 years of historical data from Yahoo Finance
2. **Feature Engineering**: Creates 22 technical features including:
   - Price features (Returns, Moving Averages - 5, 20, 50 day)
   - Volume features (Volume MA, Volume Ratio)
   - Technical indicators (High-Low %, Close-Open %)
   - Lag features (Close_Lag_1, Close_Lag_2, Close_Lag_3, Close_Lag_5)
   - Volume lags (Volume_Lag_1, 2, 3, 5)
3. **Model Training**: Trains XGBoost Regressor with optimized parameters
4. **Model Saving**: Saves model and feature columns as `.pkl` files

### Prediction Process:
1. System loads the stock-specific model (e.g., `googl_model.pkl` for Google)
2. Fetches latest real data for that stock
3. Creates features using the same process
4. Makes prediction using the trained model
5. Returns UP/DOWN direction with confidence scores

## Files Generated

For each stock (e.g., AAPL):
- `aapl_model.pkl` - Trained XGBoost model (~300 KB)
- `aapl_features.pkl` - List of feature column names
- `training_summary.txt` - Performance metrics for all stocks

## Step-by-Step Usage

### Step 1: Train Models
```powershell
cd Backend/ml_model
python train_multiple_stocks.py
```

This will:
- Download data for all stocks in the list
- Train individual models
- Save model files
- Display performance metrics

### Step 2: Verify Models
Check that `.pkl` files were created:
```powershell
ls *.pkl
```

You should see:
- `aapl_model.pkl`, `aapl_features.pkl`
- `googl_model.pkl`, `googl_features.pkl`
- `msft_model.pkl`, `msft_features.pkl`
- `tsla_model.pkl`, `tsla_features.pkl`
- `reliance_ns_model.pkl`, `reliance_ns_features.pkl`

### Step 3: Start Backend
```powershell
cd Backend
.\run_main_backend.ps1
```

The model service will automatically load the correct model based on the requested stock symbol.

### Step 4: Test Predictions
Try these in your frontend:
- "Predict AAPL stock"
- "What about Google?"
- "Tesla forecast"
- "Microsoft prediction"
- "Reliance stock"

Each will use its own trained model!

## Adding New Stocks

### To add more stocks:

1. Edit `train_multiple_stocks.py`:
```python
STOCKS = ["AAPL", "GOOGL", "MSFT", "TSLA", "RELIANCE.NS", "AMZN", "META"]
```

2. Run training again:
```powershell
python train_multiple_stocks.py
```

3. Restart backend - models will auto-load on first request

### Stock Symbol Format:
- **US Stocks**: Use simple ticker (e.g., `AAPL`, `GOOGL`, `MSFT`)
- **NSE India**: Add `.NS` suffix (e.g., `RELIANCE.NS`, `TCS.NS`)
- **BSE India**: Add `.BO` suffix (e.g., `RELIANCE.BO`)
- **Other Markets**: Check Yahoo Finance for correct symbol

## Model Performance Metrics

### MAE (Mean Absolute Error)
Average dollar difference between prediction and actual price.
- Lower is better
- MSFT: $10.61 (excellent)
- AAPL: $25.03 (good)
- TSLA: $55.42 (fair - high volatility stock)

### MAPE (Mean Absolute Percentage Error)
Average percentage error of predictions.
- Lower is better
- MSFT: 2.14% (excellent)
- RELIANCE.NS: 3.16% (excellent)
- AAPL: 9.39% (good)
- GOOGL: 29.67% (needs improvement - consider retraining with more data)

## Troubleshooting

### Problem: Model not found for symbol
**Solution**: Check if model file exists. If not, train it:
```powershell
cd Backend/ml_model
python train_multiple_stocks.py
```

### Problem: Prediction uses AAPL fallback
**Solution**: This means the stock-specific model wasn't found. Train the model for that stock.

### Problem: Training fails for a stock
**Possible causes**:
1. Invalid stock symbol
2. No data available (delisted stock)
3. Network issues

**Solution**: Check symbol on Yahoo Finance first, then retry.

### Problem: Poor prediction accuracy
**Solutions**:
1. Train with more data (change `period="5y"` for 5 years)
2. Adjust XGBoost parameters
3. Add more technical indicators
4. Some stocks are inherently more volatile (TSLA, GOOGL)

## System Architecture

```
Backend/
├── ml_model/
│   ├── train_multiple_stocks.py  # Multi-stock training script
│   ├── aapl_model.pkl            # Individual model files
│   ├── googl_model.pkl
│   ├── msft_model.pkl
│   ├── tsla_model.pkl
│   └── reliance_ns_model.pkl
└── app/
    ├── model_service.py          # Loads stock-specific models
    └── main.py                   # API endpoints
```

## API Usage

### Endpoint
```
GET http://localhost:8000/api/stocks/predict/{symbol}
```

### Examples:
- http://localhost:8000/api/stocks/predict/AAPL
- http://localhost:8000/api/stocks/predict/GOOGL
- http://localhost:8000/api/stocks/predict/MSFT
- http://localhost:8000/api/stocks/predict/TSLA
- http://localhost:8000/api/stocks/predict/RELIANCE.NS

### Response Format:
```json
{
  "symbol": "AAPL",
  "current_price": 273.76,
  "prediction": 281.45,
  "prediction_direction": "UP",
  "price_change_dollars": 7.69,
  "price_change_percent": 2.81,
  "confidence": 0.867,
  "confidence_up": 86.7,
  "confidence_down": 13.3,
  "prediction_date": "2025-12-30",
  "horizon_days": 5,
  "expected_range": {
    "lower": 268.28,
    "upper": 279.24
  },
  "features_used": 22,
  "note": "Prediction using AAPL-specific model trained on 2-year historical data..."
}
```

## Last Training Session
- **Date**: 2025-12-30 11:20:23
- **Stocks**: 5
- **Success Rate**: 100%
- **Total Time**: ~3 seconds

## Next Steps

1. ✅ Train models for all required stocks
2. ✅ Update model_service to load stock-specific models
3. ✅ Test predictions in frontend
4. 🔄 Add more stocks as needed
5. 🔄 Monitor accuracy and retrain periodically (monthly recommended)
6. 🔄 Consider adding more features for better accuracy

---

**Created**: December 30, 2025  
**Last Updated**: December 30, 2025
