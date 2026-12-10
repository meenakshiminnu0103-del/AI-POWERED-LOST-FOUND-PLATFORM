import { Badge } from "@/components/ui/badge";

export function ConfidenceBadge({ score }: { score: number }) {
  if (score >= 90) {
    return <Badge variant="success">{score.toFixed(1)}% • Very strong potential match</Badge>;
  }
  if (score >= 75) {
    return <Badge variant="default">{score.toFixed(1)}% • Strong potential match</Badge>;
  }
  if (score >= 50) {
    return <Badge variant="warning">{score.toFixed(1)}% • Possible match</Badge>;
  }
  return <Badge variant="neutral">{score.toFixed(1)}% • Low priority</Badge>;
}

export function StatusBadge({ status }: { status: string }) {
  const normalized = status.toLowerCase();
  if (["recovered", "approved", "ownership verified"].includes(normalized)) {
    return <Badge variant="success">{status}</Badge>;
  }
  if (["verification pending", "under review", "collection scheduled", "matched"].includes(normalized)) {
    return <Badge variant="default">{status}</Badge>;
  }
  if (["rejected", "flagged", "removed"].includes(normalized)) {
    return <Badge variant="danger">{status}</Badge>;
  }
  return <Badge variant="info">{status}</Badge>;
}
