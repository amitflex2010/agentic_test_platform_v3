
import React, { useState } from "react";
import ReactDOM from "react-dom/client";
import ReactFlow from "reactflow";
import "reactflow/dist/style.css";

function App() {
  const [file, setFile] = useState(null);
  const [runs, setRuns] = useState([]);

  const runTests = async () => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch("http://localhost:8000/run", {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    setRuns(data);
  };

  const nodes = [
    { id: "Understand", position: { x: 0, y: 0 }, data: { label: "Understand" } },
    { id: "Plan", position: { x: 200, y: 0 }, data: { label: "Plan" } },
    { id: "Execute", position: { x: 400, y: 0 }, data: { label: "Execute" } },
    { id: "Report", position: { x: 600, y: 0 }, data: { label: "Report" } }
  ];

  const edges = [
    { id: "e1", source: "Understand", target: "Plan" },
    { id: "e2", source: "Plan", target: "Execute" },
    { id: "e3", source: "Execute", target: "Report" }
  ];

  return (
    <div style={{ padding: 20 }}>
      <h1>Agentic Test Platform</h1>

      <input type="file" onChange={e => setFile(e.target.files[0])} />
      <button onClick={runTests} disabled={!file}>Run Tests</button>

      <div style={{ height: 200, marginTop: 20 }}>
        <ReactFlow nodes={nodes} edges={edges} />
      </div>

      <h2>Results</h2>
      <pre>{JSON.stringify(runs, null, 2)}</pre>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
