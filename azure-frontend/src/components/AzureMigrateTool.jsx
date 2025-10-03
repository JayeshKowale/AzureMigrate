import React, { useState } from "react";
import "./AzureMigrateTool.css";

const AzureMigrateTool = () => {
  const [formData, setFormData] = useState({
    tenantId: "",
    clientId: "",
    clientSecret: "",
    subscriptionId: "",
    resourceGroup: "",
    projectName: "",
  });

  const [loading, setLoading] = useState(false);
  const [reportUrl, setReportUrl] = useState(null);
  const [error, setError] = useState("");

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const startDiscovery = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch("http://localhost:8000/azure/discovery", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData),
      });

      if (!res.ok) throw new Error("Failed to start discovery");
      const data = await res.json();
      setReportUrl(data.report_url); // backend should return report path
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  };

  const startAssessment = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch("http://localhost:8000/azure/assessment", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData),
      });

      if (!res.ok) throw new Error("Failed to start assessment");
      const data = await res.json();
      setReportUrl(data.report_url);
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  };

  return (
    <div className="tool-container">
      <h2>Azure Migrate Tool</h2>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          startDiscovery();
        }}
        className="tool-form"
      >
        {Object.keys(formData).map((key) => (
          <input
            key={key}
            type="text"
            name={key}
            placeholder={key}
            value={formData[key]}
            onChange={handleChange}
            required
          />
        ))}

        <div className="button-group">
          <button type="button" onClick={startDiscovery} disabled={loading}>
            {loading ? "Running Discovery..." : "Run Discovery"}
          </button>
          <button type="button" onClick={startAssessment} disabled={loading}>
            {loading ? "Running Assessment..." : "Run Assessment"}
          </button>
        </div>
      </form>

      {error && <p className="error">{error}</p>}
      {reportUrl && (
        <div className="report-section">
          <p>✅ Report is ready</p>
          <a href={reportUrl} download>
            <button>Download Report</button>
          </a>
        </div>
      )}
    </div>
  );
};

export default AzureMigrateTool;
