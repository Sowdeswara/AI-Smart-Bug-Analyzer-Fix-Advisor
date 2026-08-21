import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { submitBug } from "../api/bugApi";

/**
 * BugSubmission.js (Page 2)
 *
 * Bug submission form:
 *   - Bug Title (required)
 *   - Bug Description (required)
 *   - Stack Trace (optional)
 *   - Supporting Documents (optional, multiple, PDF/DOCX/TXT/LOG only)
 *
 * Performs client-side validation (required fields, allowed file types)
 * before calling the backend. On success, navigates to /result passing
 * the backend's structured JSON response via router state.
 */

const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt", ".log"];
const MAX_FILES = 5;

function getFileExtension(filename) {
  const dotIndex = filename.lastIndexOf(".");
  return dotIndex === -1 ? "" : filename.slice(dotIndex).toLowerCase();
}

function BugSubmission() {
  const navigate = useNavigate();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [stackTrace, setStackTrace] = useState("");
  const [files, setFiles] = useState([]);

  const [fieldErrors, setFieldErrors] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleFileChange = (event) => {
    const selectedFiles = Array.from(event.target.files);
    const validFiles = [];
    const invalidFileNames = [];

    selectedFiles.forEach((file) => {
      const extension = getFileExtension(file.name);
      if (ALLOWED_EXTENSIONS.includes(extension)) {
        validFiles.push(file);
      } else {
        invalidFileNames.push(file.name);
      }
    });

    if (invalidFileNames.length > 0) {
      setFieldErrors((prev) => ({
        ...prev,
        files: `Unsupported file type for: ${invalidFileNames.join(
          ", "
        )}. Allowed types: ${ALLOWED_EXTENSIONS.join(", ")}`,
      }));
    } else {
      setFieldErrors((prev) => ({ ...prev, files: undefined }));
    }

    setFiles((prevFiles) => {
      const combined = [...prevFiles, ...validFiles];
      if (combined.length > MAX_FILES) {
        setFieldErrors((prev) => ({
          ...prev,
          files: `You can upload a maximum of ${MAX_FILES} files.`,
        }));
        return combined.slice(0, MAX_FILES);
      }
      return combined;
    });

    // Reset the input value so selecting the same file again re-triggers onChange.
    event.target.value = "";
  };

  const handleRemoveFile = (indexToRemove) => {
    setFiles((prevFiles) => prevFiles.filter((_, index) => index !== indexToRemove));
  };

  const validateForm = () => {
    const errors = {};
    if (!title.trim()) {
      errors.title = "Bug title is required.";
    }
    if (!description.trim()) {
      errors.description = "Bug description is required.";
    }
    setFieldErrors((prev) => ({ ...prev, ...errors, title: errors.title, description: errors.description }));
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSubmitError("");

    if (!validateForm()) {
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await submitBug({ title, description, stackTrace, files });
      navigate("/result", {
        state: {
          submissionData: response,
          fileNames: files.map((file) => file.name),
        },
      });
    } catch (error) {
      setSubmitError(error.detail || "Something went wrong while submitting your bug report.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="page-container-wide" style={{ display: "grid", gridTemplateColumns: "1fr 340px", gap: "32px", alignItems: "start" }}>
      <div className="card" style={{ padding: "32px" }}>
        <h2 className="page-title" style={{ marginBottom: "8px", fontSize: "1.5rem" }}>New Bug Analysis</h2>
        <p className="page-description" style={{ marginBottom: "32px", fontSize: "0.95rem" }}>
          Provide details about the defect. Our multi-agent pipeline will analyze the stack trace, detect duplicates, and suggest remediations.
        </p>

        {submitError && <div className="alert alert-error">{submitError}</div>}

        <form onSubmit={handleSubmit} noValidate>
          {/* Bug Title */}
          <div className="form-group">
            <label className="form-label" htmlFor="title">
              Bug Title<span className="required-marker">*</span>
            </label>
            <input
              id="title"
              type="text"
              className="form-input"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Application crashes on user profile load"
              disabled={isSubmitting}
            />
            {fieldErrors.title && <div className="form-error-text">{fieldErrors.title}</div>}
          </div>

          {/* Bug Description */}
          <div className="form-group">
            <label className="form-label" htmlFor="description">
              Bug Description<span className="required-marker">*</span>
            </label>
            <textarea
              id="description"
              className="form-textarea"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe the steps to reproduce, expected behavior, and actual behavior."
              disabled={isSubmitting}
            />
            {fieldErrors.description && (
              <div className="form-error-text">{fieldErrors.description}</div>
            )}
          </div>

          {/* Stack Trace */}
          <div className="form-group">
            <label className="form-label" htmlFor="stackTrace">
              Stack Trace / Logs <span style={{ fontWeight: 400, color: "#64748b" }}>(optional)</span>
            </label>
            <textarea
              id="stackTrace"
              className="form-textarea"
              style={{ fontFamily: "monospace", fontSize: "0.85rem" }}
              value={stackTrace}
              onChange={(e) => setStackTrace(e.target.value)}
              placeholder="Paste raw stack trace or server logs here."
              disabled={isSubmitting}
            />
          </div>

          {/* Supporting Documents */}
          <div className="form-group">
            <label className="form-label" htmlFor="files">
              Supporting Documents <span style={{ fontWeight: 400, color: "#64748b" }}>(optional)</span>
            </label>
            <div className="file-input-wrapper">
              <input
                id="files"
                type="file"
                multiple
                accept=".pdf,.docx,.txt,.log"
                onChange={handleFileChange}
                disabled={isSubmitting || files.length >= MAX_FILES}
                style={{ fontSize: "0.9rem" }}
              />
              <div className="form-hint-text">
                Accepted: PDF, DOCX, TXT, LOG. Max {MAX_FILES} files.
              </div>

              {files.length > 0 && (
                <ul className="file-list">
                  {files.map((file, index) => (
                    <li className="file-list-item" key={`${file.name}-${index}`}>
                      <span style={{ fontFamily: "monospace", fontSize: "0.85rem" }}>{file.name}</span>
                      <button
                        type="button"
                        className="file-remove-btn"
                        onClick={() => handleRemoveFile(index)}
                        disabled={isSubmitting}
                        aria-label={`Remove ${file.name}`}
                      >
                        ✕
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {fieldErrors.files && <div className="form-error-text">{fieldErrors.files}</div>}
          </div>

          <div style={{ marginTop: "32px", borderTop: "1px solid #e2e8f0", paddingTop: "24px" }}>
            <button type="submit" className="btn btn-primary" disabled={isSubmitting} style={{ width: "100%", padding: "12px", fontSize: "1rem" }}>
              {isSubmitting ? (
                <span style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: "8px" }}>
                  <svg className="animate-spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ width: "18px", height: "18px", animation: "spin 1s linear infinite" }}>
                    <circle cx="12" cy="12" r="10" strokeOpacity="0.25"></circle>
                    <path d="M12 2a10 10 0 0 1 10 10" strokeOpacity="1"></path>
                  </svg>
                  Running Agents...
                </span>
              ) : "Analyze Bug"}
            </button>
            <p style={{ textAlign: "center", fontSize: "0.8rem", color: "#64748b", marginTop: "12px", marginBottom: 0 }}>
              Analysis typically completes in 5-15 seconds.
            </p>
          </div>
        </form>
      </div>

      <div className="card" style={{ padding: "24px", position: "sticky", top: "24px" }}>
        <h3 className="card-title" style={{ fontSize: "1rem", marginBottom: "20px" }}>Analysis Pipeline</h3>
        
        <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
          {[
            { id: 1, name: "Retrieval", desc: "Extract context from docs" },
            { id: 2, name: "Triage", desc: "Assess severity & category" },
            { id: 3, name: "Log Analysis", desc: "Parse exceptions & stack traces" },
            { id: 4, name: "Duplicate Detection", desc: "Vector search for similar bugs" },
            { id: 5, name: "Root Cause", desc: "Isolate failure origin" },
            { id: 6, name: "Remediation", desc: "Generate code fix" },
            { id: 7, name: "Storage", desc: "Persist telemetry to SQLite" }
          ].map((step, idx, arr) => (
            <div key={step.id} style={{ display: "flex", gap: "12px", position: "relative" }}>
              {idx !== arr.length - 1 && (
                <div style={{ position: "absolute", left: "11px", top: "24px", bottom: "-16px", width: "2px", backgroundColor: "#e2e8f0" }}></div>
              )}
              <div style={{ width: "24px", height: "24px", borderRadius: "50%", backgroundColor: "#f1f5f9", border: "2px solid #cbd5e1", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "0.7rem", fontWeight: 700, color: "#64748b", flexShrink: 0, zIndex: 1 }}>
                {step.id}
              </div>
              <div style={{ display: "flex", flexDirection: "column", marginTop: "2px" }}>
                <span style={{ fontSize: "0.85rem", fontWeight: 600, color: "#1e293b" }}>{step.name}</span>
                <span style={{ fontSize: "0.75rem", color: "#64748b" }}>{step.desc}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default BugSubmission;
