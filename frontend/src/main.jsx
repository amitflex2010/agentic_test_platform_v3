import React, { useState, useEffect } from "react";
import ReactDOM from "react-dom/client";
import ReactFlow from "reactflow";
import "reactflow/dist/style.css";
import { TestSummary, TestResultsTable } from "./components/Dashboard";
import "./styles/Dashboard.css";

function App() {
  const [file, setFile] = useState(null);
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Fetch historical runs on mount
  useEffect(() => {
    fetchRuns();
  }, []);

  const fetchRuns = async () => {
    try {
      const res = await fetch("http://localhost:8000/runs");
      const data = await res.json();
      setRuns(data);
    } catch (err) {
      console.error("Failed to fetch runs:", err);
    }
  };

  const runTests = async () => {
    if (!file) return;

    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch("http://localhost:8000/run", {
        method: "POST",
        body: formData
      });

      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }

      const data = await res.json();
      setRuns(prev => [...prev, ...data]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const clearResults = () => {
    setRuns([]);
  };

  const nodes = [
    { id: "Understand", position: { x: 0, y: 25 }, data: { label: "🧠 Understand" }, style: { background: '#dbeafe', border: '2px solid #3b82f6', borderRadius: '8px', padding: '10px' } },
    { id: "Plan", position: { x: 180, y: 25 }, data: { label: "📝 Plan" }, style: { background: '#fef3c7', border: '2px solid #f59e0b', borderRadius: '8px', padding: '10px' } },
    { id: "Execute", position: { x: 330, y: 25 }, data: { label: "⚡ Execute" }, style: { background: '#d1fae5', border: '2px solid #10b981', borderRadius: '8px', padding: '10px' } },
    { id: "Report", position: { x: 490, y: 25 }, data: { label: "📊 Report" }, style: { background: '#ede9fe', border: '2px solid #8b5cf6', borderRadius: '8px', padding: '10px' } }
  ];

  const edges = [
    { id: "e1", source: "Understand", target: "Plan", animated: true, style: { stroke: '#3b82f6' } },
    { id: "e2", source: "Plan", target: "Execute", animated: true, style: { stroke: '#f59e0b' } },
    { id: "e3", source: "Execute", target: "Report", animated: true, style: { stroke: '#10b981' } }
  ];

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>🤖 Agentic Test Platform</h1>
        <div className="upload-section">
          <input
            type="file"
            className="file-input"
            accept=".xlsx,.xls"
            onChange={e => setFile(e.target.files[0])}
          />
          {file && <span className="file-name">{file.name}</span>}
          <button
            className={`run-btn ${loading ? 'loading' : ''}`}
            onClick={runTests}
            disabled={!file || loading}
          >
            {loading ? '⏳ Running...' : '▶ Run Tests'}
          </button>
          {runs.length > 0 && (
            <button className="run-btn" style={{ background: '#6b7280' }} onClick={clearResults}>
              🗑 Clear
            </button>
          )}
        </div>
      </header>

      {error && (
        <div style={{ background: '#fee2e2', color: '#991b1b', padding: '12px 16px', borderRadius: '8px', marginBottom: '20px' }}>
          ⚠️ Error: {error}
        </div>
      )}

      <div className="workflow-section">
        <h2>🔄 Agent Pipeline</h2>
        <div style={{ height: 100 }}>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            fitView
            panOnDrag={false}
            zoomOnScroll={false}
            preventScrolling={false}
          />
        </div>
      </div>

      {runs.length > 0 && <TestSummary runs={runs} />}

      <TestResultsTable runs={runs} />
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
