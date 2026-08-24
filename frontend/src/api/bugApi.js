import axios from "axios";

/**
 * bugApi.js
 *
 * Centralized API client for the AI Smart Bug Analyzer backend.
 * All HTTP calls to the FastAPI backend go through this module so that
 * base URL configuration, headers, and error handling are defined once
 * and reused by every page component.
 */

// Base URL of the FastAPI backend. Override via REACT_APP_API_BASE_URL
// in a .env file at the frontend root if the backend runs elsewhere.
const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

/**
 * Check backend health status.
 * @returns {Promise<Object>} health response { status, app_name, version, environment }
 */
export async function checkHealth() {
  const response = await apiClient.get("/health");
  return response.data;
}

/**
 * Submit a bug report along with optional supporting documents.
 *
 * @param {Object} params
 * @param {string} params.title - Bug title (required)
 * @param {string} params.description - Bug description (required)
 * @param {string} [params.stackTrace] - Optional stack trace text
 * @param {File[]} [params.files] - Optional array of File objects to upload
 * @returns {Promise<Object>} Structured bug submission response from the backend
 * @throws {Object} Structured error data ({ status, detail }) on failure
 */
export async function submitBug({ title, description, stackTrace, files }) {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("description", description);
  formData.append("stack_trace", stackTrace || "");

  if (files && files.length > 0) {
    files.forEach((file) => {
      formData.append("files", file);
    });
  }

  try {
    const response = await apiClient.post("/submit-bug", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

/**
 * Extract plain text from one or more documents without submitting a full
 * bug report. Useful for standalone document preview/testing.
 *
 * @param {File[]} files - Array of File objects to extract text from
 * @returns {Promise<Object>} { status, results: [{ filename, file_type, status, extracted_text, error }] }
 */
export async function extractDocument(files) {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append("files", file);
  });

  try {
    const response = await apiClient.post("/extract-document", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

/**
 * Normalize Axios errors into a consistent shape so components can rely
 * on `error.detail` always being a human-readable string, regardless of
 * whether the failure came from the network, a validation error, or an
 * unexpected server error.
 */
function normalizeApiError(error) {
  if (error.response && error.response.data) {
    const data = error.response.data;
    // FastAPI validation errors return detail as an array of objects.
    if (Array.isArray(data.detail)) {
      const message = data.detail
        .map((item) => item.msg || JSON.stringify(item))
        .join("; ");
      return { status: "error", detail: message };
    }
    return { status: "error", detail: data.detail || "Request failed." };
  }

  if (error.request) {
    return {
      status: "error",
      detail: "Could not reach the server. Please check your connection and try again.",
    };
  }

  return { status: "error", detail: error.message || "An unexpected error occurred." };
}

/**
 * Confirm the resolution of a bug to append it to the ChromaDB Knowledge Base.
 *
 * @param {string} submissionId - The ID of the bug submission.
 * @param {string} resolutionText - The explicit developer-provided resolution.
 * @returns {Promise<Object>} API response
 */
export async function confirmResolution(submissionId, resolutionText) {
  try {
    const payload = {
      submission_id: submissionId,
      resolved: true,
      resolution_text: resolutionText
    };
    const response = await apiClient.post("/knowledge-base/resolve", payload, {
      headers: { "Content-Type": "application/json" },
    });
    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

/**
 * Fetch analytics data.
 * @returns {Promise<Object>} API response
 */
export async function getAnalytics() {
  try {
    const response = await apiClient.get("/analytics");
    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

