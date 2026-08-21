import React from "react";
import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom";
import Home from "./pages/Home";
import BugSubmission from "./pages/BugSubmission";
import SubmissionResult from "./pages/SubmissionResult";
import Analytics from "./pages/Analytics";
import "./App.css";

function TopNav() {
  const location = useLocation();
  let title = "Dashboard";
  if (location.pathname === "/submit") title = "New Bug Analysis";
  else if (location.pathname === "/result") title = "Investigation Console";
  else if (location.pathname === "/analytics") title = "Defect Analytics";

  return (
    <header className="app-top-nav">
      <div className="breadcrumb">
        <Link to="/" className="breadcrumb-link" style={{ color: "#475569", transition: "color 0.15s ease" }}>AI Bug Analyzer</Link>
        <span className="breadcrumb-separator">/</span>
        <span className="breadcrumb-current">{title}</span>
      </div>
      <div className="system-status">
        <span className="status-dot green"></span>
        <span className="status-text">Agents Operational</span>
      </div>
    </header>
  );
}

function Sidebar() {
  const location = useLocation();
  return (
    <aside className="app-sidebar">
      <div className="sidebar-logo">
        <div className="logo-icon">AI</div>
        <span className="logo-text">Defect Intelligence</span>
      </div>
      <nav className="sidebar-nav">
        <Link to="/" className={`sidebar-link ${location.pathname === "/" ? "active" : ""}`}>
          <svg className="sidebar-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>
          Dashboard
        </Link>
        <Link to="/submit" className={`sidebar-link ${location.pathname === "/submit" ? "active" : ""}`}>
          <svg className="sidebar-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 20h9"></path><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path></svg>
          New Bug
        </Link>
        <Link to="/analytics" className={`sidebar-link ${location.pathname === "/analytics" ? "active" : ""}`}>
          <svg className="sidebar-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>
          Analytics
        </Link>
      </nav>
      <div className="sidebar-footer">
        <span className="version-tag">v0.2.0-beta</span>
      </div>
    </aside>
  );
}

function App() {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <Sidebar />
        <div className="app-main">
          <TopNav />
          <main className="app-content">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/submit" element={<BugSubmission />} />
              <Route path="/result" element={<SubmissionResult />} />
              <Route path="/analytics" element={<Analytics />} />
            </Routes>
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
}

export default App;
