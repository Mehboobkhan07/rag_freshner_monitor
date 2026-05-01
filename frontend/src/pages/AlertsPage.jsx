import { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { CheckCircle2, RefreshCcw } from "lucide-react";

import { alertApi } from "../api/alertApi";
import EmptyState from "../components/EmptyState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { formatDate } from "../utils/formatDate";
import { getErrorMessage } from "../utils/getErrorMessage";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  async function loadAlerts() {
    setLoading(true);
    try {
      const response = await alertApi.list();
      setAlerts(response.data);
    } catch (error) {
      toast.error(getErrorMessage(error, "Could not load alerts"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAlerts();
  }, []);

  async function resolveAlert(id) {
    try {
      await alertApi.resolve(id);
      toast.success("Alert resolved");
      await loadAlerts();
    } catch (error) {
      toast.error(getErrorMessage(error, "Could not resolve alert"));
    }
  }

  return (
    <div className="page-stack">
      <div className="page-actions">
        <button className="button secondary" type="button" onClick={loadAlerts}>
          <RefreshCcw size={16} />
          Refresh
        </button>
      </div>

      <section className="panel">
        <div className="panel-heading">
          <h2>Alert Queue</h2>
        </div>

        {loading ? (
          <LoadingState />
        ) : alerts.length ? (
          <div className="alert-list">
            {alerts.map((alert) => (
              <article className="alert-item" key={alert.id}>
                <div>
                  <div className="alert-title">
                    <h3>{alert.title}</h3>
                    <StatusBadge tone={alert.severity}>{alert.severity}</StatusBadge>
                    <StatusBadge tone={alert.status === "resolved" ? "low" : "medium"}>
                      {alert.status}
                    </StatusBadge>
                  </div>
                  <p>{alert.description}</p>
                  {alert.suggested_action ? <small>{alert.suggested_action}</small> : null}
                  <span>{formatDate(alert.created_at)}</span>
                </div>
                {alert.status !== "resolved" ? (
                  <button
                    className="button secondary"
                    type="button"
                    onClick={() => resolveAlert(alert.id)}
                  >
                    <CheckCircle2 size={16} />
                    Resolve
                  </button>
                ) : null}
              </article>
            ))}
          </div>
        ) : (
          <EmptyState title="No alerts" />
        )}
      </section>
    </div>
  );
}

