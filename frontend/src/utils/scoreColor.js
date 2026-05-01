export function scoreTone(score) {
  if (score >= 80) return "good";
  if (score >= 60) return "watch";
  if (score >= 40) return "risk";
  return "bad";
}

