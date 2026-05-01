import { useState } from "react";
import toast from "react-hot-toast";
import { AlertTriangle, SendHorizontal } from "lucide-react";

import { chatApi } from "../api/chatApi";
import EmptyState from "../components/EmptyState.jsx";
import ScoreBadge from "../components/ScoreBadge.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { getErrorMessage } from "../utils/getErrorMessage";

export default function ChatPage() {
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState(5);
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState(null);

  async function submitQuery(event) {
    event.preventDefault();
    setLoading(true);
    try {
      const result = await chatApi.query({ query, top_k: Number(topK) });
      setResponse(result.data);
    } catch (error) {
      toast.error(getErrorMessage(error, "Chat request failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-stack">
      <section className="chat-layout">
        <form className="chat-composer" onSubmit={submitQuery}>
          <label>
            <span>Question</span>
            <textarea
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              rows={6}
              placeholder="What is the refund period?"
            />
          </label>
          <label>
            <span>Sources</span>
            <input
              type="number"
              min="1"
              max="10"
              value={topK}
              onChange={(event) => setTopK(event.target.value)}
            />
          </label>
          <button className="button primary" type="submit" disabled={loading || query.length < 2}>
            <SendHorizontal size={16} />
            {loading ? "Asking" : "Ask"}
          </button>
        </form>

        <div className="chat-result">
          {response ? (
            <>
              <article className="answer-panel">
                <h2>Answer</h2>
                <p>{response.answer}</p>
              </article>

              {response.warnings?.length ? (
                <div className="warning-list">
                  {response.warnings.map((warning) => (
                    <div className="warning-item" key={warning}>
                      <AlertTriangle size={16} />
                      <span>{warning}</span>
                    </div>
                  ))}
                </div>
              ) : null}

              <section className="source-list">
                <h2>Sources</h2>
                {response.sources?.map((source) => (
                  <article className="source-item" key={source.chunk_id}>
                    <div className="source-meta">
                      <strong>{source.document}</strong>
                      <span>v{source.version}</span>
                      <StatusBadge tone={source.is_stale ? "high" : "low"}>
                        {source.is_stale ? "stale" : "fresh"}
                      </StatusBadge>
                      <ScoreBadge score={source.freshness_score} />
                    </div>
                    <p>{source.chunk_text}</p>
                  </article>
                ))}
              </section>
            </>
          ) : (
            <EmptyState title="No answer yet" />
          )}
        </div>
      </section>
    </div>
  );
}

