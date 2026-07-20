import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import Home from "./pages/Home";
import BugSubmission from "./pages/BugSubmission";
import SubmissionResult from "./pages/SubmissionResult";
import "./App.css";

/**
 * App.js
 *
 * Root component defining the application's routes:
 *   "/"           -> Home
 *   "/submit"     -> BugSubmission (the form)
 *   "/result"     -> SubmissionResult (shows backend JSON response)
 *
 * Submission result data is passed from BugSubmission to SubmissionResult
 * via React Router's navigation state (no global state library needed
 * for a 3-page app of this size).
 */
function App() {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <header className="app-header">
          <h1 className="app-header-title">AI Smart Bug Analyzer & Fix Advisor</h1>
        </header>

        <main className="app-content">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/submit" element={<BugSubmission />} />
            <Route path="/result" element={<SubmissionResult />} />
          </Routes>
        </main>

        <footer className="app-footer">
          <p>Infosys Springboard Virtual Internship 7.0 — Artificial Intelligence Domain</p>
        </footer>
      </div>
    </BrowserRouter>
  );
}

export default App;
