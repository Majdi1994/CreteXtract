import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Link } from "react-router-dom"
import { useAppSelector } from "@/hooks/store"
import type { Run } from "@/features/runs/api"

const statusVariant: Record<string, "default" | "success" | "warning" | "destructive" | "secondary" | "info"> = {
  completed: "success",
  running: "info",
  waiting: "warning",
  crawling: "info",
  searching: "info",
  researching: "info",
  paused: "secondary",
  failed: "destructive",
  aborted: "destructive",
}

export function RecentRuns() {
  const { items, loading } = useAppSelector((s) => s.runs)

  const recent: Run[] = items.length > 0
    ? [...items]
        .sort((a, b) => new Date(b.startDate).getTime() - new Date(a.startDate).getTime())
        .slice(0, 5)
    : []

  return (
    <Card className="dashboard-card dashboard-card-tint-violet rounded-xl h-full flex flex-col min-h-0 overflow-hidden">
      <CardHeader className="pb-1 pt-4 px-4 shrink-0">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium text-card-foreground">Recent runs</CardTitle>
          <Link
            to="/runs"
            className="text-xs text-primary font-medium hover:underline shrink-0"
          >
            View report
          </Link>
        </div>
      </CardHeader>
      <CardContent className="pt-0 px-4 pb-4 flex-1 min-h-0 overflow-hidden flex flex-col">
        {loading && items.length === 0 ? (
          <p className="text-xs text-muted-foreground">Loading…</p>
        ) : recent.length === 0 ? (
          <p className="text-xs text-muted-foreground">No runs yet. Start a new run to see them here.</p>
        ) : (
          <ul className="space-y-1 min-h-0 overflow-y-auto max-h-[82px]">
            {recent.map((run) => (
              <li key={run.id}>
                <Link
                  to={`/runs/${run.id}`}
                  className="flex items-center justify-between gap-2 rounded-md px-2 py-1 text-sm hover:bg-muted/50 transition-colors group"
                >
                  <span className="truncate text-foreground group-hover:text-primary text-xs">
                    {run.name || run.id.slice(0, 8)}
                  </span>
                  <Badge variant={statusVariant[run.status] ?? "secondary"} className="text-[10px] shrink-0 py-0 px-1.5">
                    {run.status}
                  </Badge>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}
