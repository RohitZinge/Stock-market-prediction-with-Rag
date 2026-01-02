import React, { useState } from 'react';

export default function ChatAssistant() {
  const [messages, setMessages] = useState([
    { id: 1, sender: 'bot', text: 'Hello — ask the knowledge assistant about uploaded docs.' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const sendQuery = async () => {
    if (!input.trim()) return;
    const userMsg = { id: messages.length + 1, sender: 'user', text: input };
    setMessages(m => [...m, userMsg]);
    setInput('');
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8100/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: input })
      });
      const data = await res.json();
      const botText = data.answer || 'No answer returned';
      const botMsg = { id: messages.length + 2, sender: 'bot', text: botText, sources: data.sources || [] };
      setMessages(m => [...m, botMsg]);
    } catch (e) {
      setMessages(m => [...m, { id: m.length + 1, sender: 'bot', text: 'Error contacting RAG service.' }]);
    } finally {
      setLoading(false);
    }
  };

  const uploadPdf = async (file) => {
    if (!file) return;
    setLoading(true);
    const form = new FormData();
    form.append('file', file, file.name);
    try {
      const res = await fetch('http://localhost:8100/ingest/pdf', { method: 'POST', body: form });
      const data = await res.json();
      setMessages(m => [...m, { id: m.length + 1, sender: 'bot', text: `Ingestion: ${data.details}` }]);
    } catch (e) {
      setMessages(m => [...m, { id: m.length + 1, sender: 'bot', text: 'PDF ingestion failed.' }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rag-chat">
      <h3>Knowledge Assistant</h3>
      <div className="rag-messages" style={{maxHeight: 220, overflowY: 'auto'}}>
        {messages.map(m => (
          <div key={m.id} className={`message ${m.sender === 'user' ? 'user-message' : 'bot-message'}`}>
            <div className="message-sender">{m.sender === 'user' ? 'You' : 'Assistant'}</div>
            <div className="message-text">{m.text}</div>
            {m.sources && m.sources.length > 0 && (
              <div className="sources">Sources: {m.sources.map(s => s.source || s.filename || s.url).join(', ')}</div>
            )}
          </div>
        ))}
      </div>

      <div className="rag-input" style={{display: 'flex', gap: 8, marginTop: 8}}>
        <input value={input} onChange={e => setInput(e.target.value)} placeholder="Ask the knowledge base..." />
        <button onClick={sendQuery} disabled={loading || !input.trim()}>{loading ? '...' : 'Ask'}</button>
      </div>

      <div style={{marginTop: 8}}>
        <label style={{fontSize: 12}}>Upload PDF to add to knowledge base:</label>
        <input type="file" accept="application/pdf" onChange={e => uploadPdf(e.target.files[0])} />
      </div>
    </div>
  );
}
