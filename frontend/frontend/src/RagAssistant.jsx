import React, { useState } from 'react';

export default function RagAssistant() {
  const [file, setFile] = useState(null);
  const [uploadStatus, setUploadStatus] = useState('');
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(false);

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
    setUploadStatus('');
  };

  const handleUpload = async () => {
    if (!file) {
      setUploadStatus('Please select a PDF file.');
      return;
    }
    setUploadStatus('Uploading...');
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await fetch('http://localhost:8100/ingest/pdf', {
        method: 'POST',
        body: formData,
      });
      if (!res.ok) {
        const err = await res.json();
        setUploadStatus('Error: ' + (err.detail || res.statusText));
        return;
      }
      const data = await res.json();
      setUploadStatus('Success! ' + data.details);
    } catch (err) {
      setUploadStatus('Upload failed: ' + err.message);
    }
  };

  const handleAsk = async () => {
    if (!question.trim()) return;
    setLoading(true);
    setAnswer('');
    try {
      const res = await fetch('http://localhost:8100/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      });
      const data = await res.json();
      if (data.answer) setAnswer(data.answer);
      else setAnswer('No answer found.');
    } catch (err) {
      setAnswer('Error: ' + err.message);
    }
    setLoading(false);
  };

  return (
    <div className="rag-assistant-container">
      <div className="rag-header">
        <h3>📚 RAG Knowledge Assistant</h3>
        <span className="rag-badge">Document Q&A</span>
      </div>
      
      <div className="rag-upload-section">
        <div className="rag-file-input-wrapper">
          <label htmlFor="pdf-upload" className="rag-file-label">
            {file ? `📄 ${file.name}` : '📁 Choose PDF File'}
          </label>
          <input 
            id="pdf-upload"
            type="file" 
            accept="application/pdf" 
            onChange={handleFileChange}
            className="rag-file-input"
          />
          <button onClick={handleUpload} className="rag-upload-btn">
            📤 Upload
          </button>
        </div>
        {uploadStatus && (
          <div className={`rag-status ${uploadStatus.startsWith('Success') ? 'success' : 'error'}`}>
            {uploadStatus.startsWith('Success') ? '✅' : '❌'} {uploadStatus}
          </div>
        )}
      </div>
      
      <div className="rag-divider"></div>
      
      <div className="rag-query-section">
        <div className="rag-input-group">
          <input
            type="text"
            value={question}
            onChange={e => setQuestion(e.target.value)}
            placeholder="💬 Ask a question about your PDFs..."
            className="rag-question-input"
            onKeyPress={(e) => e.key === 'Enter' && handleAsk()}
          />
          <button 
            onClick={handleAsk} 
            className="rag-ask-btn" 
            disabled={loading || !question.trim()}
          >
            {loading ? '⏳ Processing...' : '🔍 Ask'}
          </button>
        </div>
        
        {answer && (
          <div className="rag-answer-box">
            <div className="rag-answer-header">💡 Answer:</div>
            <div className="rag-answer-content">
              {answer}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
