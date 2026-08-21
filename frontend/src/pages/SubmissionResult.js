import React, { useState, useEffect } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { confirmResolution } from "../api/bugApi";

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
  if (text.includes("language:") || text.includes("framework:") || text.includes("category:")) return "evidence-chip-lang";
  if (text.includes("exception:") || text.includes("detected exception") || text.includes("indicator:")) return "evidence-chip-exception";
  if (text.includes("stack frame") || text.includes("frames:") || text.includes("failure point:")) return "evidence-chip-trace";
  if (text.includes("crash") || text.includes("failure")) return "evidence-chip-failure";
  if (text.includes("historical") || text.includes("consensus") || text.includes("historical match:")) return "evidence-chip-historical";
  if (text.includes("duplicate") || text.includes("candidate") || text.includes("primary match")) return "evidence-chip-duplicate";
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
 * Numbered Decision Steps with Collapsible View
 */
function DecisionProcessViewer({ text, agentName }) {
  const [isOpen, setIsOpen] = useState(false);
  if (!text) return <p style={{ color: "#64748b", margin: 0 }}>No decision trace recorded.</p>;

  const lines = text.split(/\\n|\n/).filter((line) => line.trim().length > 0);

  return (
    <>
      <button 
        type="button" 
        className="btn btn-secondary bug-details-btn"
        onClick={() => setIsOpen(true)}
      >
        View Decision Process →
      </button>

      {isOpen && (
        <div className="modal-overlay" onClick={() => setIsOpen(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">{agentName ? `${agentName} Decision Process` : "Decision Process"}</h3>
              <button type="button" className="modal-close-btn" onClick={() => setIsOpen(false)}>
                &times;
              </button>
            </div>
            <div className="modal-body">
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
            </div>
          </div>
        </div>
      )}
    </>
  );
}

function formatInlineText(text) {
  if (!text) return null;
  const parts = text.split(/(\*\*.*?\*\*)/g);
  return parts.map((part, j) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={j}>{part.slice(2, -2)}</strong>;
    }
    return part;
  });
}

/**
 * Parses literal \n, markdown bold, and numbered lists into structured HTML blocks.
 */
function StructuredTextFormatter({ text }) {
  if (!text || typeof text !== "string") return <span>{String(text)}</span>;

  const normalized = text.replace(/\\n/g, '\n');
  const lines = normalized.split('\n').map(l => l.trim()).filter(Boolean);
  const blocks = [];

  for (const line of lines) {
    const temp = line.replace(/(^|[.:!?]\s+)(\d+\.\s)/g, "$1||||$2");
    const segments = temp.split('||||').map(s => s.trim()).filter(Boolean);
    
    for (const seg of segments) {
      const headingMatch = seg.match(/^(?:(\d+)\.\s*)?([\w\s]+):$/);
      if (headingMatch && headingMatch[2].length < 40) {
        blocks.push({ type: 'heading', number: headingMatch[1], text: headingMatch[2] });
      } else if (/^\d+\.\s/.test(seg)) {
        const match = seg.match(/^(\d+)\.\s*(.*)$/);
        const number = match[1];
        let content = match[2];
        let title = null;
        
        const boldMatch = content.match(/^\*\*(.*?)\*\*(?::?\s*(.*))?$/);
        if (boldMatch) {
            title = boldMatch[1];
            content = boldMatch[2] || "";
        }
        
        blocks.push({ type: 'step', number, title, content });
      } else {
        blocks.push({ type: 'paragraph', text: seg });
      }
    }
  }

  return (
    <div className="structured-text">
      {blocks.map((block, i) => {
        if (block.type === 'heading') {
          return (
            <div key={i} className="structured-section">
              <div className="structured-section-title">
                {block.number ? `${block.number}. ` : ''}{block.text}
              </div>
            </div>
          );
        } else if (block.type === 'step') {
          return (
            <div key={i} className="structured-step">
              <span className="structured-step-number">{block.number}.</span>
              <div className="structured-step-content">
                {block.title && <div className="structured-step-title">{block.title}</div>}
                {block.content && <div>{formatInlineText(block.content)}</div>}
              </div>
            </div>
          );
        } else {
          return (
            <p key={i} className="structured-paragraph">
              {formatInlineText(block.text)}
            </p>
          );
        }
      })}
    </div>
  );
}

/**
 * Structured Output Value Component with Collapsible Arrays & Objects
 */
function StructuredOutputValue({ outputKey, value }) {
  const [expanded, setExpanded] = useState(false);

  // Special rendering for duplicate candidates list
  if (outputKey === "duplicate_candidates" && Array.isArray(value)) {
    if (value.length === 0) return <span className="output-val">No candidates found</span>;
    const displayCandidates = expanded ? value : value.slice(0, 2);
    const hasMore = value.length > 2;

    return (
      <div className="duplicate-candidate-list">
        {displayCandidates.map((cand, i) => (
          <div key={i} className="candidate-mini-card">
            <div className="candidate-mini-header">
              <span className="candidate-id-badge">{cand.project} / {cand.bug_id}</span>
              <span className="candidate-sim-pill">{cand.similarity}% Match</span>
            </div>
            {cand.summary && <p className="candidate-mini-summary" title={cand.summary}>{cand.summary}</p>}
            {cand.matching_reasons && cand.matching_reasons.length > 0 && (
              <div className="candidate-reasons-wrap">
                {cand.matching_reasons.map((r, idx) => (
                  <span key={idx} className="candidate-reason-pill">{r}</span>
                ))}
              </div>
            )}
          </div>
        ))}
        {hasMore && (
          <button
            type="button"
            className="output-toggle-btn"
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? "Show Less" : `+${value.length - 2} More Candidates`}
          </button>
        )}
      </div>
    );
  }

  // Special rendering for matching factors object
  if (outputKey === "matching_factors" && typeof value === "object" && value !== null) {
    return (
      <div className="factors-pill-grid">
        <div className="factor-pill-item">
          <span style={{ color: "#64748b" }}>Vector Sim:</span>
          <strong>{value.vector_similarity ?? 0}%</strong>
        </div>
        <div className="factor-pill-item">
          <span style={{ color: "#64748b" }}>Composite:</span>
          <strong style={{ color: "#2563eb" }}>{value.composite_score ?? 0}%</strong>
        </div>
        <div className="factor-pill-item">
          <span style={{ color: "#64748b" }}>Exception Match:</span>
          <strong style={{ color: value.exception_match ? "#16a34a" : "#64748b" }}>
            {value.exception_match ? "Yes" : "No"}
          </strong>
        </div>
        <div className="factor-pill-item">
          <span style={{ color: "#64748b" }}>Component Match:</span>
          <strong style={{ color: value.component_match ? "#16a34a" : "#64748b" }}>
            {value.component_match ? "Yes" : "No"}
          </strong>
        </div>
        <div className="factor-pill-item">
          <span style={{ color: "#64748b" }}>Method Overlap:</span>
          <strong style={{ color: value.failure_point_match ? "#16a34a" : "#64748b" }}>
            {value.failure_point_match ? "Yes" : "No"}
          </strong>
        </div>
        <div className="factor-pill-item">
          <span style={{ color: "#64748b" }}>Keyword Overlap:</span>
          <strong>{value.keyword_overlap ?? 0}%</strong>
        </div>
      </div>
    );
  }

  if (Array.isArray(value)) {
    if (value.length === 0) return <span className="output-val">None</span>;
    const displayItems = expanded ? value : value.slice(0, 2);
    const hasMore = value.length > 2;

    return (
      <div className="output-list-wrapper">
        <ul className="output-val-list">
          {displayItems.map((item, i) => (
            <li key={i} className="output-val-list-item">{typeof item === "object" ? JSON.stringify(item) : String(item)}</li>
          ))}
        </ul>
        {hasMore && (
          <button
            type="button"
            className="output-toggle-btn"
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? "Show Less" : `+${value.length - 2} More`}
          </button>
        )}
      </div>
    );
  }

  if (
    outputKey === "proposed_fix" ||
    outputKey === "remediation_strategy" ||
    outputKey === "verification_plan" ||
    outputKey === "potential_risks" ||
    outputKey === "root_cause_hypothesis" ||
    outputKey === "contributing_factors" ||
    outputKey === "prerequisites" ||
    outputKey === "supporting_historical_evidence" ||
    outputKey === "reasoning"
  ) {
    return <StructuredTextFormatter text={value} />;
  }

  let displayVal;
  if (outputKey === "priority") {
    displayVal = formatPriority(value);
  } else if (outputKey === "severity") {
    displayVal = formatSeverity(value);
  } else if (outputKey === "is_duplicate") {
    return (
      <span className={`severity-badge ${value ? "severity-high" : "severity-low"}`}>
        {value ? "Confirmed Duplicate" : "Unique Defect"}
      </span>
    );
  } else if (outputKey === "classification_verdict") {
    const isDup = value === "Confirmed Duplicate";
    const isPot = value === "Potential Duplicate";
    const badgeClass = isDup ? "severity-critical" : isPot ? "severity-medium" : "severity-low";
    return (
      <span className={`severity-badge ${badgeClass}`}>
        {value}
      </span>
    );
  } else if ((outputKey === "confidence" || outputKey === "duplicate_confidence") && typeof value === "number") {
    displayVal = value <= 1.0 ? `${Math.round(value * 100)}%` : `${value}%`;
  } else if (outputKey === "similarity_score" && typeof value === "number") {
    displayVal = `${value}%`;
  } else if (outputKey === "primary_duplicate_id") {
    displayVal = value || "None Detected";
  } else {
    displayVal = typeof value === "object" ? JSON.stringify(value) : String(value);
  }

  return <span className="output-val">{displayVal}</span>;
}

function AgentExplainCard({ agent, idx }) {
  const [expanded, setExpanded] = useState(false);
  const finalOut = agent.final_output || {};
  const codePath = finalOut.code_path || [];

  return (
    <div className="agent-explain-card" style={{ padding: "16px", marginBottom: "16px", cursor: "pointer", transition: "all 0.2s" }} onClick={() => setExpanded(!expanded)}>
      <div className="agent-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: expanded ? '1px solid #f1f5f9' : 'none', paddingBottom: expanded ? '16px' : '0', marginBottom: expanded ? '16px' : '0' }}>
        <div className="agent-header-left" style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          <div style={{ width: "32px", height: "32px", borderRadius: "6px", backgroundColor: "#f8fafc", border: "1px solid #e2e8f0", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700, color: "#475569" }}>
            {idx + 1}
          </div>
          <div>
            <h3 className="agent-name" style={{ fontSize: "1rem", margin: 0 }}>{agent.name}</h3>
            <span className="agent-role-desc" style={{ fontSize: "0.8rem", color: "#64748b" }}>
              {agent.name.toLowerCase().includes("triage") ? "Heuristic Classification" : agent.name.toLowerCase().includes("root cause") ? "Causal Synthesis" : agent.name.toLowerCase().includes("duplicate") ? "Semantic Similarity" : "Log Extraction"}
            </span>
          </div>
        </div>
        <div className="agent-meta" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          {(() => {
            const isDeterministic = agent.warnings?.some(w => w.toLowerCase().includes("deterministic"));
            return <span className={`timeline-mode-badge ${isDeterministic ? "deterministic" : "llm"}`} style={{ fontSize: "0.75rem", padding: "2px 8px", borderRadius: "999px", fontWeight: 600, border: "1px solid", borderColor: isDeterministic ? "#cbd5e1" : "#c7d2fe", backgroundColor: isDeterministic ? "#f8fafc" : "#e0e7ff", color: isDeterministic ? "#475569" : "#3730a3" }}>{isDeterministic ? "Deterministic" : "LLM Execution"}</span>;
          })()}
          <span className={`status-badge ${agent.status === "Completed" ? "status-badge-success" : "status-badge-error"}`}>{agent.status}</span>
          <span style={{ fontSize: "0.85rem", color: "#64748b", fontFamily: "monospace" }}>{formatTiming(agent.execution_time_ms, agent.execution_time_display)}</span>
          <span className="agent-expand-icon">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ transform: expanded ? "rotate(180deg)" : "rotate(0deg)", transition: "transform 0.2s" }}>
              <polyline points="6 9 12 15 18 9"></polyline>
            </svg>
          </span>
        </div>
      </div>

      {expanded && (
        <div className="agent-body-grid" style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: "16px", cursor: "default" }} onClick={(e) => e.stopPropagation()}>
          <div style={{ display: "flex", gap: "12px", marginBottom: "16px" }}>
            <DecisionProcessViewer text={agent.decision_process} agentName={agent.name} />
          </div>

          <div className="agent-section">
            <h4 className="agent-section-title">Inputs Received</h4>
            <div className="agent-inputs-pill-row">
              {agent.inputs.split(",").map((inp, i) => <span key={i} className="input-tag">{inp.trim()}</span>)}
            </div>
          </div>

          <div className="agent-section">
            <h4 className="agent-section-title">Evidence Used</h4>
            <div className="agent-evidence-tags">
              {agent.evidence_used && agent.evidence_used.length > 0 ? (
                agent.evidence_used.map((ev, i) => {
                  const cleanedText = cleanEvidenceText(ev);
                  return <span key={i} className={`evidence-chip ${getEvidenceBadgeClass(cleanedText)}`}>{cleanedText}</span>;
                })
              ) : <span style={{ fontSize: "0.85rem", color: "#94a3b8" }}>No evidence extracted.</span>}
            </div>
          </div>

          <div className="agent-section">
            <h4 className="agent-section-title">Key Structured Outputs</h4>
            <div className="agent-output-grid">
              {Object.entries(finalOut)
                .filter(([k, v]) => !["decision_process", "evidence_used", "warnings", "status", "reasoning", "code_path"].includes(k) && v && v !== "Not Available" && (Array.isArray(v) ? v.length > 0 : true))
                .map(([k, v]) => (
                  <div key={k} className="agent-output-item">
                    <span className="output-key">{k.replace(/_/g, " ")}:</span>
                    <StructuredOutputValue outputKey={k} value={v} />
                  </div>
                ))}
            </div>
          </div>

          {codePath.length > 0 && (
            <div className="agent-section">
              <CodePathViewer codePath={codePath} />
            </div>
          )}

          {agent.warnings && agent.warnings.length > 0 && (
            <div className="agent-warnings">
              <strong>Notice / Warnings:</strong>
              <ul style={{ margin: "4px 0 0 0", paddingLeft: "20px" }}>
                {agent.warnings.map((w, i) => <li key={i}>{w}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SubmissionResult() {
  const location = useLocation();
  const navigate = useNavigate();
  const [selectedBug, setSelectedBug] = useState(null);

  const [resolutionText, setResolutionText] = useState("");
  const [resolveStatus, setResolveStatus] = useState("Not Confirmed");
  const [resolveMessage, setResolveMessage] = useState("");

  const [activeSection, setActiveSection] = useState("");

  useEffect(() => {
    const handleScroll = () => {
      const sections = ["section-pipeline", "section-overview", "section-similar-bugs", "section-agents", "section-resolution"];
      let currentSection = "";
      for (const section of sections) {
        const el = document.getElementById(section);
        if (el) {
          const rect = el.getBoundingClientRect();
          // Check if element is near the top of the viewport
          if (rect.top <= 150 && rect.bottom >= 150) {
            currentSection = section;
            break;
          }
        }
      }
      if (currentSection !== activeSection) {
        setActiveSection(currentSection);
      }
    };
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, [activeSection]);

  const handleConfirmResolution = async () => {
    if (!resolutionText.trim()) {
      setResolveStatus("Rejected");
      setResolveMessage("Resolution text cannot be empty.");
      return;
    }
    
    setResolveStatus("Queuing");
    setResolveMessage("");
    
    try {
      const response = await confirmResolution(submissionData.submission_id, resolutionText);
      if (response.knowledge_base_status === "queued" || response.status === "accepted") {
        setResolveStatus("Queued");
        setResolveMessage(response.message || "Resolution queued for Knowledge Base ingestion.");
      } else {
        setResolveStatus("Rejected");
        setResolveMessage(response.message || "Resolution rejected.");
      }
    } catch (error) {
      setResolveStatus("Rejected");
      setResolveMessage(error.detail || error.message || "Failed to confirm resolution.");
    }
  };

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
      {/* Action Row */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "16px", marginBottom: "24px", paddingTop: "8px" }}>
        {submissionData.submission_id ? (
          <div className="bug-id-badge" title={submissionData.submission_id}>
            <span className="bug-id-badge-label">Bug ID</span>
            <span className="bug-id-text">{submissionData.submission_id}</span>
          </div>
        ) : <div />}
        <button type="button" className="btn btn-primary" onClick={() => navigate("/submit")}>
          Analyze Another Bug
        </button>
      </div>

      {/* Title */}
      <div style={{ marginBottom: "32px" }}>
        <h1 className="page-title" style={{ margin: 0 }}>Bug Analysis Dashboard</h1>
        <p className="pipeline-notice-sub">
          Multi-Agent Execution Pipeline: Retrieval → Triage Agent → Log Analysis Agent → Duplicate Detection Agent → Root Cause Agent → Storage
        </p>
      </div>

      <div className="contextual-nav">
        {[
          { id: "section-pipeline", label: "Pipeline" },
          { id: "section-overview", label: "Overview & Triage" },
          { id: "section-similar-bugs", label: "Similar Bugs & RAG" },
          { id: "section-agents", label: "Agent Evidence" },
          { id: "section-resolution", label: "Resolution" }
        ].map(item => (
          <div 
            key={item.id}
            className={`contextual-nav-item ${activeSection === item.id ? "active" : ""}`}
            onClick={() => {
              document.getElementById(item.id)?.scrollIntoView({ behavior: 'smooth' });
            }}
          >
            {item.label}
          </div>
        ))}
      </div>

      {/* Duplicate Alert Banner (if confirmed duplicate detected) */}
      {(() => {
        const dupAgent = agent_executions.find(a => a.name.toLowerCase().includes("duplicate"));
        const dupOut = dupAgent?.final_output;
        if (dupOut && dupOut.is_duplicate) {
          return (
            <div className="duplicate-alert-banner">
              <div className="duplicate-alert-content">
                <h3 className="duplicate-alert-title">
                  <span>⚠️</span> Confirmed Duplicate Defect Detected
                </h3>
                <p className="duplicate-alert-desc">
                  Matches historical defect <strong>{dupOut.primary_duplicate_id}</strong> with <strong>{dupOut.similarity_score}% similarity</strong>. {dupOut.verdict}
                </p>
              </div>
            </div>
          );
        }
        return null;
      })()}

      {/* Execution Timeline */}
      {execution_timeline && (
        <div id="section-pipeline" className="execution-timeline-card scroll-section">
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
              <span className="timeline-mode-badge deterministic">Deterministic</span>
            </div>
            <span className="timeline-arrow">→</span>

            <div className="timeline-step">
              <div className="timeline-icon-node">4</div>
              <span className="timeline-step-name">Log Analysis Agent</span>
              <span className="timeline-step-time">
                {formatTiming(execution_timeline.log_analysis_ms, execution_timeline.log_analysis_display)}
              </span>
              <span className="timeline-mode-badge deterministic">Deterministic</span>
            </div>
            <span className="timeline-arrow">→</span>

            {agent_executions.some(a => a.name.toLowerCase().includes("duplicate")) && (
              <>
                <div className="timeline-step">
                  <div className="timeline-icon-node">5</div>
                  <span className="timeline-step-name">Duplicate Detection</span>
                  <span className="timeline-step-time">
                    {(() => {
                      const dupAgent = agent_executions.find(a => a.name.toLowerCase().includes("duplicate"));
                      return formatTiming(dupAgent?.execution_time_ms, dupAgent?.execution_time_display);
                    })()}
                  </span>
                  <span className="timeline-mode-badge deterministic">Deterministic</span>
                </div>
                <span className="timeline-arrow">→</span>
              </>
            )}

            {agent_executions.some(a => a.name.toLowerCase().includes("root cause")) && (
              <>
                <div className="timeline-step">
                  <div className="timeline-icon-node">
                    {agent_executions.some(a => a.name.toLowerCase().includes("duplicate")) ? "6" : "5"}
                  </div>
                  <span className="timeline-step-name">Root Cause Agent</span>
                  <span className="timeline-step-time">
                    {(() => {
                      const rcAgent = agent_executions.find(a => a.name.toLowerCase().includes("root cause"));
                      return formatTiming(rcAgent?.execution_time_ms, rcAgent?.execution_time_display);
                    })()}
                  </span>
                  {(() => {
                    const rcAgent = agent_executions.find(a => a.name.toLowerCase().includes("root cause"));
                    const isDeterministic = rcAgent?.warnings?.some(w => w.toLowerCase().includes("deterministic"));
                    return <span className={`timeline-mode-badge ${isDeterministic ? "deterministic" : "llm"}`}>{isDeterministic ? "Deterministic" : "LLM"}</span>;
                  })()}
                </div>
                <span className="timeline-arrow">→</span>
              </>
            )}

            {agent_executions.some(a => a.name.toLowerCase().includes("remediation")) && (
              <>
                <div className="timeline-step">
                  <div className="timeline-icon-node">
                    {(() => {
                      let stepNum = 5;
                      if (agent_executions.some(a => a.name.toLowerCase().includes("duplicate"))) stepNum++;
                      if (agent_executions.some(a => a.name.toLowerCase().includes("root cause"))) stepNum++;
                      return String(stepNum);
                    })()}
                  </div>
                  <span className="timeline-step-name">Remediation Agent</span>
                  <span className="timeline-step-time">
                    {(() => {
                      const remAgent = agent_executions.find(a => a.name.toLowerCase().includes("remediation"));
                      return formatTiming(remAgent?.execution_time_ms, remAgent?.execution_time_display);
                    })()}
                  </span>
                  {(() => {
                    const remAgent = agent_executions.find(a => a.name.toLowerCase().includes("remediation"));
                    const isDeterministic = remAgent?.warnings?.some(w => w.toLowerCase().includes("deterministic"));
                    return <span className={`timeline-mode-badge ${isDeterministic ? "deterministic" : "llm"}`}>{isDeterministic ? "Deterministic" : "LLM"}</span>;
                  })()}
                </div>
                <span className="timeline-arrow">→</span>
              </>
            )}

            <div className="timeline-step">
              <div className="timeline-icon-node">
                {(() => {
                  let stepNum = 5;
                  if (agent_executions.some(a => a.name.toLowerCase().includes("duplicate"))) stepNum++;
                  if (agent_executions.some(a => a.name.toLowerCase().includes("root cause"))) stepNum++;
                  if (agent_executions.some(a => a.name.toLowerCase().includes("remediation"))) stepNum++;
                  return String(stepNum);
                })()}
              </div>
              <span className="timeline-step-name">Storage</span>
              <span className="timeline-step-time">
                {formatTiming(execution_timeline.storage_ms, execution_timeline.storage_display)}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Main Grid */}
      <div id="section-overview" className="dashboard-grid scroll-section">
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
            <div className="data-row" style={{ borderBottom: "none", paddingBottom: "4px" }}>
              <span className="data-label">Confidence Score</span>
              <span className="data-value" style={{ fontFamily: "monospace" }}>{confidence}%</span>
            </div>
            <div style={{ width: "100%", backgroundColor: "#e2e8f0", borderRadius: "4px", height: "8px", overflow: "hidden", marginBottom: "12px" }}>
              <div style={{ width: `${confidence}%`, backgroundColor: confidence > 80 ? "#10b981" : confidence > 50 ? "#3b82f6" : "#f59e0b", height: "100%", borderRadius: "4px" }}></div>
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
              <div className="fixes-container">
                <StructuredTextFormatter text={recommended_fix.join('\n\n')} />
              </div>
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
          <div id="section-similar-bugs" className="card scroll-section">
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
                      <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                        <span className="similarity-pill">{bug.similarity}% Match</span>
                        <div className="similarity-meter-container">
                          <div className="similarity-meter-fill" style={{ width: `${bug.similarity}%` }}></div>
                        </div>
                      </div>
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
        <div id="section-agents" className="explainability-section scroll-section">
          <div className="explainability-header">
            <div>
              <h2 className="explainability-title">Multi-Agent Reasoning & Evidence</h2>
              <p className="explainability-subtitle">
                Individual agent execution traces, decision mechanics, extracted evidence, and structured outputs.
              </p>
            </div>
          </div>

          {agent_executions.map((agent, idx) => (
            <AgentExplainCard key={idx} agent={agent} idx={idx} />
          ))}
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

      {/* Developer Resolution Confirmation Section */}
      <div id="section-resolution" className="explainability-section scroll-section" style={{ marginTop: "32px", borderTop: "2px solid #e2e8f0", paddingTop: "32px" }}>
        <div className="explainability-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: "16px" }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "8px" }}>
              <h2 className="explainability-title" style={{ margin: 0 }}>Developer Resolution Confirmation</h2>
              <span style={{ backgroundColor: "#10b981", color: "white", padding: "4px 8px", borderRadius: "4px", fontSize: "0.75rem", fontWeight: 700, letterSpacing: "0.5px" }}>HUMAN VERIFIED</span>
            </div>
            <p className="explainability-subtitle">
              The AI does <strong>NOT</strong> automatically mark bugs as resolved or ingest remediation guesses into the ChromaDB Knowledge Base.
              You must explicitly enter the actual confirmed resolution below to grow the Knowledge Base.
            </p>
          </div>
        </div>

        <div className="card" style={{ maxWidth: "800px", margin: "0 auto", padding: "24px" }}>
          <div style={{ marginBottom: "16px" }}>
            <label className="data-label" style={{ display: "block", marginBottom: "8px" }}>
              Actual Confirmed Resolution / Fix
            </label>
            <textarea
              className="resolution-textarea"
              style={{ width: "100%", minHeight: "120px", padding: "12px", borderRadius: "6px", border: "1px solid #cbd5e1", fontSize: "0.95rem" }}
              placeholder="E.g., Added null check to CartService initialization..."
              value={resolutionText}
              onChange={(e) => setResolutionText(e.target.value)}
              disabled={resolveStatus === "Queued" || resolveStatus === "Queuing"}
            />
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <button
              type="button"
              className="btn btn-primary"
              style={{ background: "#10b981", borderColor: "#10b981" }}
              onClick={handleConfirmResolution}
              disabled={resolveStatus === "Queued" || resolveStatus === "Queuing" || !resolutionText.trim()}
            >
              {resolveStatus === "Queuing" ? "Submitting..." : "Confirm Resolution & Add to Knowledge Base"}
            </button>
            
            <div style={{ textAlign: "right" }}>
              <span style={{ fontSize: "0.85rem", color: "#64748b", display: "block" }}>Status</span>
              <span className={`status-badge ${resolveStatus === "Queued" ? "status-badge-success" : resolveStatus === "Rejected" ? "status-badge-error" : "status-badge-neutral"}`} style={{ display: "inline-block", marginTop: "4px" }}>
                {resolveStatus}
              </span>
            </div>
          </div>
          
          {resolveMessage && (
            <div style={{ marginTop: "16px", padding: "12px", borderRadius: "6px", backgroundColor: resolveStatus === "Rejected" ? "#fef2f2" : "#f0fdf4", color: resolveStatus === "Rejected" ? "#991b1b" : "#166534", fontSize: "0.9rem", border: `1px solid ${resolveStatus === "Rejected" ? "#fecaca" : "#bbf7d0"}` }}>
              {resolveMessage}
            </div>
          )}
        </div>
      </div>

    </div>
  );
}

export default SubmissionResult;
