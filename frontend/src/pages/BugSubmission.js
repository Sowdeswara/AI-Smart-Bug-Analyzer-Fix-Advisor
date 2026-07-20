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
    <div className="page-container">
      <h2 className="page-title">Submit a Bug Report</h2>
      <p className="page-description">
        Fill in the details below. Fields marked with <span style={{ color: "#dc2626" }}>*</span> are required.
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
            placeholder="e.g. Application crashes when clicking Save"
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
            placeholder="Describe what happened, what you expected, and steps to reproduce."
            disabled={isSubmitting}
          />
          {fieldErrors.description && (
            <div className="form-error-text">{fieldErrors.description}</div>
          )}
        </div>

        {/* Stack Trace */}
        <div className="form-group">
          <label className="form-label" htmlFor="stackTrace">
            Stack Trace <span style={{ fontWeight: 400, color: "#6b7280" }}>(optional)</span>
          </label>
          <textarea
            id="stackTrace"
            className="form-textarea"
            value={stackTrace}
            onChange={(e) => setStackTrace(e.target.value)}
            placeholder="Paste the stack trace here, if available."
            disabled={isSubmitting}
          />
        </div>

        {/* Supporting Documents */}
        <div className="form-group">
          <label className="form-label" htmlFor="files">
            Supporting Documents <span style={{ fontWeight: 400, color: "#6b7280" }}>(optional)</span>
          </label>
          <div className="file-input-wrapper">
            <input
              id="files"
              type="file"
              multiple
              accept=".pdf,.docx,.txt,.log"
              onChange={handleFileChange}
              disabled={isSubmitting || files.length >= MAX_FILES}
            />
            <div className="form-hint-text">
              Supported types: PDF, DOCX, TXT, LOG. Maximum {MAX_FILES} files.
            </div>

            {files.length > 0 && (
              <ul className="file-list">
                {files.map((file, index) => (
                  <li className="file-list-item" key={`${file.name}-${index}`}>
                    <span>{file.name}</span>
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

        <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
          {isSubmitting ? "Processing..." : "Submit Bug Report"}
        </button>
      </form>
    </div>
  );
}

export default BugSubmission;
