import { useEffect, useState } from "react";
import toast from "react-hot-toast";
import {
  AlertTriangle,
  FileText,
  Layers3,
  Radar,
  RefreshCcw,
  ShieldAlert,
  Target
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

import { dashboardApi } from "../api/dashboardApi";
import EmptyState from "../components/EmptyState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import MetricCard from "../components/MetricCard.jsx";
import ScoreBadge from "../components/ScoreBadge.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { formatDate } from "../utils/formatDate";
import { getErrorMessage } from "../utils/getErrorMessage";

export default function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [trends, setTrends] = useState([]);
  const [health, setHealth] = useState({ score: 0, tests: [] });
  const [loading, setLoading] = useState(true);

  async function loadDashboard() {
    setLoading(true);
    try {
      const [summaryResponse, trendsResponse, healthResponse] = await Promise.all([
        dashboardApi.summary(),
        dashboardApi.trends(),
        dashboardApi.retrievalHealth()
      ]);
      setSummary(summaryResponse.data);
      setTrends(trendsResponse.data);
      setHealth(healthResponse.data);
    } catch (error) {
      toast.error(getErrorMessage(error, "Could not load dashboard"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading) return <LoadingState />;

  const metrics = [
    {
      label: "Documents",
      value: summary?.total_documents || 0,
      icon: FileText,
      tone: "blue"
    },
    {
      label: "Chunks",
      value: summary?.total_chunks || 0,
      icon: Layers3,
      tone: "teal"
    },
    {
      label: "Stale Chunks",
      value: summary?.stale_chunks || 0,
      icon: AlertTriangle,
      tone: "amber"
    },
    {
      label: "Contradictions",
      value: summary?.contradictions || 0,
      icon: ShieldAlert,
      tone: "red"
    },
    {
      label: "Coverage Gaps",
      value: summary?.coverage_gaps || 0,
      icon: Target,
      tone: "violet"
    },
    {
      label: "Retrieval Health",
      value: summary?.retrieval_health_score || health?.score || 0,
      icon: Radar,
      tone: "green",
      suffix: "%"
    }
  ];

  return (
    <div className="page-stack">
      <div className="page-actions">
        <button className="button secondary" type="button" onClick={loadDashboard}>
          <RefreshCcw size={16} />
          Refresh
        </button>
      </div>

      <section className="metric-grid">
        {metrics.map((metric) => (
          <MetricCard key={metric.label} {...metric} />
        ))}
      </section>

      <section className="dashboard-grid">
        <article className="panel">
          <div className="panel-heading">
            <h2>Freshness Trend</h2>
            <ScoreBadge score={summary?.average_freshness_score || 0} />
          </div>
          {trends.length ? (
            <div className="chart-box">
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="freshness_score"
                    stroke="#0f766e"
                    strokeWidth={3}
                    dot={{ r: 4 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState title="No scan reports yet" />
          )}
        </article>

        <article className="panel">
          <div className="panel-heading">
            <h2>Retrieval Tests</h2>
            <ScoreBadge score={health?.score || 0} />
          </div>
          {health?.tests?.length ? (
            <div className="chart-box">
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={health.tests.slice(0, 8)}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="status" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="relevance_score" fill="#2563eb" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="freshness_score" fill="#0f766e" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState title="No retrieval tests yet" />
          )}
        </article>
      </section>

      <section className="two-column">
        <article className="panel">
          <div className="panel-heading">
            <h2>Latest Alerts</h2>
          </div>
          {summary?.latest_alerts?.length ? (
            <div className="list-stack">
              {summary.latest_alerts.map((alert) => (
                <div className="list-row" key={alert.id}>
                  <div>
                    <strong>{alert.title}</strong>
                    <p>{formatDate(alert.created_at)}</p>
                  </div>
                  <StatusBadge tone={alert.severity}>{alert.severity}</StatusBadge>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="No alerts" />
          )}
        </article>

        <article className="panel">
          <div className="panel-heading">
            <h2>Latest Reports</h2>
          </div>
          {summary?.latest_reports?.length ? (
            <div className="list-stack">
              {summary.latest_reports.map((report) => (
                <div className="list-row" key={report.id}>
                  <div>
                    <strong>{report.summary}</strong>
                    <p>{formatDate(report.created_at)}</p>
                  </div>
                  <StatusBadge tone={report.risk_level}>{report.risk_level}</StatusBadge>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="No reports" />
          )}
        </article>
      </section>
    </div>
  );
}

