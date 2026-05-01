import { scoreTone } from "../utils/scoreColor";

export default function ScoreBadge({ score }) {
  const value = Number(score || 0);
  return <span className={`score-badge ${scoreTone(value)}`}>{value.toFixed(0)}</span>;
}

