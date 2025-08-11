import React, { useState, useEffect } from "react";
import axios from "axios";
import "./App.css";

const API_BASE_URL = "http://localhost:8000";

function App() {
  const [prompt, setPrompt] = useState("");
  const [selectedPlatforms, setSelectedPlatforms] = useState([
    "upwork",
    "freelancer",
  ]);
  const [selectedLocation, setSelectedLocation] = useState("all");
  const [leads, setLeads] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Available options
  const [countries, setCountries] = useState([]);
  const [platforms, setPlatforms] = useState([]);
  const [apiStatus, setApiStatus] = useState("");

  useEffect(() => {
    fetchCountries();
    fetchPlatforms();
    checkApiStatus();
  }, []);

  const fetchCountries = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/countries`);
      setCountries(response.data.countries);
    } catch (err) {
      console.error("Error fetching countries:", err);
    }
  };

  const fetchPlatforms = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/platforms`);
      setPlatforms(response.data.platforms);
    } catch (err) {
      console.error("Error fetching platforms:", err);
    }
  };

  const checkApiStatus = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/health`);
      setApiStatus(response.data.credentials_status);
    } catch (err) {
      console.error("Error checking API status:", err);
      setApiStatus("❌ API connection failed");
    }
  };

  const handlePlatformChange = (platformValue) => {
    setSelectedPlatforms((prev) =>
      prev.includes(platformValue)
        ? prev.filter((p) => p !== platformValue)
        : [...prev, platformValue]
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!prompt.trim()) {
      alert("Please enter a search prompt");
      return;
    }

    if (selectedPlatforms.length === 0) {
      alert("Please select at least one platform");
      return;
    }

    setLoading(true);
    setError("");
    setLeads([]);

    try {
      const response = await axios.post(
        `${API_BASE_URL}/generate-leads`,
        {
          prompt: prompt.trim(),
          platforms: selectedPlatforms,
          location: selectedLocation,
        },
        {
          timeout: 300000, // 5 minute timeout
        }
      );

      setLeads(response.data.leads);
    } catch (err) {
      setError(
        err.response?.data?.detail || err.message || "Error generating leads"
      );
    } finally {
      setLoading(false);
    }
  };

  const getContactDisplay = (emails, phones, linkedinUrl) => {
    const contacts = [];

    if (emails && emails.length > 0) {
      contacts.push(`📧 ${emails.join(", ")}`);
    }

    if (phones && phones.length > 0) {
      contacts.push(`📱 ${phones.join(", ")}`);
    }

    if (
      linkedinUrl &&
      (!emails || emails.length === 0) &&
      (!phones || phones.length === 0)
    ) {
      contacts.push(`👔 LinkedIn: ${linkedinUrl}`);
    }

    return contacts.length > 0
      ? contacts.join(" • ")
      : "No direct contact found";
  };

  const getScoreColor = (score) => {
    if (score >= 7) return "#27ae60";
    if (score >= 4) return "#f39c12";
    return "#e74c3c";
  };

  const exportToCSV = () => {
    if (leads.length === 0) return;

    const headers = [
      "Title",
      "Platform",
      "Client",
      "Country",
      "Emails",
      "Phones",
      "LinkedIn",
      "Budget",
      "URL",
    ];
    const csvContent = [
      headers.join(","),
      ...leads.map((lead) =>
        [
          `"${lead.title || "N/A"}"`,
          `"${lead.platform || "N/A"}"`,
          `"${lead.client_name || "N/A"}"`,
          `"${lead.country || "N/A"}"`,
          `"${lead.emails?.join("; ") || "N/A"}"`,
          `"${lead.phones?.join("; ") || "N/A"}"`,
          `"${lead.linkedin_url || "N/A"}"`,
          `"${lead.budget || "N/A"}"`,
          `"${lead.url || "N/A"}"`,
        ].join(",")
      ),
    ].join("\n");

    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `leads_${new Date().toISOString().split("T")[0]}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="app">
      <div className="container">
        {/* Header */}
        <div className="header">
          <h1>🚀 Advanced Lead Generator</h1>
          <p className="subtitle">
            Extract fresh leads from platform accounts with LinkedIn
            intelligence
          </p>

          <div className="status-badge">
            <span className="status-indicator">{apiStatus}</span>
          </div>
        </div>

        {/* Main Form */}
        <div className="search-form">
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label htmlFor="prompt">🎯 Search Prompt</label>
              <input
                id="prompt"
                type="text"
                placeholder="Example: need website clients, need AI automation clients, need mobile app developer"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                className="form-input"
              />
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>🌐 Platforms</label>
                <div className="platform-checkboxes">
                  {platforms.map((platform) => (
                    <label key={platform.value} className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={selectedPlatforms.includes(platform.value)}
                        onChange={() => handlePlatformChange(platform.value)}
                      />
                      <span className="platform-info">
                        <strong>{platform.label}</strong>
                        <small>{platform.description}</small>
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="location">📍 Target Location</label>
                <select
                  id="location"
                  value={selectedLocation}
                  onChange={(e) => setSelectedLocation(e.target.value)}
                  className="form-select"
                >
                  {countries.map((country) => (
                    <option key={country.value} value={country.value}>
                      {country.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <button
              type="submit"
              className={`btn btn-primary btn-large ${
                loading ? "loading" : ""
              }`}
              disabled={loading}
            >
              {loading ? "🔄 Generating Leads..." : "🚀 Generate Fresh Leads"}
            </button>
          </form>
        </div>

        {/* Error Display */}
        {error && <div className="error-message">❌ {error}</div>}

        {/* Results */}
        {leads.length > 0 && (
          <>
            <div className="results-header">
              <div className="results-info">
                <h2>📊 Found {leads.length} Quality Leads</h2>
                <p>Showing leads from last 2-3 days with contact information</p>
              </div>
              <button onClick={exportToCSV} className="btn btn-secondary">
                📥 Export CSV
              </button>
            </div>

            <div className="leads-grid">
              {leads.map((lead, index) => (
                <div key={index} className="lead-card">
                  <div className="lead-header">
                    <div className="lead-title-section">
                      <h3 className="lead-title">{lead.title}</h3>
                      <div className="lead-badges">
                        <span
                          className={`platform-badge platform-${lead.platform
                            .toLowerCase()
                            .replace(".", "")}`}
                        >
                          {lead.platform}
                        </span>
                        <span
                          className="score-badge"
                          style={{
                            backgroundColor: getScoreColor(lead.score || 0),
                          }}
                        >
                          Score: {lead.score || 0}
                        </span>
                        {lead.country && (
                          <span className="country-badge">{lead.country}</span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="lead-content">
                    <div className="lead-description">
                      <p>{lead.description}</p>
                    </div>

                    <div className="lead-details">
                      {lead.client_name && lead.client_name !== "N/A" && (
                        <div className="detail-item">
                          <strong>👤 Client:</strong> {lead.client_name}
                        </div>
                      )}

                      {lead.company && lead.company !== "N/A" && (
                        <div className="detail-item">
                          <strong>🏢 Company:</strong> {lead.company}
                        </div>
                      )}

                      {lead.budget && lead.budget !== "N/A" && (
                        <div className="detail-item">
                          <strong>💰 Budget:</strong> {lead.budget}
                        </div>
                      )}

                      <div className="detail-item">
                        <strong>⏰ Posted:</strong> {lead.posting_time}
                      </div>
                    </div>

                    <div className="contact-section">
                      <div className="contact-info">
                        <strong>📞 Contact Information:</strong>
                        <p className="contact-display">
                          {getContactDisplay(
                            lead.emails,
                            lead.phones,
                            lead.linkedin_url
                          )}
                        </p>
                      </div>
                    </div>

                    <div className="lead-actions">
                      <a
                        href={lead.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn btn-outline"
                      >
                        🔗 View Original Post
                      </a>

                      {lead.linkedin_url && (
                        <a
                          href={lead.linkedin_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="btn btn-linkedin"
                        >
                          👔 LinkedIn Profile
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}

        {/* Empty State */}
        {!loading && leads.length === 0 && !error && (
          <div className="empty-state">
            <div className="empty-content">
              <h3>🎯 Ready to Find Fresh Leads?</h3>
              <p>
                Enter your search criteria above and discover quality clients
                from multiple platforms
              </p>

              <div className="example-prompts">
                <h4>💡 Example Prompts:</h4>
                <ul>
                  <li>"need website clients" - for web development projects</li>
                  <li>"need AI automation clients" - for AI/ML projects</li>
                  <li>"need mobile app developer" - for mobile development</li>
                  <li>"need graphic designer" - for design projects</li>
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
