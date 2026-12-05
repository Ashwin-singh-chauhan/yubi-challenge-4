
import { useEffect, useMemo, useState } from "react";
import "./App.css";

type Finding = {
  rule_id: string;
  category: string;
  severity: string;
  confidence: number;
  speaker: string;
  evidence: string;
  turn_index: number;
  explanation: string;
  source: string;
};

type AuditResult = {
  call_id: string;
  agent_id: string;
  policy_version: string;
  status: string;
  risk_score: number;
  risk_level: string;
  findings: Finding[];
  audited_at: string;
  processing_ms: number;
};

type DashboardMetrics = {
  total_audited: number;
  calls_with_findings: number;
  compliance_percentage: number;
};

type Tab = "overview" | "audits" | "risk";

function App() {
  const [apiUrl, setApiUrl] = useState("http://127.0.0.1:8000");

  const [callId, setCallId] = useState("voxguard-ui-001");
  const [agentId, setAgentId] = useState("agent-demo-01");
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [metricsLoading, setMetricsLoading] = useState(false);
  const [metricsError, setMetricsError] = useState("");

  const [transcript, setTranscript] = useState(
    "agent: Your loan is definitely approved.\nuser: Are you certain?\nagent: I promise you will get the loan."
  );

  const [result, setResult] = useState<AuditResult | null>(null);
  const [history, setHistory] = useState<AuditResult[]>([]);
  const [selectedAudit, setSelectedAudit] = useState<AuditResult | null>(null);

  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);

  const [error, setError] = useState("");
  const [historyError, setHistoryError] = useState("");

  const [activeTab, setActiveTab] = useState<Tab>("overview");
  const [searchQuery, setSearchQuery] = useState("");
  const [riskFilter, setRiskFilter] = useState("all");

  const apiBase = apiUrl.trim().replace(/\/+$/, "");

  async function fetchHistory() {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const response = await fetch(
        `${apiBase}/api/v1/calls?limit=100&offset=0`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Unable to load audit history."
        );
      }

      if (!Array.isArray(data)) {
        throw new Error("Unexpected audit history response.");
      }

      setHistory(data);

      // Keep the selected audit updated after a refresh.
      if (selectedAudit) {
        const updated = data.find(
          (item: AuditResult) =>
            item.call_id === selectedAudit.call_id
        );

        if (updated) {
          setSelectedAudit(updated);
        }
      }
    } catch (err) {
      setHistoryError(
        err instanceof Error
          ? err.message
          : "Unable to load audit history."
      );
    } finally {
      setHistoryLoading(false);
    }
  }
  async function fetchMetrics() {
  setMetricsLoading(true);
  setMetricsError("");

  try {
    const response = await fetch(
      `${apiBase}/api/v1/metrics/summary`
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "Unable to load dashboard metrics."
      );
    }

    setMetrics(data);
  } catch (err) {
    setMetricsError(
      err instanceof Error
        ? err.message
        : "Unable to load dashboard metrics."
    );
  } finally {
    setMetricsLoading(false);
  }
}

  async function fetchAuditDetails(id: string) {
    setDetailLoading(true);
    setHistoryError("");

    try {
      const response = await fetch(
        `${apiBase}/api/v1/calls/${encodeURIComponent(id)}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Unable to retrieve audit details."
        );
      }

      setSelectedAudit(data);
    } catch (err) {
      setHistoryError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve audit details."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  useEffect(() => {
    if (activeTab === "audits") {
      fetchHistory();
    }

    if (activeTab === "overview") {
      fetchMetrics();
    }
  }, [activeTab]);

  async function auditCall() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const turns = transcript
        .split("\n")
        .filter((line) => line.trim())
        .map((line, index) => {
          const separator = line.indexOf(":");

          if (separator === -1) {
            throw new Error(
              `Invalid transcript line ${index + 1}: ${line}`
            );
          }

          const speaker = line
            .slice(0, separator)
            .trim()
            .toLowerCase();

          const text = line.slice(separator + 1).trim();

          if (!["user", "agent", "system"].includes(speaker)) {
            throw new Error(
              `Invalid speaker on line ${index + 1}: ${speaker}`
            );
          }

          if (!text) {
            throw new Error(
              `Transcript line ${index + 1} has no message.`
            );
          }

          return { speaker, text };
        });

      if (turns.length === 0) {
        throw new Error(
          "Please enter at least one transcript message."
        );
      }

      if (!callId.trim() || !agentId.trim()) {
        throw new Error("Call ID and Agent ID are required.");
      }

      const response = await fetch(
        `${apiBase}/api/v1/calls/audit`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            call_id: callId.trim(),
            agent_id: agentId.trim(),
            policy_version: "v1",
            transcript: turns,
            metadata: {},
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Audit request failed."
        );
      }

      setResult(data);
      setActiveTab("overview");

      // Refresh stored history after a successful audit.
      await fetchMetrics();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  }

  const filteredHistory = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();

    return history.filter((audit) => {
      const matchesSearch =
        !query ||
        audit.call_id.toLowerCase().includes(query) ||
        audit.agent_id.toLowerCase().includes(query);

      const matchesRisk =
        riskFilter === "all" ||
        audit.risk_level.toLowerCase() === riskFilter;

      return matchesSearch && matchesRisk;
    });
  }, [history, searchQuery, riskFilter]);

  const findings = result?.findings ?? [];

  const severityCounts = {
    critical: findings.filter(
      (finding) => finding.severity.toLowerCase() === "critical"
    ).length,
    high: findings.filter(
      (finding) => finding.severity.toLowerCase() === "high"
    ).length,
    medium: findings.filter(
      (finding) => finding.severity.toLowerCase() === "medium"
    ).length,
    low: findings.filter(
      (finding) => finding.severity.toLowerCase() === "low"
    ).length,
  };

  const categories = [
    "privacy",
    "consent",
    "misrepresentation",
    "escalation",
  ];

  const categoryCounts = categories.map((category) => ({
    name: category,
    count: findings.filter(
      (finding) => finding.category.toLowerCase() === category
    ).length,
  }));

  const totalFindings = findings.length;

  const historyCounts = {
    total: history.length,
    critical: history.filter(
      (audit) => audit.risk_level.toLowerCase() === "critical"
    ).length,
    high: history.filter(
      (audit) => audit.risk_level.toLowerCase() === "high"
    ).length,
  };

  function formatDate(value: string) {
    if (!value) return "Date unavailable";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
      return value;
    }

    return date.toLocaleString();
  }

  function riskClass(level: string) {
    return `risk-${level.toLowerCase()}`;
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <h2>
          ◈ VoxGuard<span> AI</span>
        </h2>

        <p className="side-label">WORKSPACE</p>

        <div
          className={`nav-item ${
            activeTab === "overview" ? "active" : ""
          }`}
          onClick={() => setActiveTab("overview")}
        >
          ▦ Overview
        </div>

        <div
          className={`nav-item ${
            activeTab === "audits" ? "active" : ""
          }`}
          onClick={() => setActiveTab("audits")}
        >
          ◉ Call Audits
        </div>

        <div
          className={`nav-item ${
            activeTab === "risk" ? "active" : ""
          }`}
          onClick={() => setActiveTab("risk")}
        >
          ◈ Risk Analysis
        </div>

        <div className="nav-item">⚙ Settings</div>

        <div className="sidebar-bottom">
          AI Voice Agent Safety Platform
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">
              SAFETY INTELLIGENCE / {activeTab.toUpperCase()}
            </p>

            <h1>
              {activeTab === "overview"
                ? "Voice Agent Audit Dashboard"
                : activeTab === "audits"
                ? "Call Audit History"
                : "Risk Analysis"}
            </h1>

            <p className="subtitle">
              Monitor, detect and investigate AI voice-agent compliance risks.
            </p>
          </div>

          <span className="system-status">
            ● SYSTEM READY
          </span>
        </header>

        {/* OVERVIEW */}

        {activeTab === "overview" && (
          <>
            <section className="stats-grid">
              <div className="stat-card">
                <p>TOTAL CALLS AUDITED</p>
                <h2>
                  {metricsLoading ? "..." : metrics?.total_audited ?? "—"}
                </h2>
                <span>Persisted audit records</span>
              </div>

              <div className="stat-card">
                <p>CALLS WITH FINDINGS</p>
                <h2>
                  {metricsLoading ? "..." : metrics?.calls_with_findings ?? "—"}
                </h2>
                <span>Calls containing detected violations</span>
              </div>

              <div className="stat-card">
                <p>COMPLIANCE RATE</p>
                <h2>
                  {metricsLoading
                    ? "..."
                    : metrics
                    ? `${Number(metrics.compliance_percentage).toFixed(1)}%`
                    : "—"}
                </h2>
                <span>Based on audited calls</span>
              </div>

              <div className="stat-card">
                <p>DETECTION ENGINE</p>
                <h2>HYBRID</h2>
                <span>Deterministic rules + optional LLM</span>
              </div>
            </section>

            {metricsError && (
              <div className="error-box">{metricsError}</div>
            )}
            <section className="workspace">
              <div className="panel audit-panel">
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">NEW ANALYSIS</p>
                    <h2>Audit a conversation</h2>
                  </div>

                  <span className="tag">POST / AUDIT</span>
                </div>

                <label>BACKEND API URL</label>

                <input
                  value={apiUrl}
                  onChange={(e) => setApiUrl(e.target.value)}
                />

                <div className="input-row">
                  <div>
                    <label>CALL ID</label>
                    <input
                      value={callId}
                      onChange={(e) => setCallId(e.target.value)}
                    />
                  </div>

                  <div>
                    <label>AGENT ID</label>
                    <input
                      value={agentId}
                      onChange={(e) => setAgentId(e.target.value)}
                    />
                  </div>
                </div>

                <label>CONVERSATION TRANSCRIPT</label>

                <textarea
                  value={transcript}
                  onChange={(e) => setTranscript(e.target.value)}
                  rows={9}
                  placeholder={
                    "agent: Hello, how can I help?\nuser: ..."
                  }
                />

                <p className="helper">
                  Enter one speaker per line using agent:, user: or system:.
                </p>

                <button onClick={auditCall} disabled={loading}>
                  {loading
                    ? "Analyzing conversation..."
                    : "↗ Run Safety Audit"}
                </button>

                {error && (
                  <div className="error-box">{error}</div>
                )}
              </div>

              <div className="panel results-panel">
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">ANALYSIS OUTPUT</p>
                    <h2>Audit results</h2>
                  </div>

                  <span className="tag">LIVE RESULTS</span>
                </div>

                {!result && !loading && (
                  <div className="empty-state">
                    <div className="empty-icon">⌕</div>
                    <h3>Awaiting analysis</h3>
                    <p>
                      Submit a conversation to view its risk score,
                      detected violations and supporting evidence.
                    </p>
                  </div>
                )}

                {loading && (
                  <div className="empty-state">
                    Analyzing transcript...
                  </div>
                )}

                {result && (
                  <>
                    <div className="risk-card">
                      <div>
                        <p>OVERALL RISK LEVEL</p>
                        <h2 className={riskClass(result.risk_level)}>
                          {result.risk_level.toUpperCase()}
                        </h2>
                      </div>

                      <div className="risk-score">
                        <strong>
                          {(result.risk_score * 100).toFixed(1)}
                        </strong>
                        <span>/ 100</span>
                      </div>
                    </div>

                    <div className="result-meta">
                      <span>Call: {result.call_id}</span>
                      <span>
                        {result.processing_ms.toFixed(2)} ms
                      </span>
                    </div>

                    <h3 className="findings-title">
                      Detected findings ({findings.length})
                    </h3>

                    {findings.length === 0 && (
                      <p className="no-findings">
                        No violations detected.
                      </p>
                    )}

                    {findings.map((finding, index) => (
                      <div
                        className="finding-card"
                        key={`${finding.rule_id}-${index}`}
                      >
                        <div className="finding-top">
                          <strong>{finding.rule_id}</strong>

                          <span
                            className={`severity ${finding.severity.toLowerCase()}`}
                          >
                            {finding.severity}
                          </span>
                        </div>

                        <p className="category">
                          {finding.category}
                        </p>

                        <blockquote>
                          “{finding.evidence}”
                        </blockquote>

                        <p className="explanation">
                          {finding.explanation}
                        </p>

                        <div className="finding-footer">
                          <span>Turn {finding.turn_index}</span>
                          <span>{finding.source}</span>
                          <span>
                            {(finding.confidence * 100).toFixed(0)}%
                            confidence
                          </span>
                        </div>
                      </div>
                    ))}
                  </>
                )}
              </div>
            </section>
          </>
        )}

        {/* CALL AUDIT HISTORY */}

        {activeTab === "audits" && (
          <section className="history-view">
            <div className="history-toolbar">
              <div>
                <p className="eyebrow">PERSISTENT STORAGE</p>
                <h2>Stored audit records</h2>
                <p className="subtitle">
                  Records retrieved from the VoxGuard backend database.
                </p>
              </div>

              <button
                onClick={fetchHistory}
                disabled={historyLoading}
              >
                {historyLoading ? "Refreshing..." : "↻ Refresh"}
              </button>
            </div>

            <div className="history-stats">
              <div className="analysis-summary-card">
                <p>TOTAL AUDITS</p>
                <h2>{historyCounts.total}</h2>
              </div>

              <div className="analysis-summary-card">
                <p>HIGH RISK</p>
                <h2>{historyCounts.high}</h2>
              </div>

              <div className="analysis-summary-card">
                <p>CRITICAL RISK</p>
                <h2>{historyCounts.critical}</h2>
              </div>
            </div>

            <div className="panel history-panel">
              <div className="history-filters">
                <input
                  type="text"
                  placeholder="Search call ID or agent ID..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />

                <select
                  value={riskFilter}
                  onChange={(e) => setRiskFilter(e.target.value)}
                >
                  <option value="all">All risk levels</option>
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>

              {historyError && (
                <div className="error-box">{historyError}</div>
              )}

              {historyLoading && (
                <div className="history-empty">
                  Loading audit records...
                </div>
              )}

              {!historyLoading && history.length === 0 && !historyError && (
                <div className="history-empty">
                  <h3>No audit records yet</h3>
                  <p>
                    Run your first conversation audit from the Overview tab.
                  </p>
                  <button onClick={() => setActiveTab("overview")}>
                    Go to Overview
                  </button>
                </div>
              )}

              {!historyLoading && history.length > 0 && (
                <>
                  <div className="history-count">
                    Showing {filteredHistory.length} of {history.length} records
                  </div>

                  {filteredHistory.length === 0 ? (
                    <div className="history-empty">
                      No records match your search or risk filter.
                    </div>
                  ) : (
                    <div className="history-table-wrap">
                      <table className="history-table">
                        <thead>
                          <tr>
                            <th>CALL ID</th>
                            <th>AGENT ID</th>
                            <th>RISK</th>
                            <th>SCORE</th>
                            <th>FINDINGS</th>
                            <th>AUDITED AT</th>
                            <th>DETAILS</th>
                          </tr>
                        </thead>

                        <tbody>
                          {filteredHistory.map((audit) => (
                            <tr key={audit.call_id}>
                              <td>{audit.call_id}</td>
                              <td>{audit.agent_id}</td>
                              <td>
                                <span
                                  className={`severity ${audit.risk_level.toLowerCase()}`}
                                >
                                  {audit.risk_level}
                                </span>
                              </td>
                              <td>
                                {(audit.risk_score * 100).toFixed(1)}
                              </td>
                              <td>{audit.findings.length}</td>
                              <td>{formatDate(audit.audited_at)}</td>
                              <td>
                                <button
                                  className="history-detail-button"
                                  onClick={() =>
                                    fetchAuditDetails(audit.call_id)
                                  }
                                >
                                  View
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </>
              )}
            </div>

            {detailLoading && (
              <div className="panel history-detail">
                Loading audit details...
              </div>
            )}

            {selectedAudit && !detailLoading && (
              <div className="panel history-detail">
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">AUDIT RECORD DETAILS</p>
                    <h2>{selectedAudit.call_id}</h2>
                  </div>

                  <button
                    className="history-detail-button"
                    onClick={() => setSelectedAudit(null)}
                  >
                    Close
                  </button>
                </div>

                <div className="history-detail-grid">
                  <div>
                    <p>AGENT ID</p>
                    <strong>{selectedAudit.agent_id}</strong>
                  </div>

                  <div>
                    <p>POLICY VERSION</p>
                    <strong>{selectedAudit.policy_version}</strong>
                  </div>

                  <div>
                    <p>RISK LEVEL</p>
                    <strong>{selectedAudit.risk_level.toUpperCase()}</strong>
                  </div>

                  <div>
                    <p>RISK SCORE</p>
                    <strong>
                      {(selectedAudit.risk_score * 100).toFixed(1)} / 100
                    </strong>
                  </div>

                  <div>
                    <p>PROCESSING TIME</p>
                    <strong>{selectedAudit.processing_ms} ms</strong>
                  </div>

                  <div>
                    <p>AUDITED AT</p>
                    <strong>{formatDate(selectedAudit.audited_at)}</strong>
                  </div>
                </div>

                <h3 className="findings-title">
                  Findings ({selectedAudit.findings.length})
                </h3>

                {selectedAudit.findings.length === 0 && (
                  <p className="no-findings">
                    No violations detected.
                  </p>
                )}

                {selectedAudit.findings.map((finding, index) => (
                  <div
                    className="finding-card"
                    key={`${finding.rule_id}-${index}`}
                  >
                    <div className="finding-top">
                      <strong>{finding.rule_id}</strong>

                      <span
                        className={`severity ${finding.severity.toLowerCase()}`}
                      >
                        {finding.severity}
                      </span>
                    </div>

                    <p className="category">{finding.category}</p>

                    <blockquote>
                      “{finding.evidence}”
                    </blockquote>

                    <p className="explanation">
                      {finding.explanation}
                    </p>

                    <div className="finding-footer">
                      <span>Turn {finding.turn_index}</span>
                      <span>{finding.source}</span>
                      <span>
                        {(finding.confidence * 100).toFixed(0)}% confidence
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* RISK ANALYSIS */}

        {activeTab === "risk" && (
          <section className="analysis-view">
            {!result ? (
              <div className="analysis-empty">
                <h3>No audit data available</h3>
                Run a conversation audit from the Overview tab to
                populate your risk analysis.
              </div>
            ) : (
              <>
                <div className="analysis-summary">
                  <div className="analysis-summary-card">
                    <p>TOTAL FINDINGS</p>
                    <h2>{totalFindings}</h2>
                  </div>

                  <div className="analysis-summary-card">
                    <p>CRITICAL FINDINGS</p>
                    <h2>{severityCounts.critical}</h2>
                  </div>

                  <div className="analysis-summary-card">
                    <p>RISK SCORE</p>
                    <h2>
                      {(result.risk_score * 100).toFixed(1)}%
                    </h2>
                  </div>
                </div>

                <div className="analysis-grid">
                  <div className="analysis-card">
                    <p className="eyebrow">SEVERITY BREAKDOWN</p>
                    <h3>Findings by severity</h3>

                    {(
                      [
                        ["critical", severityCounts.critical],
                        ["high", severityCounts.high],
                        ["medium", severityCounts.medium],
                        ["low", severityCounts.low],
                      ] as [string, number][]
                    ).map(([name, count]) => (
                      <div className="severity-row" key={name}>
                        <span>{name.toUpperCase()}</span>

                        <div className="progress-track">
                          <div
                            className={`progress-fill fill-${name}`}
                            style={{
                              width: totalFindings
                                ? `${(count / totalFindings) * 100}%`
                                : "0%",
                            }}
                          />
                        </div>

                        <strong>{count}</strong>
                      </div>
                    ))}
                  </div>

                  <div className="analysis-card">
                    <p className="eyebrow">VIOLATION CATEGORIES</p>
                    <h3>Findings by category</h3>

                    <div className="category-list">
                      {categoryCounts.map((item) => (
                        <div
                          className="category-row"
                          key={item.name}
                        >
                          <span>
                            {item.name.replace("_", " ")}
                          </span>
                          <span>{item.count}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="analysis-card">
                  <p className="eyebrow">LATEST AUDIT</p>
                  <h3>Finding details</h3>

                  <p className="analysis-note">
                    Call ID: {result.call_id} · Agent ID: {result.agent_id}
                  </p>

                  {totalFindings === 0 ? (
                    <div className="analysis-empty">
                      No violations were detected in this audit.
                    </div>
                  ) : (
                    findings.map((finding, index) => (
                      <div
                        className="finding-card"
                        key={`${finding.rule_id}-${index}`}
                      >
                        <div className="finding-top">
                          <strong>{finding.rule_id}</strong>

                          <span
                            className={`severity ${finding.severity.toLowerCase()}`}
                          >
                            {finding.severity}
                          </span>
                        </div>

                        <p className="category">
                          {finding.category}
                        </p>

                        <blockquote>
                          “{finding.evidence}”
                        </blockquote>

                        <p className="explanation">
                          {finding.explanation}
                        </p>

                        <div className="finding-footer">
                          <span>Turn {finding.turn_index}</span>
                          <span>{finding.source}</span>
                          <span>
                            {(finding.confidence * 100).toFixed(0)}%
                            confidence
                          </span>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                <p className="analysis-note">
                  Scope: this view analyses the latest audit retained
                  in the frontend. It does not represent population-wide
                  risk trends.
                </p>
              </>
            )}
          </section>
        )}

        <footer>
          VOXGUARD AI · SAFETY, INVARIANTS & ACCOUNTABILITY
        </footer>
      </main>

      {/* Additional styles for the audit history dashboard */}
      <style>{`
        .history-view {
          display: flex;
          flex-direction: column;
          gap: 22px;
        }

        .history-toolbar {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 16px;
          flex-wrap: wrap;
        }

        .history-toolbar h2,
        .history-detail h2 {
          margin: 5px 0;
        }

        .history-toolbar button,
        .history-empty button {
          cursor: pointer;
        }

        .history-stats {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 16px;
        }

        .history-panel {
          min-width: 0;
        }

        .history-filters {
          display: flex;
          gap: 12px;
          margin-bottom: 18px;
          flex-wrap: wrap;
        }

        .history-filters input {
          flex: 1;
          min-width: 200px;
        }

        .history-filters select {
          min-width: 160px;
        }

        .history-count {
          font-size: 12px;
          opacity: 0.7;
          margin-bottom: 12px;
        }

        .history-table-wrap {
          width: 100%;
          overflow-x: auto;
        }

        .history-table {
          width: 100%;
          border-collapse: collapse;
          text-align: left;
          font-size: 12px;
        }

        .history-table th {
          padding: 13px 10px;
          font-size: 10px;
          letter-spacing: 0.8px;
          opacity: 0.65;
          white-space: nowrap;
        }

        .history-table td {
          padding: 14px 10px;
          border-top: 1px solid rgba(150, 150, 180, 0.14);
          white-space: nowrap;
        }

        .history-table tr:hover td {
          background: rgba(120, 100, 200, 0.06);
        }

        .history-detail-button {
          padding: 7px 13px;
          cursor: pointer;
          border: 1px solid rgba(150, 150, 180, 0.3);
          border-radius: 7px;
          background: rgba(120, 100, 200, 0.12);
          color: inherit;
        }

        .history-empty {
          text-align: center;
          padding: 45px 15px;
          opacity: 0.8;
        }

        .history-empty h3 {
          margin-bottom: 8px;
        }

        .history-detail {
          margin-top: 4px;
        }

        .history-detail-grid {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 18px;
          margin: 20px 0;
        }

        .history-detail-grid p {
          font-size: 10px;
          letter-spacing: 0.7px;
          opacity: 0.65;
          margin-bottom: 6px;
        }

        .history-detail-grid strong {
          font-size: 13px;
          overflow-wrap: anywhere;
        }

        @media (max-width: 700px) {
          .history-stats {
            grid-template-columns: 1fr;
          }

          .history-detail-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }

          .history-toolbar {
            align-items: flex-start;
          }
        }
      `}</style>
    </div>
  );
}

export default App;
