import React from "react";
import { useLocation, useNavigate } from "react-router-dom";

/**
 * SubmissionResult.js (Page 3)
 *
 * Displays the result of a bug submission:
 *   - Submission status
 *   - Bug title
 *   - Uploaded file names
 *   - Extracted text preview (per uploaded file)
 *   - Processed text preview (combined_text / processed_text)
 *   - Full raw JSON response from the backend
 *
 * Data arrives via React Router navigation state from BugSubmission.js.
 * If a user lands here directly (e.g. page refresh, no state present),
 * a friendly message guides them back to the submission form instead of
 * showing a broken page.
 */

const TEXT_PREVIEW_LENGTH = 500;

function truncate(text, length) {
  if (!text) return "";
  return text.length > length ? `${text.slice(0, length)}...` : text;
}

function SubmissionResult() {
  const location = useLocation();
  const navigate = useNavigate();

  const submissionData = location.state?.submissionData;
  const fileNames = location.state?.fileNames || [];

  if (!submissionData) {
    return (
      <div className="page-container">
        <h2 className="page-title">No Submission Data Found</h2>
        <p className="page-description">
          It looks like you navigated here directly, or your submission data was
          lost (for example, after a page refresh). Please submit a bug report
          to see results here.
        </p>
        <button type="button" className="btn btn-primary" onClick={() => navigate("/submit")}>
          Go to Bug Submission
        </button>
      </div>
    );
  }

  const {
    status,
    bug_title: bugTitle,
    uploaded_files: uploadedFiles = [],
    combined_text: combinedText,
    processed_text: processedText,
    message,
  } = submissionData;

  const isSuccess = status === "success";

  return (
    <div className="page-container">
      <h2 className="page-title">Submission Result</h2>

      {/* Status */}
      <div className="result-section">
        <span className={`status-badge ${isSuccess ? "status-badge-success" : "status-badge-error"}`}>
          {status}
        </span>
        {message && <p className="page-description" style={{ marginTop: "10px" }}>{message}</p>}
      </div>

      {/* Bug Title */}
      <div className="result-section">
        <div className="result-section-title">Bug Title</div>
        <p>{bugTitle}</p>
      </div>

      {/* Uploaded File Names */}
      <div className="result-section">
        <div className="result-section-title">
          Uploaded Files {fileNames.length > 0 ? `(${fileNames.length})` : "(none)"}
        </div>
        {fileNames.length > 0 ? (
          <ul className="file-list">
            {fileNames.map((name, index) => (
              <li className="file-list-item" key={`${name}-${index}`}>
                <span>{name}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="form-hint-text">No supporting documents were uploaded.</p>
        )}
      </div>

      {/* Extracted Text Preview (per file) */}
      {uploadedFiles.length > 0 && (
        <div className="result-section">
          <div className="result-section-title">Extracted Text Preview</div>
          {uploadedFiles.map((file, index) => (
            <div key={`${file.saved_filename}-${index}`} style={{ marginBottom: "14px" }}>
              <p style={{ marginBottom: "6px", fontWeight: 600, fontSize: "0.9rem" }}>
                {file.original_filename} <span style={{ fontWeight: 400, color: "#6b7280" }}>({file.file_type}, {file.size_bytes} bytes)</span>
              </p>
              <pre className="result-text-block">
                {file.extracted_text_preview || "(No text extracted)"}
              </pre>
            </div>
          ))}
        </div>
      )}

      {/* Processed Text Preview */}
      <div className="result-section">
        <div className="result-section-title">Processed Text Preview</div>
        <pre className="result-text-block">{truncate(processedText, TEXT_PREVIEW_LENGTH)}</pre>
      </div>

      {/* Combined Text Preview */}
      <div className="result-section">
        <div className="result-section-title">Combined Text Preview</div>
        <pre className="result-text-block">{truncate(combinedText, TEXT_PREVIEW_LENGTH)}</pre>
      </div>

      {/* Full Raw JSON Response */}
      <div className="result-section">
        <div className="result-section-title">Full JSON Response</div>
        <pre className="result-text-block">{JSON.stringify(submissionData, null, 2)}</pre>
      </div>

      <div className="button-row">
        <button type="button" className="btn btn-primary" onClick={() => navigate("/submit")}>
          Submit Another Bug
        </button>
        <button type="button" className="btn btn-secondary" onClick={() => navigate("/")}>
          Back to Home
        </button>
      </div>
    </div>
  );
}

export default SubmissionResult;
