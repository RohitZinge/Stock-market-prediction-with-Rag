import React, { useState } from 'react';

export default function PdfUpload() {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState('');

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
    setStatus('');
  };

  const handleUpload = async () => {
    if (!file) {
      setStatus('Please select a PDF file.');
      return;
    }
    setStatus('Uploading...');
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await fetch('http://localhost:8100/ingest/pdf', {
        method: 'POST',
        body: formData,
      });
      if (!res.ok) {
        const err = await res.json();
        setStatus('Error: ' + (err.detail || res.statusText));
        return;
      }
      const data = await res.json();
      setStatus('Success! ' + data.details);
    } catch (err) {
      setStatus('Upload failed: ' + err.message);
    }
  };

  return (
    <div style={{margin: '24px 0', padding: 16, border: '1px solid #eee', borderRadius: 8}}>
      <h3>Upload PDF to Knowledge Base</h3>
      <input type="file" accept="application/pdf" onChange={handleFileChange} />
      <button onClick={handleUpload} style={{marginLeft: 8}}>Upload</button>
      <div style={{marginTop: 8, color: status.startsWith('Success') ? 'green' : 'red'}}>{status}</div>
    </div>
  );
}
