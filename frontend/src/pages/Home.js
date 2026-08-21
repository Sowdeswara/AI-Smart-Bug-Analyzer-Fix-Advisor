import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getAnalytics } from "../api/bugApi";
import { renderSeverityDonut, renderDuplicateDonut, renderPriorityColumn, renderComponentsTreemap, renderExceptionsBar, renderRootCausePareto, RadialProgressSVG } from "../components/Charts";

function Home() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAnalytics()
      .then((json) => {
        setData(json.data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);



  return (
    <div style={{ width: "100%", maxWidth: "1240px", margin: "0 auto" }}>
      <header style={{ marginBottom: "2rem", display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
        <div>
          <h2 style={{ fontSize: "2rem", margin: "0 0 8px 0", color: "#0f172a" }}>Overview</h2>
          <p style={{ margin: 0, color: "#64748b", fontSize: "0.95rem" }}>System health and intelligence metrics</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => navigate("/submit")} style={{ padding: "10px 24px", fontSize: "1rem" }}>
          + New Bug Submission
        </button>
      </header>

      {loading ? (
        <div style={{ padding: "2rem", textAlign: "center", color: "#64748b" }}>Loading telemetry...</div>
      ) : (
        <>
          <div className="dashboard-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "16px", marginBottom: "24px" }}>
            <div className="card" style={{ padding: "20px" }}>
              <div style={{ fontSize: "0.85rem", color: "#64748b", fontWeight: 600, textTransform: "uppercase", marginBottom: "8px" }}>Total Submissions</div>
              <div style={{ fontSize: "2.5rem", color: "#0f172a", fontWeight: 700, fontFamily: "monospace" }}>{data?.total_submissions || 0}</div>
            </div>
            <div className="card" style={{ padding: "20px" }}>
              <div style={{ fontSize: "0.85rem", color: "#64748b", fontWeight: 600, textTransform: "uppercase", marginBottom: "8px" }}>Avg Execution Time</div>
              <div style={{ fontSize: "2.5rem", color: "#0f172a", fontWeight: 700, fontFamily: "monospace" }}>{data?.avg_execution_time_ms || 0}<span style={{fontSize: "1rem", color: "#64748b", marginLeft: "4px"}}>ms</span></div>
            </div>
            <div className="card" style={{ padding: "20px" }}>
              <RadialProgressSVG value={5} total={5} label="Active Agents" />
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "24px", marginBottom: "24px" }}>
            {renderSeverityDonut(data?.severity_distribution)}
            {renderDuplicateDonut(data?.duplicate_distribution)}
            
            {renderPriorityColumn(data?.priority_distribution)}
            {renderComponentsTreemap(data?.top_components, 5)}
            
            {renderRootCausePareto(data?.top_root_causes, 5)}
            {renderExceptionsBar(data?.top_exceptions, 5)}
          </div>

          <div className="card" style={{ borderLeft: "4px solid #10b981", marginBottom: "24px", padding: "20px" }}>
            <h3 className="card-title" style={{ borderBottom: "none", marginBottom: "8px", paddingBottom: "0" }}>Knowledge Base Growth</h3>
            <p style={{ color: "#475569", margin: "0 0 12px 0", fontSize: "0.9rem", lineHeight: "1.5" }}>
              The RAG vector database relies on explicit developer confirmations. Review AI analyses and confirm actual resolutions to capture institutional knowledge.
            </p>
            <div style={{ fontSize: "0.8rem", color: "#64748b", fontFamily: "monospace" }}>Status: ChromaDB Connected • Embeddings Active</div>
          </div>
        </>
      )}
    </div>
  );
}

export default Home;
