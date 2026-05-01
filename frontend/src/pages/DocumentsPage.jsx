import { useEffect, useState } from "react";
import toast from "react-hot-toast";
import {
  ExternalLink,
  FileUp,
  Link as LinkIcon,
  RefreshCcw,
  ScanSearch,
  Trash2,
  Upload
} from "lucide-react";
import { Link } from "react-router-dom";

import { documentApi } from "../api/documentApi";
import { freshnessApi } from "../api/freshnessApi";
import EmptyState from "../components/EmptyState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import ScoreBadge from "../components/ScoreBadge.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { formatDate } from "../utils/formatDate";
import { getErrorMessage } from "../utils/getErrorMessage";

export default function DocumentsPage() {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [mode, setMode] = useState("file");
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState("");
  const [title, setTitle] = useState("");

  async function loadDocuments() {
    setLoading(true);
    try {
      const response = await documentApi.list();
      setDocuments(response.data);
    } catch (error) {
      toast.error(getErrorMessage(error, "Could not load documents"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDocuments();
  }, []);

  async function handleUpload(event) {
    event.preventDefault();
    setSubmitting(true);
    try {
      const response = await documentApi.upload({
        file: mode === "file" ? file : null,
        url: mode === "url" ? url : "",
        title
      });
      toast.success(response.data.message);
      setFile(null);
      setUrl("");
      setTitle("");
      await loadDocuments();
    } catch (error) {
      toast.error(getErrorMessage(error, "Upload failed"));
    } finally {
      setSubmitting(false);
    }
  }

  async function scanDocument(id) {
    const scanToast = toast.loading("Running freshness scan");
    try {
      await freshnessApi.scan(id);
      toast.success("Scan complete", { id: scanToast });
      await loadDocuments();
    } catch (error) {
      toast.error(getErrorMessage(error, "Scan failed"), { id: scanToast });
    }
  }

  async function scanAll() {
    const scanToast = toast.loading("Running full scan");
    try {
      await freshnessApi.scanAll();
      toast.success("Full scan complete", { id: scanToast });
      await loadDocuments();
    } catch (error) {
      toast.error(getErrorMessage(error, "Full scan failed"), { id: scanToast });
    }
  }

  async function reindexDocument(id) {
    const actionToast = toast.loading("Re-indexing document");
    try {
      await documentApi.reindex(id);
      toast.success("Re-indexed", { id: actionToast });
      await loadDocuments();
    } catch (error) {
      toast.error(getErrorMessage(error, "Re-index failed"), { id: actionToast });
    }
  }

  async function removeDocument(id) {
    if (
      !window.confirm(
        "Archive this document? It will be hidden from active retrieval, but version history is kept for audit."
      )
    ) {
      return;
    }
    try {
      await documentApi.remove(id);
      toast.success("Document archived");
      await loadDocuments();
    } catch (error) {
      toast.error(getErrorMessage(error, "Archive failed"));
    }
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <h2>Ingestion</h2>
          <div className="segmented-control">
            <button
              className={mode === "file" ? "active" : ""}
              type="button"
              onClick={() => setMode("file")}
            >
              <FileUp size={16} />
              File
            </button>
            <button
              className={mode === "url" ? "active" : ""}
              type="button"
              onClick={() => setMode("url")}
            >
              <LinkIcon size={16} />
              URL
            </button>
          </div>
        </div>

        <form className="upload-form" onSubmit={handleUpload}>
          <label>
            <span>Title</span>
            <input
              type="text"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Refund Policy"
            />
          </label>

          {mode === "file" ? (
            <label>
              <span>File</span>
              <input
                type="file"
                accept=".pdf,.txt,.md,.markdown,.docx"
                onChange={(event) => setFile(event.target.files?.[0] || null)}
              />
            </label>
          ) : (
            <label>
              <span>URL</span>
              <input
                type="url"
                value={url}
                onChange={(event) => setUrl(event.target.value)}
                placeholder="https://example.com/docs/refund-policy"
              />
            </label>
          )}

          <button
            className="button primary"
            type="submit"
            disabled={submitting || (mode === "file" ? !file : !url)}
          >
            <Upload size={16} />
            {submitting ? "Uploading" : "Upload"}
          </button>
        </form>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <h2>Knowledge Base</h2>
          <div className="button-row">
            <button className="button secondary" type="button" onClick={loadDocuments}>
              <RefreshCcw size={16} />
              Refresh
            </button>
            <button className="button primary" type="button" onClick={scanAll}>
              <ScanSearch size={16} />
              Scan All
            </button>
          </div>
        </div>

        {loading ? (
          <LoadingState />
        ) : documents.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Document</th>
                  <th>Version</th>
                  <th>Status</th>
                  <th>Freshness</th>
                  <th>Updated</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {documents.map((document) => (
                  <tr key={document.id}>
                    <td>
                      <Link className="table-link" to={`/documents/${document.id}`}>
                        {document.title}
                      </Link>
                      <small>{document.source_type || "source"}</small>
                    </td>
                    <td>v{document.version}</td>
                    <td>
                      <StatusBadge tone={document.status === "indexed" ? "low" : "medium"}>
                        {document.status}
                      </StatusBadge>
                    </td>
                    <td>
                      <ScoreBadge score={document.freshness_score} />
                    </td>
                    <td>{formatDate(document.updated_at)}</td>
                    <td>
                      <div className="icon-row">
                        <Link
                          className="icon-button"
                          to={`/documents/${document.id}`}
                          title="Open"
                        >
                          <ExternalLink size={16} />
                        </Link>
                        <button
                          className="icon-button"
                          type="button"
                          onClick={() => scanDocument(document.id)}
                          title="Scan"
                        >
                          <ScanSearch size={16} />
                        </button>
                        <button
                          className="icon-button"
                          type="button"
                          onClick={() => reindexDocument(document.id)}
                          title="Re-index"
                        >
                          <RefreshCcw size={16} />
                        </button>
                        <button
                          className="icon-button danger"
                          type="button"
                          onClick={() => removeDocument(document.id)}
                          title="Archive"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState title="No documents indexed" />
        )}
      </section>
    </div>
  );
}
