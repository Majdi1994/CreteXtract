import { useEffect, useMemo, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { RunsAPI, Run } from "@/features/runs/api";
import { formatRunDuration } from "@/lib/datetime";
import { getLlmLabel } from "@/lib/llmLabels";

type StatusSummary = {
  total: number;
  completed: number;
  running: number;
  failed: number;
  aborted: number;
};

type LlmSummary = {
  runs: number;
  completed: number;
  failed: number;
  aborted: number;
  totalDurationMs: number;
};

export default function Reports() {
  const [runs, setRuns] = useState<Run[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | undefined>();

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true);
        setError(undefined);
        // Fetch up to 1000 runs for analytics; backend paginates.
        const res = await RunsAPI.list({ all: true, page: 1, pageSize: 1000 });
        setRuns(res.items);
      } catch (e: any) {
        setError(e?.message || "Failed to load analytics");
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const statusSummary: StatusSummary = useMemo(() => {
    const base: StatusSummary = { total: runs.length, completed: 0, running: 0, failed: 0, aborted: 0 };
    for (const r of runs) {
      if (r.status === "completed" || r.status === "completed_with_review") base.completed++;
      else if (r.status === "running" || r.status === "researching" || r.status === "searching" || r.status === "crawling")
        base.running++;
      else if (r.status === "failed") base.failed++;
      else if (r.status === "aborted") base.aborted++;
    }
    return base;
  }, [runs]);

  const avgDurationMs = useMemo(() => {
    const durations: number[] = [];
    for (const r of runs) {
      if (r.startDate && r.completedAt) {
        const start = new Date(r.startDate).getTime();
        const end = new Date(r.completedAt).getTime();
        if (!Number.isNaN(start) && !Number.isNaN(end) && end > start) {
          durations.push(end - start);
        }
      }
    }
    if (!durations.length) return 0;
    return durations.reduce((a, b) => a + b, 0) / durations.length;
  }, [runs]);

  const topSlowRuns = useMemo(() => {
    const withDur = runs
      .map((r) => {
        if (!r.startDate || !r.completedAt) return null;
        const start = new Date(r.startDate).getTime();
        const end = new Date(r.completedAt).getTime();
        if (Number.isNaN(start) || Number.isNaN(end) || end <= start) return null;
        return { run: r, durationMs: end - start };
      })
      .filter(Boolean) as { run: Run; durationMs: number }[];
    withDur.sort((a, b) => b.durationMs - a.durationMs);
    return withDur.slice(0, 10);
  }, [runs]);

  const llmSummary: Record<string, LlmSummary> = useMemo(() => {
    const acc: Record<string, LlmSummary> = {};
    for (const r of runs) {
      const key = r.llmProvider || "unknown";
      if (!acc[key]) {
        acc[key] = { runs: 0, completed: 0, failed: 0, aborted: 0, totalDurationMs: 0 };
      }
      const s = acc[key];
      s.runs++;
      if (r.status === "completed" || r.status === "completed_with_review") s.completed++;
      if (r.status === "failed") s.failed++;
      if (r.status === "aborted") s.aborted++;

      if (r.startDate && r.completedAt) {
        const start = new Date(r.startDate).getTime();
        const end = new Date(r.completedAt).getTime();
        if (!Number.isNaN(start) && !Number.isNaN(end) && end > start) {
          s.totalDurationMs += end - start;
        }
      }
    }
    return acc;
  }, [runs]);

  const llmEntries = useMemo(
    () =>
      Object.entries(llmSummary).sort(
        (a, b) => b[1].runs - a[1].runs
      ),
    [llmSummary]
  );

  const formatMs = (ms: number) => {
    if (!ms) return "—";
    if (ms >= 3600_000) return `${(ms / 3600_000).toFixed(1)} h`;
    if (ms >= 60_000) return `${(ms / 60_000).toFixed(1)} m`;
    if (ms >= 1000) return `${(ms / 1000).toFixed(1)} s`;
    return `${ms} ms`;
  };

  const avgDurationLabel =
    avgDurationMs > 0
      ? formatMs(avgDurationMs)
      : "—";

  return (
    <div className="h-full bg-background">
      <div className="border-b border-border bg-card px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Reports &amp; Analytics</h1>
            <p className="text-sm text-muted-foreground mt-1">
              High-level summary of runs and LLM usage.
            </p>
          </div>
        </div>
      </div>

      <div className="p-6 space-y-6">
        {error && (
          <Card>
            <CardHeader>
              <CardTitle>Error loading analytics</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-destructive">{error}</p>
            </CardContent>
          </Card>
        )}

        <div className="grid gap-6 md:grid-cols-3">
          <Card>
            <CardHeader>
              <CardTitle>Total Runs</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{statusSummary.total}</div>
              <p className="text-sm text-muted-foreground mt-1">All runs in system</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Completion Rate</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">
                {statusSummary.total > 0
                  ? `${Math.round((statusSummary.completed / statusSummary.total) * 100)}%`
                  : "—"}
              </div>
              <p className="text-sm text-muted-foreground mt-1">
                {statusSummary.completed} completed / {statusSummary.total} total
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Avg. Run Duration</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{avgDurationLabel}</div>
              <p className="text-sm text-muted-foreground mt-1">
                Calculated from runs with a completion time.
              </p>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>LLM Usage by Run</CardTitle>
          </CardHeader>
          <CardContent>
            {llmEntries.length === 0 ? (
              <p className="text-sm text-muted-foreground">No runs found.</p>
            ) : (
              <div className="rounded-md border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>LLM (provider/model)</TableHead>
                      <TableHead>Runs</TableHead>
                      <TableHead>Completed</TableHead>
                      <TableHead>Failed</TableHead>
                      <TableHead>Aborted</TableHead>
                      <TableHead>Avg. Duration</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {llmEntries.map(([provider, stats]) => {
                      const avg =
                        stats.runs > 0 && stats.totalDurationMs > 0
                          ? stats.totalDurationMs / stats.runs
                          : 0;
                      return (
                        <TableRow key={provider}>
                          <TableCell className="font-medium">{getLlmLabel(provider)}</TableCell>
                          <TableCell>{stats.runs}</TableCell>
                          <TableCell>
                            <Badge variant="success" className="text-xs">
                              {stats.completed}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            <Badge variant="destructive" className="text-xs">
                              {stats.failed}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            <Badge variant="destructive" className="text-xs">
                              {stats.aborted}
                            </Badge>
                          </TableCell>
                          <TableCell>{formatMs(avg)}</TableCell>
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Top 10 Slowest Runs</CardTitle>
          </CardHeader>
          <CardContent>
            {topSlowRuns.length === 0 ? (
              <p className="text-sm text-muted-foreground">No completed runs with duration yet.</p>
            ) : (
              <div className="rounded-md border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Run</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>LLM</TableHead>
                      <TableHead>Time spent</TableHead>
                      <TableHead>PDFs</TableHead>
                      <TableHead>Extracted</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {topSlowRuns.map(({ run, durationMs }) => (
                      <TableRow key={run.id}>
                        <TableCell className="max-w-xs">
                          <div className="font-medium truncate">{run.name}</div>
                          <div className="text-xs text-muted-foreground truncate">ID: {run.id}</div>
                        </TableCell>
                        <TableCell>
                          <Badge variant={run.status === "completed" ? "success" : run.status === "failed" || run.status === "aborted" ? "destructive" : "secondary"}>
                            {run.status}
                          </Badge>
                        </TableCell>
                        <TableCell>{getLlmLabel(run.llmProvider)}</TableCell>
                        <TableCell>{formatMs(durationMs)}</TableCell>
                        <TableCell>{run.sourcesCount}</TableCell>
                        <TableCell>{run.dataEntriesCount}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
