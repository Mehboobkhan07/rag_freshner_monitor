import { Inbox } from "lucide-react";

export default function EmptyState({ title = "No records yet" }) {
  return (
    <div className="empty-state">
      <Inbox size={24} />
      <span>{title}</span>
    </div>
  );
}

