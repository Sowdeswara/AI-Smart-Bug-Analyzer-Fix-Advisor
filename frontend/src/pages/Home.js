import React from "react";
import { useNavigate } from "react-router-dom";

/**
 * Home.js (Page 1)
 *
 * Landing page displaying the project title, a short description of what
 * the platform does, and a button that navigates the user to the bug
 * submission form.
 */
function Home() {
  const navigate = useNavigate();

  const handleStartClick = () => {
    navigate("/submit");
  };

  return (
    <div className="page-container">
      <h2 className="page-title">AI Smart Bug Analyzer & Fix Advisor</h2>

      <p className="page-description">
        Welcome to the AI Smart Bug Analyzer & Fix Advisor. This platform allows
        you to submit software bug reports along with supporting documents
        such as log files, stack traces, or written reports. Your submission
        is automatically extracted, cleaned, and structured — laying the
        groundwork for the intelligent defect analysis features (bug triage,
        duplicate detection, and root cause analysis) that will be added in
        upcoming milestones of this project.
      </p>

      <p className="page-description">
        To get started, click the button below to submit a new bug report.
      </p>

      <button type="button" className="btn btn-primary" onClick={handleStartClick}>
        Start Bug Submission
      </button>
    </div>
  );
}

export default Home;
