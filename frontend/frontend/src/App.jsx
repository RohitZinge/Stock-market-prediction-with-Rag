import React, { useState } from 'react';
import './App.css';

import RagAssistant from './RagAssistant';

function App() {
  const [messages, setMessages] = useState([
    { 
      id: 1, 
      text: "Hello! I can predict stock prices using AI. Try asking about stocks like AAPL, TSLA, GOOGL, MSFT, etc.",
      sender: "bot",
      type: "text"
    }
  ]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const [predictionData, setPredictionData] = useState(null);

  const sendMessage = async () => {
    if (!inputText.trim()) return;

    // Add user message
    const userMessage = { 
      id: messages.length + 1, 
      text: inputText, 
      sender: "user",
      type: "text"
    };
    setMessages(prev => [...prev, userMessage]);
    setInputText('');
    setLoading(true);
    setPredictionData(null);

    try {
      // Extract stock symbol from message
      let symbol = "AAPL"; // default
      const text = inputText.toLowerCase();
      
      if (text.includes('google') || text.includes('googl')) symbol = "GOOGL";
      else if (text.includes('microsoft') || text.includes('msft')) symbol = "MSFT";
      else if (text.includes('tesla') || text.includes('tsla')) symbol = "TSLA";
      else if (text.includes('amazon') || text.includes('amzn')) symbol = "AMZN";
      else if (text.includes('meta') || text.includes('facebook')) symbol = "META";
      else if (text.includes('nvidia') || text.includes('nvda')) symbol = "NVDA";
      
      // Call backend with symbol
      const response = await fetch(`http://localhost:8000/api/stocks/predict/${symbol}`);
      const data = await response.json();
      
      console.log('Backend response:', data); // Debug log
      
      if (data.error || data.detail) {
        // Add error message
        const errorMessage = { 
          id: messages.length + 2, 
          text: `Error: ${data.error || data.detail}`,
          sender: "bot",
          type: "text"
        };
        setMessages(prev => [...prev, errorMessage]);
        setPredictionData(null);
      } else {
        // Safely process prediction data
        const currentPrice = parseFloat(data.current_price || 0);
        const processedData = {
          symbol: data.symbol || symbol,
          current_price: currentPrice,
          prediction: parseFloat(data.prediction || 0),
          prediction_direction: data.prediction_direction || 'UP',
          price_change_dollars: parseFloat(data.price_change_dollars || 0),
          price_change_percent: parseFloat(data.price_change_percent || 0),
          confidence: parseFloat(data.confidence || 0),
          confidence_up: parseFloat(data.confidence_up || 0),
          confidence_down: parseFloat(data.confidence_down || 0),
          prediction_date: data.prediction_date || new Date().toISOString().split('T')[0],
          horizon_days: parseInt(data.horizon_days || 5),
          expected_range: {
            lower: parseFloat(data.expected_range?.lower || (currentPrice * 0.98) || 0),
            upper: parseFloat(data.expected_range?.upper || (currentPrice * 1.02) || 0)
          },
          features_used: parseInt(data.features_used || 0),
          note: data.note || 'AI-powered stock prediction',
          changePercent: parseFloat(data.price_change_percent || (((data.prediction - data.current_price) / data.current_price) * 100) || 0),
          changeDollars: parseFloat(data.price_change_dollars || 0),
          confidencePercent: parseFloat((data.confidence * 100) || 0)
        };
        
        console.log('Processed data:', processedData); // Debug log
        
        // Store prediction data for UI component
        setPredictionData(processedData);
        
        // Add a simple message saying prediction is ready
        const directionEmoji = processedData.prediction_direction === 'UP' ? '📈' : '📉';
        const changeText = processedData.price_change_dollars >= 0 ? '+' : '';
        const botMessage = { 
          id: messages.length + 2, 
          text: `✅ ${processedData.symbol} prediction ready! ${directionEmoji} ${processedData.prediction_direction} ${changeText}$${Math.abs(processedData.price_change_dollars).toFixed(2)} (${changeText}${Math.abs(processedData.price_change_percent).toFixed(2)}%) with ${processedData.confidencePercent.toFixed(1)}% confidence.`,
          sender: "bot",
          type: "text"
        };
        setMessages(prev => [...prev, botMessage]);
      }
      
    } catch (error) {
      console.error('Fetch Error:', error);
      const errorMessage = { 
        id: messages.length + 2, 
        text: `Sorry, I couldn't connect to the server. Make sure backend is running on port 8000. Error: ${error.message}`,
        sender: "bot",
        type: "text"
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      sendMessage();
    }
  };

  const PredictionCard = ({ data }) => {
    if (!data) return null;
    
    // Safe number parsing with fallbacks
    const isUp = data.prediction_direction === 'UP';
    const changePercent = parseFloat(data.changePercent || data.price_change_percent || 0);
    const changeDollars = parseFloat(data.changeDollars || data.price_change_dollars || 0);
    const currentPrice = parseFloat(data.current_price || 0);
    const prediction = parseFloat(data.prediction || 0);
    const confidencePercent = parseFloat(data.confidencePercent || (data.confidence * 100) || 0);
    const confidenceUp = parseFloat(data.confidence_up || 0);
    const confidenceDown = parseFloat(data.confidence_down || 0);
    const featuresUsed = parseInt(data.features_used || 0);
    const lowerRange = parseFloat(data.expected_range?.lower || currentPrice * 0.98);
    const upperRange = parseFloat(data.expected_range?.upper || currentPrice * 1.02);
    
    return (
      <div className="prediction-card">
        <div className="prediction-header">
          <div className="stock-symbol">
            <span className="symbol">{data.symbol}</span>
            <span className="stock-name">
              {data.symbol === 'AAPL' ? 'Apple Inc.' : 
               data.symbol === 'GOOGL' ? 'Alphabet Inc.' :
               data.symbol === 'MSFT' ? 'Microsoft Corp.' :
               data.symbol === 'TSLA' ? 'Tesla Inc.' :
               data.symbol === 'AMZN' ? 'Amazon.com Inc.' :
               data.symbol === 'META' ? 'Meta Platforms Inc.' :
               data.symbol === 'NVDA' ? 'NVIDIA Corp.' :
               data.symbol === 'RELIANCE.NS' ? 'Reliance Industries' : 'Stock'}
            </span>
          </div>
          <div className="prediction-horizon">
            <span className="horizon-badge">{data.horizon_days || 5}-Day Forecast</span>
            <span className="prediction-date">{data.prediction_date || 'Today'}</span>
          </div>
        </div>
        
        <div className="price-section">
          <div className="current-price">
            <div className="price-label">Current Price</div>
            <div className="price-value">${currentPrice.toFixed(2)}</div>
          </div>
          
          <div className="prediction-price">
            <div className="price-label">Expected Price (5 Days)</div>
            <div className="price-value predicted">${prediction.toFixed(2)}</div>
          </div>
        </div>

        <div className="movement-section">
          <div className="movement-card">
            <div className="movement-header">
              <span className="movement-label">Market Direction</span>
              <span className={`direction-badge ${isUp ? 'up' : 'down'}`}>
                {isUp ? '📈 UP' : '📉 DOWN'}
              </span>
            </div>
            <div className="movement-details">
              <div className="change-item">
                <span className="change-label">Points Change:</span>
                <span className={`change-value ${isUp ? 'positive' : 'negative'}`}>
                  {changeDollars >= 0 ? '+' : ''}${Math.abs(changeDollars).toFixed(2)}
                </span>
              </div>
              <div className="change-item">
                <span className="change-label">Percentage Change:</span>
                <span className={`change-value ${isUp ? 'positive' : 'negative'}`}>
                  {changePercent >= 0 ? '+' : ''}{Math.abs(changePercent).toFixed(2)}%
                </span>
              </div>
            </div>
          </div>
        </div>
        
        <div className="confidence-section">
          <div className="confidence-meter">
            <div className="meter-label">AI Confidence (Prediction: {isUp ? 'UP' : 'DOWN'})</div>
            <div className="meter-container">
              <div 
                className={`meter-fill ${isUp ? 'up' : 'down'}`}
                style={{ width: `${confidencePercent}%` }}
              ></div>
              <span className="meter-text">{confidencePercent.toFixed(1)}%</span>
            </div>
            <div className="confidence-details">
              <div className="confidence-item">
                <span className="label">📈 UP:</span>
                <span className="value">{confidenceUp.toFixed(1)}%</span>
              </div>
              <div className="confidence-item">
                <span className="label">📉 DOWN:</span>
                <span className="value">{confidenceDown.toFixed(1)}%</span>
              </div>
            </div>
          </div>
          
          <div className="features-count">
            <div className="features-label">Features Analyzed</div>
            <div className="features-value">{featuresUsed}</div>
          </div>
        </div>
        
        <div className="range-section">
          <div className="range-label">Expected Price Range (5 days)</div>
          <div className="range-bar">
            <div className="range-min">${lowerRange.toFixed(2)}</div>
            <div className="range-track">
              <div className="range-fill"></div>
              <div className="range-current" title="Current Price">${currentPrice.toFixed(2)}</div>
              <div className="range-prediction" title="Estimated Price">${prediction.toFixed(2)}</div>
            </div>
            <div className="range-max">${upperRange.toFixed(2)}</div>
          </div>
        </div>
        
        <div className="prediction-footer">
          <div className="model-info">
            <span className="model-badge">🤖 XGBoost Classifier</span>
            <span className="features-badge">{featuresUsed} features</span>
          </div>
          <div className="note">{data.note || 'AI-powered prediction'}</div>
        </div>
      </div>
    );
  };

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <h1>📈 AI Stock Predictor</h1>
          <p>Real-time stock forecasts powered by machine learning</p>
        </div>
        <div className="header-status">
          <div className="status-indicator connected"></div>
          <span>Model: Active</span>
        </div>
      </header>

      <div className="main-container">
        <div className="chat-section">
          <div className="chat-header">
            <h2>💬 AI Assistant Hub</h2>
            <div className="supported-stocks">
              <span className="stock-tag">📈 ML Prediction</span>
              <span className="stock-tag">📄 RAG Q&A</span>
            </div>
          </div>
          
          <div className="messages-container">
            <div className="messages">
              {messages.map((msg) => (
                <div 
                  key={msg.id} 
                  className={`message ${msg.sender === "user" ? "user-message" : "bot-message"}`}
                >
                  <div className="message-sender">
                    {msg.sender === "user" ? "👤 You" : "🤖 Assistant"}
                  </div>
                  <div className="message-text">{msg.text}</div>
                </div>
              ))}
              
              {loading && (
                <div className="message bot-message">
                  <div className="message-sender">🤖 Assistant</div>
                  <div className="message-text">
                    <div className="typing-indicator">
                      <span className="dot"></span>
                      <span className="dot"></span>
                      <span className="dot"></span>
                      <span>Analyzing market data...</span>
                    </div>
                  </div>
                </div>
              )}
            </div>
            
            <div className="input-area">
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask about stocks (AAPL, TSLA, MSFT...) or upload PDF for RAG Q&A"
                disabled={loading}
              />
              <button 
                onClick={sendMessage} 
                disabled={loading || !inputText.trim()}
                className={loading ? 'loading' : ''}
              >
                {loading ? (
                  <>
                    <span className="spinner"></span>
                    Processing...
                  </>
                ) : 'Send'}
              </button>
            </div>
            
            {/* RAG System Integrated Here */}
            <RagAssistant />
          </div>
        </div>
        
        <div className="prediction-section">
          <div className="prediction-header">
            <h2>📊 Live Prediction</h2>
            <div className="refresh-info">
              <span className="refresh-badge">Live</span>
              <span>Updates on query</span>
            </div>
          </div>
          
          {predictionData ? (
            <PredictionCard data={predictionData} />
          ) : (
            <div className="empty-prediction">
              <div className="empty-icon">📈</div>
              <h3>No Prediction Yet</h3>
              <p>Ask about a stock to see AI-powered predictions</p>
              <div className="suggestion">
                <strong>Try saying:</strong>
                <ul>
                  <li>"Predict AAPL stock"</li>
                  <li>"What about Tesla?"</li>
                  <li>"Microsoft forecast"</li>
                </ul>
              </div>
            </div>
          )}
          
          <div className="model-info-panel">
            <h4>🤖 Model Information</h4>
            <div className="model-details">
              <div className="model-detail">
                <span className="detail-label">Algorithm:</span>
                <span className="detail-value">XGBoost Regressor</span>
              </div>
              <div className="model-detail">
                <span className="detail-label">Features:</span>
                <span className="detail-value">16 Technical Indicators</span>
              </div>
              <div className="model-detail">
                <span className="detail-label">Horizon:</span>
                <span className="detail-value">5-Day Forecast</span>
              </div>
              <div className="model-detail">
                <span className="detail-label">Updated:</span>
                <span className="detail-value">Just now</span>
              </div>
            </div>
            <a 
              href="http://localhost:8000/api/stocks/model-status" 
              target="_blank" 
              rel="noreferrer"
              className="api-link"
            >
              View Model Details →
            </a>
          </div>
        </div>
      </div>

      <footer className="footer">
        <div className="footer-content">
          <div className="footer-links">
            <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer">
              API Documentation
            </a>
            <a href="http://localhost:8000/health" target="_blank" rel="noreferrer">
              System Health
            </a>
            <a href="http://localhost:8000/api/stocks/predict/AAPL" target="_blank" rel="noreferrer">
              Test Endpoint
            </a>
          </div>
          <div className="footer-status">
            <div className="status-item">
              <div className="status-dot backend"></div>
              <span>Backend: Running</span>
            </div>
            <div className="status-item">
              <div className="status-dot frontend"></div>
              <span>Frontend: Active</span>
            </div>
            <div className="status-item">
              <div className="status-dot model"></div>
              <span>AI Model: Loaded</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;