import { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { RefreshCcw } from "lucide-react";
import { Link } from "react-router-dom";

import { reportApi } from "../api/reportApi";
import EmptyState from "../components/EmptyState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import ScoreBadge from "../components/ScoreBadge.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { formatDate } from "../utils/formatDate";
import { getErrorMessage } from "../utils/getErrorMessage";

function parseActions(value) {
  try {
    const parsed = JSON.parse(value || "[]");
    return Array.isArray(parsed) ? parsed : [String(parsed)];
  } catch {
    return value ? [value] : [];
  }
}

export default function ReportsPage() {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);

  async function loadReports() {
    setLoading(true);
    try {
      const response = await reportApi.list();
      setReports(response.data);
    } catch (error) {
      toast.error(getErrorMessage(error, "Could not load reports"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadReports();
  }, []);

  return (
    <div className="page-stack">
      <div className="page-actions">
        <button className="button secondary" type="button" onClick={loadReports}>
          <RefreshCcw size={16} />
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState />
      ) : reports.length ? (
        <section className="report-grid">
          {reports.map((report) => (
            <article className="report-card" key={report.id}>
              <div className="report-head">
                <StatusBadge tone={report.risk_level}>{report.risk_level}</StatusBadge>
                <span>{formatDate(report.created_at)}</span>
              </div>
              <h2>{report.summary}</h2>
              <div className="report-scores">
                <span>
                  Freshness <ScoreBadge score={report.freshness_score} />
                </span>
                <span>
                  Retrieval <ScoreBadge score={report.retrieval_health_score} />
                </span>
              </div>
              <div className="issue-strip">
                <span>{report.total_stale_chunks} stale</span>
                <span>{report.total_contradictions} conflicts</span>
                <span>{report.total_coverage_gaps} gaps</span>
              </div>
              <ul className="action-list">
                {parseActions(report.recommended_actions).map((action) => (
                  <li key={action}>{action}</li>
                ))}
              </ul>
              <Link className="button secondary" to={`/documents/${report.document_id}`}>
                Open Document
              </Link>
            </article>
          ))}
        </section>
      ) : (
        <section className="panel">
          <EmptyState title="No reports" />
        </section>
      )}
    </div>
  );
}

