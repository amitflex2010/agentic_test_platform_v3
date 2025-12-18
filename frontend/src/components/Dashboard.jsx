import React from 'react';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import '../styles/Dashboard.css';

const COLORS = {
  pass: '#10b981',
  fail: '#ef4444',
  unknown: '#6b7280'
};

function StatCard({ title, value, subtitle, type }) {
  const colorClass = type === 'pass' ? 'stat-pass' : type === 'fail' ? 'stat-fail' : '';
  return (
    <div className={`stat-card ${colorClass}`}>
      <div className="stat-value">{value}</div>
      <div className="stat-title">{title}</div>
      {subtitle && <div className="stat-subtitle">{subtitle}</div>}
    </div>
  );
}

function TestSummary({ runs }) {
  const total = runs.length;
  const passed = runs.filter(r => r.execution_result?.status === 'PASS').length;
  const failed = runs.filter(r => r.execution_result?.status === 'FAIL').length;
  const passRate = total > 0 ? ((passed / total) * 100).toFixed(1) : 0;

  const pieData = [
    { name: 'Passed', value: passed },
    { name: 'Failed', value: failed }
  ];

  const testTypeData = [
    { name: 'UI Tests', passed: runs.filter(r => r.test_type === 'UI' && r.execution_result?.status === 'PASS').length, 
      failed: runs.filter(r => r.test_type === 'UI' && r.execution_result?.status === 'FAIL').length },
    { name: 'API Tests', passed: runs.filter(r => r.test_type === 'API' && r.execution_result?.status === 'PASS').length,
      failed: runs.filter(r => r.test_type === 'API' && r.execution_result?.status === 'FAIL').length }
  ];

  return (
    <div className="summary-section">
      <h2>📊 Test Summary</h2>
      <div className="stats-grid">
        <StatCard title="Total Tests" value={total} />
        <StatCard title="Passed" value={passed} type="pass" />
        <StatCard title="Failed" value={failed} type="fail" />
        <StatCard title="Pass Rate" value={`${passRate}%`} subtitle={passed > failed ? '✓ Good' : '⚠ Needs attention'} />
      </div>

      <div className="charts-grid">
        <div className="chart-container">
          <h3>Pass/Fail Distribution</h3>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={80} dataKey="value" label={({ name, value }) => `${name}: ${value}`}>
                <Cell fill={COLORS.pass} />
                <Cell fill={COLORS.fail} />
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-container">
          <h3>Results by Test Type</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={testTypeData}>
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="passed" fill={COLORS.pass} name="Passed" />
              <Bar dataKey="failed" fill={COLORS.fail} name="Failed" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

function TestResultsTable({ runs }) {
  if (runs.length === 0) {
    return <div className="empty-state">No test results yet. Upload an Excel file and run tests.</div>;
  }

  return (
    <div className="results-section">
      <h2>📋 Test Results Details</h2>
      <div className="table-container">
        <table className="results-table">
          <thead>
            <tr>
              <th>Test ID</th>
              <th>Type</th>
              <th>Title</th>
              <th>Status</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run, idx) => (
              <TestResultRow key={idx} run={run} />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function TestResultRow({ run }) {
  const [expanded, setExpanded] = React.useState(false);
  const status = run.execution_result?.status || 'UNKNOWN';
  const statusClass = status === 'PASS' ? 'status-pass' : status === 'FAIL' ? 'status-fail' : 'status-unknown';

  return (
    <>
      <tr className="result-row" onClick={() => setExpanded(!expanded)}>
        <td><code>{run.test_id}</code></td>
        <td><span className={`type-badge type-${run.test_type?.toLowerCase()}`}>{run.test_type}</span></td>
        <td>{run.test_title || 'N/A'}</td>
        <td><span className={`status-badge ${statusClass}`}>{status}</span></td>
        <td><button className="expand-btn">{expanded ? '▼' : '▶'} Details</button></td>
      </tr>
      {expanded && (
        <tr className="expanded-row">
          <td colSpan="5">
            <TestDetails run={run} />
          </td>
        </tr>
      )}
    </>
  );
}

function TestDetails({ run }) {
  return (
    <div className="test-details">
      <div className="details-grid">
        <div className="detail-section">
          <h4>🎯 Intent</h4>
          <pre>{JSON.stringify(run.intent, null, 2)}</pre>
        </div>
        <div className="detail-section">
          <h4>📝 Test Plan</h4>
          <pre>{JSON.stringify(run.test_plan, null, 2)}</pre>
        </div>
        <div className="detail-section">
          <h4>⚡ Execution Result</h4>
          <pre>{JSON.stringify(run.execution_result, null, 2)}</pre>
        </div>
        <div className="detail-section">
          <h4>📄 Report</h4>
          <pre className="report-pre">{run.report}</pre>
        </div>
      </div>
      <div className="agent-trace">
        <strong>Agent Trace:</strong> {run.agent_trace?.join(' → ')}
      </div>
    </div>
  );
}

export { TestSummary, TestResultsTable };

