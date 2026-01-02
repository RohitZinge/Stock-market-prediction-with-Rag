# Quick Start Guide - Real-Time Stock Predictions

## ⚡ Installation & Setup

### Step 1: Install Dependencies
```bash
cd Backend
pip install -r requirements.txt
```

### Step 2: Verify Model is Trained
Check if the model file exists:
```bash
# Should see: aapl_model.pkl and feature_columns.pkl
ls Backend/ml_model/
```

If not found, train the model first:
```bash
cd Backend
python ml_model/train_model.py
```

### Step 3: Start the Backend
```bash
cd Backend
python -m uvicorn app.main:app --reload --port 8000
```

Expected output:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:app.model_service:✅ Model loaded successfully with 16 features
INFO:app.model_service:Model type: XGBRegressor
```

### Step 4: Start the Frontend
In a new terminal:
```bash
cd frontend/frontend
npm install
npm run dev
```

Expected output:
```
  VITE v7.2.4  ready in 123 ms

  ➜  Local:   http://localhost:5173/
  ➜  Press q to stop
```

---

## 🚀 Using the Application

### Via Frontend Chat Interface
1. Open http://localhost:5173 in your browser
2. Try these prompts:
   - "What's Tesla's stock prediction?"
   - "Predict Apple stock"
   - "How is GOOGL doing?"
   - "What about Microsoft?"

The system automatically:
- ✅ Extracts the stock symbol
- ✅ Fetches 2 years of real data
- ✅ Calculates technical features
- ✅ Makes 5-day ahead prediction
- ✅ Shows confidence level based on real volatility

### Via API (curl)
```bash
# Apple prediction
curl http://localhost:8000/api/stocks/predict/AAPL

# Tesla prediction
curl http://localhost:8000/api/stocks/predict/TSLA

# Model status
curl http://localhost:8000/api/stocks/model-status

# Health check
curl http://localhost:8000/health
```

### Via Python Script
```python
import requests

# Get prediction
response = requests.get("http://localhost:8000/api/stocks/predict/TSLA")
data = response.json()

print(f"Stock: {data['symbol']}")
print(f"Current Price: ${data['current_price']}")
print(f"5-Day Prediction: ${data['prediction']}")
print(f"Confidence: {data['confidence']*100:.1f}%")
print(f"Expected Range: ${data['expected_range']['lower']} - ${data['expected_range']['upper']}")
```

---

## 📊 What Data Is Used

| Element | Source |
|---------|--------|
| Historical Prices | Yahoo Finance (OHLCV) |
| Time Period | Last 2 years (~500 trading days) |
| Features | 16 technical indicators |
| Prediction Target | 5 days ahead |
| Model Type | XGBoost Regressor |

---

## 🎯 How Predictions Work

```
1. FETCH: Download 2 years of real stock data from Yahoo Finance
2. CALCULATE: Compute 16 technical features (moving averages, volatility, etc.)
3. PREDICT: Feed features to trained XGBoost model
4. ANALYZE: Calculate confidence based on recent volatility
5. RETURN: JSON response with prediction and uncertainty range
```

---

## 📈 Supported Stocks

- **AAPL** - Apple
- **TSLA** - Tesla
- **GOOGL** - Google
- **MSFT** - Microsoft
- **AMZN** - Amazon
- **META** - Meta Platforms
- **NVDA** - Nvidia

Plus any stock symbol valid on Yahoo Finance (e.g., SOFI, PLTR, etc.)

---

## ⚙️ Technical Details

### Features Used for Prediction

**From Latest 2-Year Data:**
1. Open, High, Low, Close, Volume
2. Daily Returns
3. 5-day Moving Average
4. 20-day Moving Average
5. 20-day Volatility
6. 5-day Average Volume
7. Volume Ratio
8. High-Low Percentage
9. Close-Open Percentage
10. Previous 3 days close prices (lags)

### Model Details
- **Algorithm**: XGBoost (Extreme Gradient Boosting)
- **Training Data**: 2 years historical AAPL
- **Performance**: ~$3-5 MAE on test set
- **Inference Time**: <2ms per prediction

### Confidence Calculation
```
confidence = 0.85 - (volatility * 10)
Range: 65% to 95%

Higher volatility → Lower confidence
Stable market → Higher confidence
```

---

## 🔄 Real Data Flow

```
User Input
    ↓
Stock Symbol Extraction (NLP)
    ↓
API Call to /api/stocks/predict/{symbol}
    ↓
Fetch 2Y Historical Data (Yahoo Finance)
    ↓
Calculate 16 Technical Features (pandas/numpy)
    ↓
Load XGBoost Model (from pickle)
    ↓
Generate Prediction
    ↓
Format JSON Response
    ↓
Frontend Display + Chat Response
```

---

## 🆘 Troubleshooting

### Error: "Model not found"
```bash
cd Backend
python ml_model/train_model.py
```

### Error: "Connection refused to localhost:8000"
Make sure backend is running:
```bash
cd Backend
python -m uvicorn app.main:app --reload --port 8000
```

### Error: "No data found for symbol"
Check if symbol exists on Yahoo Finance:
```python
import yfinance as yf
print(yf.Ticker("INVALID").info)
```

### Slow Predictions on First Request
- First request: Fetches 2 years of data (~3-5 seconds)
- Subsequent requests: Uses cached data (~100ms)

### CORS Error
Make sure backend is on `http://localhost:8000`
Frontend on `http://localhost:5173`

---

## 📝 Example Response

```json
{
  "symbol": "TSLA",
  "current_price": 245.30,
  "prediction": 252.75,
  "confidence": 0.82,
  "prediction_date": "2025-12-22",
  "horizon_days": 5,
  "expected_range": {
    "lower": 247.69,
    "upper": 257.81
  },
  "features_used": 16,
  "note": "Based on real 2-year historical data from Yahoo Finance"
}
```

**Interpretation:**
- Tesla is currently at **$245.30**
- Our model predicts **$252.75** in 5 days (↑2.9%)
- We're **82% confident** in this prediction
- Expected range: **$247.69 - $257.81**

---

## 🎓 Learning Resources

### Inside the Model
Check model feature importance:
```bash
cd Backend
python ml_model/train_model.py
# Shows top 10 features and their importance
```

### Training Data
Model trained on:
- Stock symbol: AAPL
- Period: 2 years
- Interval: Daily
- Test accuracy: ~$3-5 MAE

### Feature Explanation
- **MA_5**: Short-term trend (5-day average)
- **MA_20**: Medium-term trend (20-day average)
- **Volatility**: Price fluctuation risk
- **Volume_Ratio**: Trading activity changes
- **Lag features**: Historical dependencies

---

## 🚨 Important Notes

⚠️ **This is a demonstration tool:**
- Use for learning and research only
- Stock predictions involve risk
- Past performance ≠ future results
- Always do your own research (DYOR)
- Consult with financial advisors before investing

✅ **What it does well:**
- Real-time data from Yahoo Finance
- Technical analysis automation
- Pattern recognition from historical data
- Fast prediction generation

---

## 📞 Need Help?

1. **Check logs** in terminal where uvicorn is running
2. **Verify ports**: Backend (8000), Frontend (5173)
3. **Test model** with direct Python import
4. **Check data**: Ensure Yahoo Finance is accessible

---

**Ready to predict! Happy analyzing! 📈**
