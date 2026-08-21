import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getAnalytics } from "../api/bugApi";
import { renderSeverityDonut, renderDuplicateDonut, renderPriorityColumn, renderComponentsTreemap, renderRootCausePareto, renderExceptionsBar } from "../components/Charts";
import "../App.css";

function Analytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    getAnalytics()
      .then((json) => {
        setData(json.data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.detail || "Failed to load analytics");
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="container">
        <h2 className="title">Defect Pattern Analytics</h2>
        <div className="loading-spinner">Loading analytics...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container">
        <h2 className="title">Defect Pattern Analytics</h2>
        <div className="error-message">Error: {error}</div>
        <div className="mt-6">
            <Link to="/" className="btn-primary">Return Home</Link>
        </div>
      </div>
    );
  }

  if (!data || data.total_submissions === 0) {
    return (
      <div className="container">
        <h2 className="title">Defect Pattern Analytics</h2>
        <p>No historical bugs have been analyzed yet.</p>
        <div className="mt-6">
            <Link to="/" className="btn-primary">Return Home</Link>
        </div>
      </div>
    );
  }



  return (
    <div className="page-container-wide">
      <header className="dashboard-header" style={{ marginBottom: "2rem" }}>
        <div>
          <h2 className="page-title" style={{ margin: 0 }}>Defect Pattern Analytics</h2>
          <p className="pipeline-notice-sub">SQLite Persistence Telemetry Dashboard</p>
        </div>
        <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
          <Link to="/" className="btn-primary" style={{ padding: "8px 16px", textDecoration: "none" }}>Back to Dashboard</Link>
        </div>
      </header>

      <div className="summary-banner" style={{ marginBottom: "2rem", padding: "1.5rem", background: "#ffffff", borderRadius: "12px", border: "1px solid #e2e8f0", boxShadow: "0 4px 6px -1px rgba(0,0,0,0.05)" }}>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "1rem" }}>
          <div>
            <div style={{ fontSize: "0.875rem", color: "#64748b", fontWeight: "600", textTransform: "uppercase", marginBottom: "8px" }}>Total Submissions</div>
            <div style={{ fontSize: "2.5rem", color: "#0f172a", fontWeight: "700", fontFamily: "monospace" }}>{data.total_submissions}</div>
          </div>
          <div>
            <div style={{ fontSize: "0.875rem", color: "#64748b", fontWeight: "600", textTransform: "uppercase", marginBottom: "8px" }}>Avg Execution Time</div>
            <div style={{ fontSize: "2.5rem", color: "#0f172a", fontWeight: "700", fontFamily: "monospace" }}>{data.avg_execution_time_ms} <span style={{fontSize: "1rem"}}>ms</span></div>
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(400px, 1fr))", gap: "1.5rem" }}>
        {renderSeverityDonut(data.severity_distribution)}
        {renderDuplicateDonut(data.duplicate_distribution)}
        
        {renderPriorityColumn(data.priority_distribution)}
        {renderComponentsTreemap(data.top_components)}
        
        {renderRootCausePareto(data.top_root_causes)}
        {renderExceptionsBar(data.top_exceptions)}
      </div>
    </div>
  );
}

export default Analytics;
