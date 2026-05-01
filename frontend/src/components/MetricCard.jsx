export default function MetricCard({ label, value, icon: Icon, tone = "neutral", suffix = "" }) {
  return (
    <article className={`metric-card ${tone}`}>
      <div className="metric-icon">{Icon ? <Icon size={20} /> : null}</div>
      <div>
        <p>{label}</p>
        <strong>
          {value}
          {suffix}
        </strong>
      </div>
    </article>
  );
}

