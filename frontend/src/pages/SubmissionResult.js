import React, { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

/**
 * SubmissionResult.js
 *
 * Enterprise AI Bug Analysis Dashboard.
 * Multi-Agent Pipeline: Retrieval -> Triage Agent -> Log Analysis Agent -> Storage
 * 
 * Features:
 * - High-resolution stage timings
 * - Consolidated Analysis Summary
 * - Clean human-readable Priority mapping (e.g. Critical (P0))
 * - Formatted, scoring-free Evidence chips
 * - Vertical interactive Code Path trace
 * - Clamped historical bug cards with full-detail modal
 * - Professional enterprise typography without decorative emojis
 */

function formatTiming(ms, displayStr) {
  if (displayStr && typeof displayStr === "string" && displayStr.trim().length > 0) {
    return displayStr;
  }
  if (ms === undefined || ms === null) return "< 0.1 ms";
  const num = typeof ms === "number" ? ms : parseFloat(ms);
  if (isNaN(num) || num <= 0) return "< 0.1 ms";
  if (num < 0.01) return "< 0.01 ms";
  if (num < 1.0) return `${num.toFixed(2)} ms`;
  if (num < 1000.0) return `${num.toFixed(1)} ms`;
  return `${(num / 1000.0).toFixed(2)} s`;
}

function getSeverityClass(severity) {
  if (!severity) return "severity-unknown";
  const s = severity.toLowerCase();
  if (["critical", "blocker", "s1", "s2"].some((k) => s.includes(k))) return "severity-critical";
  if (["high", "major", "s3"].some((k) => s.includes(k))) return "severity-high";
  if (["medium", "normal", "s4"].some((k) => s.includes(k))) return "severity-medium";
  if (["low", "minor", "trivial", "enhancement", "s5"].some((k) => s.includes(k))) return "severity-low";
  return "severity-unknown";
}

function formatSeverity(severity) {
  if (!severity) return "S4 – Minor";
  const s = String(severity).trim();
  if (s.startsWith("S1") || s.toLowerCase() === "blocker") return "S1 – Blocker";
  if (s.startsWith("S2") || s.toLowerCase() === "critical") return "S2 – Critical";
  if (s.startsWith("S3") || s.toLowerCase() === "high" || s.toLowerCase() === "major") return "S3 – Major";
  if (s.startsWith("S4") || s.toLowerCase() === "medium" || s.toLowerCase() === "minor") return "S4 – Minor";
  if (s.startsWith("S5") || s.toLowerCase() === "low" || s.toLowerCase() === "trivial") return "S5 – Trivial / Low";
  return severity;
}

function formatPriority(priority) {
  if (!priority) return "P3 – Medium";
  const p = String(priority).trim();
  if (p.startsWith("P1") || p.toUpperCase() === "P0" || p.toLowerCase().includes("highest") || p.toLowerCase().includes("immediate")) return "P1 – Highest";
  if (p.startsWith("P2") || p.toLowerCase().includes("high")) return "P2 – High";
  if (p.startsWith("P3") || p.toLowerCase().includes("medium")) return "P3 – Medium";
  if (p.startsWith("P4") || p.toLowerCase().includes("low")) return "P4 – Low";
  if (p.startsWith("P5") || p.toLowerCase().includes("lowest") || p.toLowerCase().includes("trivial")) return "P5 – Lowest";
  return priority;
}

function cleanEvidenceText(text) {
  if (!text || typeof text !== "string") return text;

  let cleaned = text.trim();

  // Clean historical consensus calculation details
  if (cleaned.toLowerCase().includes("historical consensus")) {
    return "Historical Evidence: Corroborated by top similar defects";
  }

  // Remove raw heuristic scores like (+30), (+20), (+8)
  cleaned = cleaned.replace(/\s*\(\+[0-9.]+\)/g, "");

  // Clean Crash indicator
  if (/^crash indicator:\s*'([^']+)'/i.test(cleaned)) {
    const match = cleaned.match(/^crash indicator:\s*'([^']+)'/i);
    const keyword = match ? match[1] : "crash";
    return `Crash Indicator: Keyword '${keyword}' detected`;
  }

  // Clean Failure behaviour / behavior
  if (/^failure behaviou?r:\s*'([^']+)'/i.test(cleaned)) {
    const match = cleaned.match(/^failure behaviou?r:\s*'([^']+)'/i);
    const keyword = match ? match[1] : "";
    return `Failure Indicator: ${keyword.charAt(0).toUpperCase() + keyword.slice(1)} detected`;
  }

  // Clean Detected exception
  if (/^detected exception:\s*(.+)$/i.test(cleaned)) {
    const match = cleaned.match(/^detected exception:\s*(.+)$/i);
    return `Detected Exception: ${match ? match[1] : ""}`;
  }

  return cleaned;
}

function getEvidenceBadgeClass(evidenceText) {
  const text = String(evidenceText).toLowerCase();
  if (text.includes("language:") || text.includes("framework:")) return "evidence-chip-lang";
  if (text.includes("exception:") || text.includes("detected exception")) return "evidence-chip-exception";
  if (text.includes("stack frame") || text.includes("frames:")) return "evidence-chip-trace";
  if (text.includes("crash") || text.includes("failure")) return "evidence-chip-failure";
  if (text.includes("historical") || text.includes("consensus")) return "evidence-chip-historical";
  return "evidence-chip-default";
}

/**
 * Vertical Code Path Stack Trace Component
 */
function CodePathViewer({ codePath = [] }) {
  const [expanded, setExpanded] = useState(false);
  if (!codePath || codePath.length === 0) return null;

  const displayFrames = expanded ? codePath : codePath.slice(0, 3);
  const hasMore = codePath.length > 3;

  return (
    <div className="code-path-viewer">
      <div className="code-path-header">
        <span className="code-path-title">Execution Call Hierarchy ({codePath.length} frames)</span>
        {hasMore && (
          <button
            type="button"
            className="code-path-toggle-btn"
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? "Show Less" : `+${codePath.length - 3} More Frames`}
          </button>
        )}
      </div>
      <div className="code-path-sequence">
        {displayFrames.map((frame, index) => {
          const match = frame.match(/^(.*?)(?:\((.*?)\)| at (.*)|:(\d+).*|$)/);
          const methodOrCall = match && match[1] ? match[1].trim() : frame;
          const location = (match && (match[2] || match[3] || match[4])) ? (match[2] || match[3] || match[4]).trim() : null;

          return (
            <React.Fragment key={index}>
              <div className={`code-path-node ${index === 0 ? "code-path-node-root" : ""}`}>
                <span className="code-path-index">#{index + 1}</span>
                <div className="code-path-content">
                  <div className="code-path-call">{methodOrCall}</div>
                  {location && <div className="code-path-location">{location}</div>}
                </div>
              </div>
              {index < displayFrames.length - 1 && (
                <div className="code-path-connector">
                  <span className="connector-line"></span>
                  <span className="connector-arrow">↓</span>
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
}

/**
 * Numbered Decision Steps
 */
function DecisionProcessViewer({ text }) {
  if (!text) return <p style={{ color: "#64748b", margin: 0 }}>No decision trace recorded.</p>;

  const lines = text.split("\n").filter((line) => line.trim().length > 0);

  return (
    <div className="decision-steps-container">
      {lines.map((line, idx) => {
        const cleaned = line.replace(/^\d+\.\s*/, "");
        return (
          <div key={idx} className="decision-step-row">
            <span className="decision-step-num">{idx + 1}</span>
            <span className="decision-step-text">{cleaned}</span>
          </div>
        );
      })}
    </div>
  );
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
    retrieval_metadata = {},
    agent_executions = [],
    execution_timeline = null,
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
      {/* Dashboard Top Header */}
      <div className="dashboard-header">
        <div>
          <h1 className="page-title" style={{ margin: 0 }}>Bug Analysis Dashboard</h1>
          <p className="pipeline-notice-sub">
            Multi-Agent Execution Pipeline: Retrieval → Triage Agent → Log Analysis Agent → Storage
          </p>
        </div>
        <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
          {submissionData.submission_id && (
            <span className="submission-id-pill" title={submissionData.submission_id}>
              ID: {submissionData.submission_id.substring(0, 12)}...
            </span>
          )}
          <button type="button" className="btn btn-primary" onClick={() => navigate("/submit")}>
            Analyze Another Bug
          </button>
        </div>
      </div>

      {/* Execution Timeline */}
      {execution_timeline && (
        <div className="execution-timeline-card">
          <div className="timeline-title-row">
            <span className="timeline-header-title">Multi-Agent Execution Timeline</span>
            <span className="timeline-total-badge">
              Total: {formatTiming(execution_timeline.total_ms, execution_timeline.total_display)}
            </span>
          </div>
          <div className="execution-timeline">
            <div className="timeline-step">
              <div className="timeline-icon-node">1</div>
              <span className="timeline-step-name">Bug Submission</span>
              <span className="timeline-step-time">Ingest</span>
            </div>
            <span className="timeline-arrow">→</span>

            <div className="timeline-step">
              <div className="timeline-icon-node">2</div>
              <span className="timeline-step-name">Retrieval</span>
              <span className="timeline-step-time">
                {formatTiming(execution_timeline.retrieval_ms, execution_timeline.retrieval_display)}
              </span>
            </div>
            <span className="timeline-arrow">→</span>

            <div className="timeline-step">
              <div className="timeline-icon-node">3</div>
              <span className="timeline-step-name">Triage Agent</span>
              <span className="timeline-step-time">
                {formatTiming(execution_timeline.triage_ms, execution_timeline.triage_display)}
              </span>
            </div>
            <span className="timeline-arrow">→</span>

            <div className="timeline-step">
              <div className="timeline-icon-node">4</div>
              <span className="timeline-step-name">Log Analysis Agent</span>
              <span className="timeline-step-time">
                {formatTiming(execution_timeline.log_analysis_ms, execution_timeline.log_analysis_display)}
              </span>
            </div>
            <span className="timeline-arrow">→</span>

            <div className="timeline-step">
              <div className="timeline-icon-node">5</div>
              <span className="timeline-step-name">Analysis Context</span>
              <span className="timeline-step-time">Unified</span>
            </div>
            <span className="timeline-arrow">→</span>

            <div className="timeline-step">
              <div className="timeline-icon-node">6</div>
              <span className="timeline-step-name">Storage</span>
              <span className="timeline-step-time">
                {formatTiming(execution_timeline.storage_ms, execution_timeline.storage_display)}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Main Grid */}
      <div className="dashboard-grid">
        {/* Left Column */}
        <div className="grid-column">
          
          {/* Analysis Summary Card */}
          <div className="card">
            <h2 className="card-title">Analysis Summary</h2>
            <div className="data-row">
              <span className="data-label">Severity</span>
              <span className={`severity-badge ${getSeverityClass(severity)}`}>{formatSeverity(severity)}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Category / Component</span>
              <span className="data-value">{category}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Confidence Score</span>
              <span className="data-value">{confidence}%</span>
            </div>
            <div style={{ marginTop: "16px" }}>
              <span className="data-label" style={{ display: "block", marginBottom: "8px" }}>Likely Root Cause</span>
              <p className="root-cause-text">{root_cause}</p>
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
              <p style={{ color: "#64748b", margin: 0 }}>No recommendations available.</p>
            )}
          </div>

          {/* Submitted Bug Details */}
          <div className="card">
            <h2 className="card-title">Submitted Bug Details</h2>
            <div className="data-row">
              <span className="data-label">Title</span>
              <span className="data-value" style={{ fontWeight: 600 }}>{bug_title}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Files Attached</span>
              <span className="data-value">{uploaded_files.length}</span>
            </div>
            <div style={{ marginTop: "16px" }}>
              <span className="data-label" style={{ display: "block", marginBottom: "8px" }}>Description Preview</span>
              <div className="result-text-block">
                {bug_description}
              </div>
            </div>
          </div>

        </div>

        {/* Right Column */}
        <div className="grid-column">
          
          {/* Retrieval Stats */}
          <div className="card">
            <h2 className="card-title">Retrieval Augmented Generation</h2>
            <p style={{ fontSize: "0.9rem", color: "#475569", lineHeight: 1.5, marginTop: 0 }}>
              Searched <strong>176,439 historical bug chunks</strong> in the Defect Knowledge Base using semantic embeddings.
            </p>
            <div className="data-row">
              <span className="data-label">Query Time</span>
              <span className="data-value">
                {formatTiming(retrieval_metadata.query_time_ms)}
              </span>
            </div>
            <div className="data-row">
              <span className="data-label">Embedding Model</span>
              <span className="data-value" style={{ fontFamily: "monospace", fontSize: "0.85rem" }}>
                {retrieval_metadata.embedding_model || "all-MiniLM-L6-v2"}
              </span>
            </div>
          </div>

          {/* Historical Bugs */}
          <div className="card">
            <h2 className="card-title">Top Historical Similar Bugs</h2>
            {historical_bugs.length > 0 ? (
              <div className="historical-bugs-list">
                {historical_bugs.map((bug, idx) => (
                  <div key={idx} className="bug-card">
                    <div className="bug-card-header">
                      <span className="bug-card-project-id">{bug.project} / {bug.bug_id}</span>
                      <span className={`severity-badge ${getSeverityClass(bug.severity)}`}>{bug.severity}</span>
                    </div>
                    <div className="bug-card-match-row">
                      <span className="similarity-pill">{bug.similarity}% Match</span>
                      <span className="bug-card-comp-tag">{bug.component || "General"}</span>
                    </div>
                    <p className="bug-card-summary" title={bug.summary}>
                      {bug.summary}
                    </p>
                    <button
                      type="button"
                      className="btn btn-secondary bug-details-btn"
                      onClick={() => setSelectedBug(bug)}
                    >
                      View Details & Matching Factors →
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: "#64748b", margin: 0 }}>No similar historical bugs found.</p>
            )}
          </div>

        </div>
      </div>

      {/* Multi-Agent Reasoning & Evidence (Agent Explainability Section) */}
      {agent_executions && agent_executions.length > 0 && (
        <div className="explainability-section">
          <div className="explainability-header">
            <div>
              <h2 className="explainability-title">Multi-Agent Reasoning & Evidence</h2>
              <p className="explainability-subtitle">
                Individual agent execution traces, decision mechanics, extracted evidence, and structured outputs.
              </p>
            </div>
          </div>

          {agent_executions.map((agent, idx) => {
            const finalOut = agent.final_output || {};
            const codePath = finalOut.code_path || [];

            return (
              <div key={idx} className="agent-explain-card">
                <div className="agent-header">
                  <div>
                    <h3 className="agent-name">{agent.name}</h3>
                    <span className="agent-role-desc">
                      {agent.name.toLowerCase().includes("triage")
                        ? "Heuristic Classification & Severity Assessment"
                        : "Log Stack Trace Extraction & Call Path Resolver"}
                    </span>
                  </div>
                  <div className="agent-meta">
                    <span className={`status-badge ${agent.status === "Completed" ? "status-badge-success" : "status-badge-error"}`}>
                      {agent.status}
                    </span>
                    <span className="agent-time-pill">
                      Execution Time: {formatTiming(agent.execution_time_ms, agent.execution_time_display)}
                    </span>
                  </div>
                </div>

                <div className="agent-body-grid">
                  {/* Left Column: Inputs & Decision Process */}
                  <div className="agent-col">
                    <div className="agent-section">
                      <h4 className="agent-section-title">Inputs Received</h4>
                      <div className="agent-inputs-pill-row">
                        {agent.inputs.split(",").map((inp, i) => (
                          <span key={i} className="input-tag">{inp.trim()}</span>
                        ))}
                      </div>
                    </div>

                    <div className="agent-section">
                      <h4 className="agent-section-title">Decision Process</h4>
                      <div className="agent-process-box">
                        <DecisionProcessViewer text={agent.decision_process} />
                      </div>
                    </div>
                  </div>

                  {/* Right Column: Evidence & Structured Outputs */}
                  <div className="agent-col">
                    <div className="agent-section">
                      <h4 className="agent-section-title">Evidence Used</h4>
                      <div className="agent-evidence-tags">
                        {agent.evidence_used && agent.evidence_used.length > 0 ? (
                          agent.evidence_used.map((ev, i) => {
                            const cleanedText = cleanEvidenceText(ev);
                            return (
                              <span key={i} className={`evidence-chip ${getEvidenceBadgeClass(cleanedText)}`}>
                                {cleanedText}
                              </span>
                            );
                          })
                        ) : (
                          <span style={{ fontSize: "0.85rem", color: "#94a3b8" }}>No evidence extracted.</span>
                        )}
                      </div>
                    </div>

                    <div className="agent-section">
                      <h4 className="agent-section-title">Key Structured Outputs</h4>
                      <div className="agent-output-grid">
                        {Object.entries(finalOut)
                          .filter(([k, v]) => !["decision_process", "evidence_used", "warnings", "status", "reasoning", "code_path"].includes(k) && v && v !== "Not Available")
                          .map(([k, v]) => {
                            let displayVal = typeof v === "object" ? JSON.stringify(v) : String(v);
                            if (k === "priority") {
                              displayVal = formatPriority(v);
                            } else if (k === "severity") {
                              displayVal = formatSeverity(v);
                            }
                            return (
                              <div key={k} className="agent-output-item">
                                <span className="output-key">{k.replace(/_/g, " ")}:</span>
                                <span className="output-val">{displayVal}</span>
                              </div>
                            );
                          })}
                      </div>
                    </div>

                    {/* Render Vertical Code Path for Log Analysis Agent */}
                    {codePath.length > 0 && (
                      <div className="agent-section">
                        <CodePathViewer codePath={codePath} />
                      </div>
                    )}

                    {/* Warnings (if any) */}
                    {agent.warnings && agent.warnings.length > 0 && (
                      <div className="agent-warnings">
                        <strong>Notice / Warnings:</strong>
                        <ul style={{ margin: "4px 0 0 0", paddingLeft: "20px" }}>
                          {agent.warnings.map((w, i) => (
                            <li key={i}>{w}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Modal for Historical Bug Details */}
      {selectedBug && (
        <div className="modal-overlay" onClick={() => setSelectedBug(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <h2 style={{ margin: 0, color: "#0f172a", fontSize: "1.25rem" }}>
                  Historical Defect: {selectedBug.project} / {selectedBug.bug_id}
                </h2>
                <span style={{ fontSize: "0.85rem", color: "#64748b" }}>
                  Defect Knowledge Base Record
                </span>
              </div>
              <button type="button" className="modal-close-btn" onClick={() => setSelectedBug(null)}>×</button>
            </div>
            
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "24px", marginBottom: "20px" }}>
              <div>
                <div className="data-row"><span className="data-label">Project</span><span className="data-value">{selectedBug.project}</span></div>
                <div className="data-row"><span className="data-label">Bug ID</span><span className="data-value">{selectedBug.bug_id}</span></div>
                <div className="data-row"><span className="data-label">Status</span><span className="data-value">{selectedBug.status || "Closed"}</span></div>
              </div>
              <div>
                <div className="data-row"><span className="data-label">Severity</span><span className={`severity-badge ${getSeverityClass(selectedBug.severity)}`}>{selectedBug.severity}</span></div>
                <div className="data-row"><span className="data-label">Component</span><span className="data-value">{selectedBug.component || "General"}</span></div>
                <div className="data-row"><span className="data-label">Vector Similarity</span><span className="data-value" style={{ color: "#2563eb", fontWeight: 700 }}>{selectedBug.similarity}%</span></div>
              </div>
            </div>

            <div style={{ marginBottom: "20px" }}>
              <h3 style={{ fontSize: "1rem", marginBottom: "8px", color: "#1e293b", fontWeight: 600 }}>Full Defect Summary</h3>
              <div className="modal-summary-box">
                {selectedBug.summary}
              </div>
            </div>

            {selectedBug.resolution && (
              <div className="modal-resolution-box">
                <h3 style={{ fontSize: "0.95rem", margin: "0 0 4px 0", color: "#166534", fontWeight: 600 }}>Resolution / Fix Notes</h3>
                <p style={{ margin: 0, color: "#15803d", lineHeight: 1.5 }}>{selectedBug.resolution}</p>
              </div>
            )}

            <div>
              <h3 style={{ fontSize: "1rem", marginBottom: "12px", color: "#1e293b", borderBottom: "1px solid #e2e8f0", paddingBottom: "8px", fontWeight: 600 }}>
                RAG Matching Factors
              </h3>
              <div className="factors-grid">
                <div className="factor-card">
                  <div className="factor-card-title">Exception Type</div>
                  <div className="factor-card-value">{selectedBug.matching_factors?.exception_type ? "Matched" : "No Direct Match"}</div>
                </div>
                <div className="factor-card">
                  <div className="factor-card-title">Stack Trace Overlap</div>
                  <div className="factor-card-value">{selectedBug.matching_factors?.stack_trace_similarity || 0}%</div>
                </div>
                <div className="factor-card">
                  <div className="factor-card-title">Keyword Density</div>
                  <div className="factor-card-value">{selectedBug.matching_factors?.keywords || 0}%</div>
                </div>
                <div className="factor-card">
                  <div className="factor-card-title">Component Alignment</div>
                  <div className="factor-card-value">{selectedBug.matching_factors?.component || "General"}</div>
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
