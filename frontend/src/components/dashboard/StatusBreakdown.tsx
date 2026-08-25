import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Link } from "react-router-dom"
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts"
import { useEffect, useMemo } from "react"
import { useAppDispatch, useAppSelector } from "@/hooks/store"
import { fetchRuns } from "@/features/runs/runsSlice"

interface StatusData {
  name: string
  value: number
  color: string
  variant: "default" | "success" | "warning" | "destructive" | "info" | "secondary"
}

const STATUS_COLORS: Record<string, { color: string; variant: StatusData["variant"] }> = {
  completed: { color: "#16a34a", variant: "success" },
  completed_with_review: { color: "#d97706", variant: "warning" },
  running: { color: "#2563eb", variant: "info" },
  waiting: { color: "#ca8a04", variant: "warning" },
  failed: { color: "#dc2626", variant: "destructive" },
  aborted: { color: "#ea580c", variant: "destructive" },
  paused: { color: "#64748b", variant: "secondary" },
  crawling: { color: "#7c3aed", variant: "info" },
  searching: { color: "#0891b2", variant: "info" },
  researching: { color: "#0891b2", variant: "info" },
}

export function StatusBreakdown() {
  const dispatch = useAppDispatch()
  const { items, total, loading, error } = useAppSelector((s) => s.runs)

  useEffect(() => {
    if (!items || items.length === 0) {
      dispatch(fetchRuns({ all: true, page: 1, pageSize: 1000 }))
    }
  }, [dispatch, items])

  const statusData: StatusData[] = useMemo(() => {
    const counts: Record<string, number> = {}
    for (const r of items) {
      counts[r.status] = (counts[r.status] || 0) + 1
    }
    const entries: StatusData[] = Object.entries(counts).map(([name, value]) => {
      const meta = STATUS_COLORS[name] || { color: "#64748b", variant: "secondary" as const }
      return { name, value, color: meta.color, variant: meta.variant }
    })
    const order = ["completed", "completed_with_review", "running", "waiting", "paused", "crawling", "searching", "researching", "failed", "aborted"]
    entries.sort((a, b) => order.indexOf(a.name) - order.indexOf(b.name))
    return entries
  }, [items])

  const pageTotal = items.length

  return (
    <Card className="dashboard-card dashboard-card-tint-blue rounded-xl overflow-hidden">
      <CardHeader className="pb-2 pt-4 px-4">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <CardTitle className="text-base">Run Status Overview</CardTitle>
          <div className="flex items-center gap-2">
            {!loading && !error && (
              <span className="text-xs text-muted-foreground">
                {pageTotal} shown · {total} total
              </span>
            )}
            <Link
              to="/runs"
              className="text-xs text-primary font-medium hover:underline shrink-0"
            >
              View report
            </Link>
          </div>
        </div>
        {loading && (
          <p className="text-sm text-muted-foreground">Loading status breakdown…</p>
        )}
        {error && (
          <p className="text-sm text-destructive">{error}</p>
        )}
      </CardHeader>
      <CardContent className="pt-0 px-4 pb-4">
        <div className="h-64 w-full min-w-0">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={statusData}
              layout="vertical"
              margin={{ top: 4, right: 8, left: 4, bottom: 4 }}
            >
              <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
              <YAxis
                type="category"
                dataKey="name"
                width={80}
                tick={{ fontSize: 11 }}
                tickFormatter={(v) => v.charAt(0).toUpperCase() + v.slice(1)}
              />
              <Tooltip
                formatter={(value) => [Number(value ?? 0), "Runs"]}
                labelFormatter={(label) => `Status: ${String(label).charAt(0).toUpperCase() + String(label).slice(1)}`}
              />
              <Bar dataKey="value" name="Runs" radius={[0, 4, 4, 0]} maxBarSize={28}>
                {statusData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  )
}
