import { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { ArrowLeft, RefreshCcw, ScanSearch } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { documentApi } from "../api/documentApi";
import { freshnessApi } from "../api/freshnessApi";
import EmptyState from "../components/EmptyState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import ScoreBadge from "../components/ScoreBadge.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { formatDate } from "../utils/formatDate";
import { getErrorMessage } from "../utils/getErrorMessage";

export default function DocumentDetailPage() {
  const { documentId } = useParams();
  const [document, setDocument] = useState(null);
  const [issues, setIssues] = useState(null);
  const [loading, setLoading] = useState(true);

  async function loadDetail() {
    setLoading(true);
    try {
      const [documentResponse, issuesResponse] = await Promise.all([
        documentApi.detail(documentId),
        documentApi.issues(documentId)
      ]);
      setDocument(documentResponse.data);
      setIssues(issuesResponse.data);
    } catch (error) {
      toast.error(getErrorMessage(error, "Could not load document"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDetail();
  }, [documentId]);

  async function scanDocument() {
    const scanToast = toast.loading("Running freshness scan");
    try {
      await freshnessApi.scan(documentId);
      toast.success("Scan complete", { id: scanToast });
      await loadDetail();
    } catch (error) {
      toast.error(getErrorMessage(error, "Scan failed"), { id: scanToast });
    }
  }

  async function reindexDocument() {
    const actionToast = toast.loading("Re-indexing document");
    try {
      await documentApi.reindex(documentId);
      toast.success("Re-indexed", { id: actionToast });
      await loadDetail();
    } catch (error) {
      toast.error(getErrorMessage(error, "Re-index failed"), { id: actionToast });
    }
  }

  if (loading) return <LoadingState />;
  if (!document) return <EmptyState title="Document not found" />;

  return (
    <div className="page-stack">
      <div className="page-actions split">
        <Link className="button secondary" to="/documents">
          <ArrowLeft size={16} />
          Back
        </Link>
        <div className="button-row">
          <button className="button secondary" type="button" onClick={reindexDocument}>
            <RefreshCcw size={16} />
            Re-index
          </button>
          <button className="button primary" type="button" onClick={scanDocument}>
            <ScanSearch size={16} />
            Scan
          </button>
        </div>
      </div>

      <section className="detail-header">
        <div>
          <h2>{document.title}</h2>
          <p>
            {document.source_type || "source"} · v{document.version} ·{" "}
            {formatDate(document.updated_at)}
          </p>
        </div>
        <ScoreBadge score={document.freshness_score} />
      </section>

      <section className="metric-grid compact">
        <article className="metric-card blue">
          <div>
            <p>Versions</p>
            <strong>{document.versions?.length || 0}</strong>
          </div>
        </article>
        <article className="metric-card teal">
          <div>
            <p>Chunks</p>
            <strong>{document.chunks?.length || 0}</strong>
          </div>
        </article>
        <article className="metric-card amber">
          <div>
            <p>Alerts</p>
            <strong>{issues?.alerts || 0}</strong>
          </div>
        </article>
        <article className="metric-card red">
          <div>
            <p>Contradictions</p>
            <strong>{issues?.contradictions || 0}</strong>
          </div>
        </article>
        <article className="metric-card violet">
          <div>
            <p>Coverage Gaps</p>
            <strong>{issues?.coverage_gaps || 0}</strong>
          </div>
        </article>
      </section>

      <section className="two-column">
        <article className="panel">
          <div className="panel-heading">
            <h2>Versions</h2>
          </div>
          {document.versions?.length ? (
            <div className="list-stack">
              {document.versions.map((version) => (
                <div className="list-row" key={version.id}>
                  <div>
                    <strong>Version {version.version}</strong>
                    <p>{version.file_hash.slice(0, 20)}...</p>
                  </div>
                  <span>{formatDate(version.created_at)}</span>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="No versions" />
          )}
        </article>

        <article className="panel">
          <div className="panel-heading">
            <h2>Status</h2>
          </div>
          <div className="status-grid">
            <span>Index</span>
            <StatusBadge tone={document.status === "indexed" ? "low" : "medium"}>
              {document.status}
            </StatusBadge>
            <span>Last indexed</span>
            <strong>{formatDate(document.last_indexed_at)}</strong>
            <span>Last checked</span>
            <strong>{formatDate(document.last_checked_at)}</strong>
          </div>
        </article>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <h2>Chunks</h2>
        </div>
        {document.chunks?.length ? (
          <div className="chunk-list">
            {document.chunks.map((chunk) => (
              <article className="chunk-item" key={chunk.id}>
                <div className="chunk-meta">
                  <strong>Chunk {chunk.chunk_index + 1}</strong>
                  <span>v{chunk.version}</span>
                  {chunk.section_title ? <span>{chunk.section_title}</span> : null}
                  <StatusBadge tone={chunk.is_stale ? "high" : "low"}>
                    {chunk.is_stale ? "stale" : "fresh"}
                  </StatusBadge>
                  <ScoreBadge score={chunk.freshness_score} />
                </div>
                <p>{chunk.text}</p>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState title="No chunks" />
        )}
      </section>
    </div>
  );
}

