import React, { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

/**
 * SubmissionResult.js
 *
 * Professional AI Bug Analysis Dashboard.
 * Displays:
 * 1. Submitted Bug Details
 * 2. Rule-Based Analysis (Severity, Root Cause)
 * 3. Recommended Fixes
 * 4. Historical Similar Bugs (RAG)
 * 5. Retrieval Metadata & Matching Factors
 */

function getSeverityClass(severity) {
  if (!severity) return "severity-unknown";
  const s = severity.toLowerCase();
  if (["critical", "blocker"].includes(s)) return "severity-critical";
  if (["high", "major"].includes(s)) return "severity-high";
  if (["medium", "normal"].includes(s)) return "severity-medium";
  if (["low", "minor", "trivial", "enhancement"].includes(s)) return "severity-low";
  return "severity-unknown";
}

function SubmissionResult() {
  const location = useLocation();
  const navigate = useNavigate();
  const [selectedBug, setSelectedBug] = useState(null);

  const submissionData = location.state?.submissionData;

  if (!submissionData) {
    return (
      <div className="page-container">
        <h2 className="page-title">No Data Found</h2>
        <p className="page-description">Please submit a bug report first.</p>
        <button type="button" className="btn btn-primary" onClick={() => navigate("/submit")}>
          Go to Submission
        </button>
      </div>
    );
  }

  const {
    bug_title,
    bug_description,
    uploaded_files = [],
    analysis = {},
    historical_bugs = [],
    retrieval_metadata = {}
  } = submissionData;

  const {
    severity = "Unknown",
    category = "Unknown",
    root_cause = "No analysis available.",
    confidence = 0,
    recommended_fix = []
  } = analysis;

  return (
    <div className="page-container-wide">
      <div className="dashboard-header">
        <h1 className="page-title" style={{ margin: 0 }}>AI Bug Analysis Dashboard</h1>
        <button type="button" className="btn btn-primary" onClick={() => navigate("/submit")}>
          Analyze Another Bug
        </button>
      </div>

      <div className="dashboard-grid">
        {/* Left Column */}
        <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
          
          {/* Analysis Card */}
          <div className="card">
            <h2 className="card-title">Rule-Based Analysis</h2>
            <div className="data-row">
              <span className="data-label">Severity</span>
              <span className={`severity-badge ${getSeverityClass(severity)}`}>{severity}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Category</span>
              <span className="data-value">{category}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Confidence</span>
              <span className="data-value">{confidence}%</span>
            </div>
            <div style={{ marginTop: "16px" }}>
              <span className="data-label" style={{ display: "block", marginBottom: "8px" }}>Likely Root Cause</span>
              <p style={{ margin: 0, color: "#1e293b", lineHeight: 1.6 }}>{root_cause}</p>
            </div>
          </div>

          {/* Recommended Fixes */}
          <div className="card">
            <h2 className="card-title">Recommended Investigation</h2>
            {recommended_fix.length > 0 ? (
              <ol className="fixes-list">
                {recommended_fix.map((fix, idx) => (
                  <li key={idx}>{fix}</li>
                ))}
              </ol>
            ) : (
              <p style={{ color: "#64748b" }}>No recommendations available.</p>
            )}
          </div>

          {/* Submitted Bug Details */}
          <div className="card">
            <h2 className="card-title">Submitted Bug</h2>
            <div className="data-row">
              <span className="data-label">Title</span>
              <span className="data-value">{bug_title}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Files Attached</span>
              <span className="data-value">{uploaded_files.length}</span>
            </div>
            <div style={{ marginTop: "16px" }}>
              <span className="data-label" style={{ display: "block", marginBottom: "8px" }}>Description Preview</span>
              <div className="result-text-block" style={{ maxHeight: "150px" }}>
                {bug_description}
              </div>
            </div>
          </div>

        </div>

        {/* Right Column */}
        <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
          
          {/* Retrieval Stats */}
          <div className="card">
            <h2 className="card-title">Retrieval Augmented Generation (RAG)</h2>
            <p style={{ fontSize: "0.9rem", color: "#475569", lineHeight: 1.5, marginTop: 0 }}>
              Searched through <strong>176,439 historical bug chunks</strong> in the Defect Knowledge Base using semantic embeddings.
            </p>
            <div className="data-row">
              <span className="data-label">Query Time</span>
              <span className="data-value">{retrieval_metadata.query_time_ms} ms</span>
            </div>
            <div className="data-row">
              <span className="data-label">Embedding Model</span>
              <span className="data-value">{retrieval_metadata.embedding_model}</span>
            </div>
          </div>

          {/* Historical Bugs */}
          <div className="card">
            <h2 className="card-title">Top Historical Similar Bugs</h2>
            {historical_bugs.length > 0 ? (
              <div>
                {historical_bugs.map((bug, idx) => (
                  <div key={idx} className="bug-card">
                    <div className="bug-card-header">
                      <span style={{ fontWeight: 700, color: "#2563eb" }}>{bug.project} / {bug.bug_id}</span>
                      <span className={`severity-badge ${getSeverityClass(bug.severity)}`}>{bug.severity}</span>
                    </div>
                    <h3 className="bug-card-title">Similarity: {bug.similarity}%</h3>
                    <p className="bug-card-summary">
                      {bug.summary && bug.summary.length > 100 
                        ? bug.summary.substring(0, 100) + "..." 
                        : bug.summary}
                    </p>
                    <button className="btn btn-secondary" style={{ padding: "6px 12px", fontSize: "0.8rem" }} onClick={() => setSelectedBug(bug)}>
                      View Details & Matching Factors
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: "#64748b" }}>No similar historical bugs found.</p>
            )}
          </div>

        </div>
      </div>

      {/* Modal for Bug Details */}
      {selectedBug && (
        <div className="modal-overlay" onClick={() => setSelectedBug(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 style={{ margin: 0, color: "#0f172a" }}>Historical Bug Details</h2>
              <button className="modal-close-btn" onClick={() => setSelectedBug(null)}>×</button>
            </div>
            
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "24px", marginBottom: "24px" }}>
              <div>
                <div className="data-row"><span className="data-label">Project</span><span className="data-value">{selectedBug.project}</span></div>
                <div className="data-row"><span className="data-label">Bug ID</span><span className="data-value">{selectedBug.bug_id}</span></div>
                <div className="data-row"><span className="data-label">Status</span><span className="data-value">{selectedBug.status}</span></div>
              </div>
              <div>
                <div className="data-row"><span className="data-label">Severity</span><span className={`severity-badge ${getSeverityClass(selectedBug.severity)}`}>{selectedBug.severity}</span></div>
                <div className="data-row"><span className="data-label">Component</span><span className="data-value">{selectedBug.component}</span></div>
                <div className="data-row"><span className="data-label">Similarity</span><span className="data-value">{selectedBug.similarity}%</span></div>
              </div>
            </div>

            <div style={{ marginBottom: "24px" }}>
              <h3 style={{ fontSize: "1.05rem", marginBottom: "8px", color: "#1e293b" }}>Summary</h3>
              <p style={{ margin: 0, color: "#334155", lineHeight: 1.5 }}>{selectedBug.summary}</p>
            </div>

            {selectedBug.resolution && (
              <div style={{ marginBottom: "24px", padding: "12px", backgroundColor: "#dcfce7", borderRadius: "6px", border: "1px solid #bbf7d0" }}>
                <h3 style={{ fontSize: "1rem", margin: "0 0 4px 0", color: "#166534" }}>Resolution</h3>
                <p style={{ margin: 0, color: "#15803d" }}>{selectedBug.resolution}</p>
              </div>
            )}

            <div style={{ marginBottom: "24px" }}>
              <h3 style={{ fontSize: "1.05rem", marginBottom: "12px", color: "#1e293b", borderBottom: "1px solid #e2e8f0", paddingBottom: "8px" }}>Matching Factors</h3>
              <div className="factors-grid">
                <div className="factor-card">
                  <div className="factor-card-title">Exception Type</div>
                  <div className="factor-card-value">{selectedBug.matching_factors?.exception_type ? "Match ✔" : "No Direct Match"}</div>
                </div>
                <div className="factor-card">
                  <div className="factor-card-title">Stack Trace Overlap</div>
                  <div className="factor-card-value">{selectedBug.matching_factors?.stack_trace_similarity}%</div>
                </div>
                <div className="factor-card">
                  <div className="factor-card-title">Keyword Density</div>
                  <div className="factor-card-value">{selectedBug.matching_factors?.keywords}%</div>
                </div>
                <div className="factor-card">
                  <div className="factor-card-title">Component Alignment</div>
                  <div className="factor-card-value">{selectedBug.matching_factors?.component}</div>
                </div>
              </div>
            </div>

          </div>
        </div>
      )}

    </div>
  );
}

export default SubmissionResult;
