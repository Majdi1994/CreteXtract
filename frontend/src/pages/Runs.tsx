import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from "@/components/ui/table"
import {
  Play,
  Pause,
  Square,
  Download,
  Eye,
  RotateCcw,
  FastForward,
  Search,
  Filter,
  Plus,
  FileArchive,
  Globe,
  Activity,
  CheckCircle,
  AlertCircle,
  Clock,
  Upload,
  Trash2
} from "lucide-react"
import { useEffect, useState, useRef } from "react"
import { useAppDispatch, useAppSelector } from "@/hooks/store"
import { fetchRuns, pauseRun, resumeRun, stopRun, exportRun, setPage, setPageSize, setQuery, setSort, setAll } from "@/features/runs/runsSlice"
import { useNavigate, useSearchParams } from "react-router-dom"
import { toast } from "@/hooks/use-toast"
import { RunsAPI } from "@/features/runs/api"
import { formatCreatedAt, formatRunDuration } from "@/lib/datetime"
import { normalizeRetryName } from "@/lib/utils"
import { getLlmLabel } from "@/lib/llmLabels"
import { Switch } from "@/components/ui/switch"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"

// Map backend LLM identifiers (provider or model id) to readable labels — use getLlmLabel() from @/lib/llmLabels

type Run = {
  id: string
  name: string
  sourceType?: "pdf" | "links" | "deep_research"
  status: "waiting" | "running" | "completed" | "completed_with_review" | "failed" | "paused" | "aborted" | "searching" | "researching" | "crawling"
  startDate: string
  completedAt?: string | null
  sourcesCount: number
  dataEntriesCount: number
  llmProvider: string
  searchMethods: string[]
  searchQueries: string[]
  deepResearchQuery?: string
}

export default function Runs() {
  const [selectedRuns, setSelectedRuns] = useState<string[]>([])
  const [statusFilter, setStatusFilter] = useState<string | undefined>(undefined)
  const [deleteRunId, setDeleteRunId] = useState<string | null>(null)
  const [deleteRunName, setDeleteRunName] = useState<string | undefined>(undefined)
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false)
  const [importing, setImporting] = useState(false)
  const importInputRef = useRef<HTMLInputElement>(null)
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { items: runs, loading, page, pageSize, total, q, sort, all } = useAppSelector((s) => s.runs)

  // Sync search query from URL (e.g. from top bar search)
  useEffect(() => {
    dispatch(setQuery(searchParams.get("q") ?? ""))
  }, [searchParams, dispatch])

  useEffect(() => {
    dispatch(fetchRuns({})).unwrap().catch((err) => {
      toast({ title: "Failed to load runs", description: err?.message || String(err), variant: "destructive" })
    })
  }, [dispatch])

  // Reload on query/page changes
  useEffect(() => {
    dispatch(fetchRuns({ page, pageSize, q, sort, all }))
  }, [dispatch, page, pageSize, q, sort, all])

  const filteredRuns = statusFilter ? runs.filter((r) => r.status === statusFilter) : runs

  const toggleSort = (field: string) => {
    const current = sort || "";
    const [curField, curDir] = current.split(":");
    if (curField === field) {
      const nextDir = (curDir || "desc").toLowerCase() === "desc" ? "asc" : "desc";
      dispatch(setSort(`${field}:${nextDir}`));
      return;
    }
    dispatch(setSort(`${field}:desc`));
  }

  const getStatusVariant = (status: Run["status"]) => {
    switch (status) {
      case "running": return "info"
      case "completed": return "success"
      case "completed_with_review": return "warning"
      case "paused": return "warning"
      case "failed": return "destructive"
      case "aborted": return "destructive"
      case "waiting": return "secondary"
      case "searching": return "info"
      case "researching": return "info"
      case "crawling": return "warning"
      default: return "secondary"
    }
  }

  const getStatusIcon = (status: Run["status"]) => {
    switch (status) {
      case "running": return <Activity className="h-3 w-3 animate-pulse" />
      case "completed": return <CheckCircle className="h-3 w-3" />
      case "completed_with_review": return <AlertCircle className="h-3 w-3" />
      case "paused": return <Pause className="h-3 w-3" />
      case "failed": return <AlertCircle className="h-3 w-3" />
      case "aborted": return <AlertCircle className="h-3 w-3" />
      case "waiting": return <Clock className="h-3 w-3" />
      case "searching": return <Search className="h-3 w-3 animate-pulse" />
      case "researching": return <Globe className="h-3 w-3 animate-pulse" />
      case "crawling": return <Download className="h-3 w-3 animate-pulse" />
      default: return <Clock className="h-3 w-3" />
    }
  }

  const getSourceTypeLabel = (sourceType?: string) => {
    switch (sourceType) {
      case "deep_research": return { label: "Web Search", icon: Globe }
      case "links": return { label: "Links", icon: Globe }
      case "pdf":
      default: return { label: "PDF", icon: FileArchive }
    }
  }

  const onPause = async (id: string) => {
    try { await dispatch(pauseRun(id)).unwrap(); toast({ title: "Run paused" }) }
    catch (err: any) { toast({ title: "Pause failed", description: err?.message || String(err), variant: "destructive" }) }
  }
  const onResume = async (id: string) => {
    try { await dispatch(resumeRun(id)).unwrap(); toast({ title: "Run resumed" }) }
    catch (err: any) { toast({ title: "Resume failed", description: err?.message || String(err), variant: "destructive" }) }
  }
  const onStop = async (id: string) => {
    try { await dispatch(stopRun(id)).unwrap(); toast({ title: "Run stopped" }) }
    catch (err: any) { toast({ title: "Stop failed", description: err?.message || String(err), variant: "destructive" }) }
  }
  const onExport = async (id: string) => {
    try { const url = await dispatch(exportRun(id)).unwrap(); toast({ title: "Export ready", description: "Downloading..." }); window.open(url, "_blank") }
    catch (err: any) { toast({ title: "Export failed", description: err?.message || String(err), variant: "destructive" }) }
  }

  const onDelete = async (runId: string, runName?: string) => {
    setDeleteRunId(runId)
    setDeleteRunName(runName)
  }

  const confirmDeleteSingle = async () => {
    if (!deleteRunId) return
    try {
      await RunsAPI.delete(deleteRunId)
      toast({ title: "Run deleted" })
      dispatch(fetchRuns({ page, pageSize, q, sort, all }))
    } catch (err: any) {
      toast({ title: "Delete failed", description: err?.message || String(err), variant: "destructive" })
    } finally {
      setDeleteRunId(null)
      setDeleteRunName(undefined)
    }
  }

  const confirmBulkDelete = async () => {
    for (const runId of selectedRuns) {
      try { await RunsAPI.delete(runId) } catch (_) {}
    }
    toast({ title: "Runs deleted" })
    setSelectedRuns([])
    setBulkDeleteOpen(false)
    dispatch(fetchRuns({ page, pageSize, q, sort, all }))
  }

  const onStart = async (id: string) => {
    try {
      await RunsAPI.start(id);
      toast({ title: "Extraction started", description: "Processing PDFs..." });
      dispatch(fetchRuns({ page, pageSize, q, sort }));
    } catch (err: any) {
      toast({ title: "Start failed", description: err?.message || String(err), variant: "destructive" });
    }
  }

  const onContinue = async (id: string) => {
    try {
      await RunsAPI.start(id);
      toast({ title: "Extraction continued", description: "Re-starting from this run..." });
      dispatch(fetchRuns({ page, pageSize, q, sort }));
    } catch (err: any) {
      toast({ title: "Continue failed", description: err?.message || String(err), variant: "destructive" });
    }
  }

  const onRetry = async (id: string) => {
    try {
      const run = await RunsAPI.retry(id, true)
      toast({ title: "Run retried", description: `Created ${run.name}` })
      dispatch(fetchRuns({ page, pageSize, q, sort }))
      navigate(`/runs/${run.id}`)
    } catch (err: any) {
      toast({ title: "Retry failed", description: err?.message || String(err), variant: "destructive" })
    }
  }

  const onImportZip = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    
    setImporting(true)
    try {
      const run = await RunsAPI.importZip(file)
      toast({ title: "Run imported", description: `Imported ${run.name}` })
      dispatch(fetchRuns({ page, pageSize, q, sort }))
      navigate(`/runs/${run.id}`)
    } catch (err: any) {
      toast({ title: "Import failed", description: err?.message || String(err), variant: "destructive" })
    } finally {
      setImporting(false)
      if (importInputRef.current) {
        importInputRef.current.value = ""
      }
    }
  }

  return (
    <div className="h-full bg-background">
      {/* Header */}
      <div className="border-b border-border bg-card px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Data Collection Runs</h1>
            <p className="text-sm text-muted-foreground mt-1">
              Manage and monitor your data collection runs
            </p>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="file"
              ref={importInputRef}
              accept=".zip"
              onChange={onImportZip}
              className="hidden"
            />
            <Button 
              variant="outline" 
              onClick={() => importInputRef.current?.click()}
              disabled={importing}
            >
              <Upload className="h-4 w-4 mr-2" />
              {importing ? "Importing..." : "Import Run"}
            </Button>
            <Button variant="success" onClick={() => navigate("/runs/create")}>
              <Plus className="h-4 w-4 mr-2" />
              Start New Run
            </Button>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="p-6">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Active Runs</CardTitle>
              <div className="flex items-center space-x-2">
                <div className="relative">
                  <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                  <Input
                    placeholder="Search runs..."
                    value={q}
                    onChange={(e) => dispatch(setQuery(e.target.value))}
                    className="w-[300px] pl-8"
                  />
                </div>
                <div className="flex items-center gap-2 px-2">
                  <Switch checked={!!all} onCheckedChange={(v) => dispatch(setAll(!!v))} />
                  <span className="text-sm text-muted-foreground">Show all runs</span>
                </div>
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button variant="outline" size="sm">
                      <Filter className="h-4 w-4 mr-2" />
                      Filter
                      {statusFilter && (
                        <span className="ml-1.5 rounded bg-primary/15 px-1.5 py-0.5 text-xs text-primary">
                          {statusFilter}
                        </span>
                      )}
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end" className="w-48">
                    <DropdownMenuItem onClick={() => setStatusFilter(undefined)}>
                      All statuses
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("running")}>Running</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("completed")}>Completed</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("failed")}>Failed</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("aborted")}>Aborted</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("waiting")}>Waiting</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("paused")}>Paused</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("searching")}>Searching</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("researching")}>Researching</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setStatusFilter("crawling")}>Crawling</DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="rounded-md border overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="w-[50px]">
                      <input type="checkbox" className="rounded" />
                    </TableHead>
                    <TableHead className="cursor-pointer select-none" onClick={() => toggleSort("name")}>Run Name</TableHead>
                    <TableHead>Source</TableHead>
                    <TableHead className="cursor-pointer select-none" onClick={() => toggleSort("status")}>Status</TableHead>
                    <TableHead className="cursor-pointer select-none" onClick={() => toggleSort("startDate")}>Created</TableHead>
                    <TableHead>Time spent</TableHead>
                    <TableHead className="cursor-pointer select-none" onClick={() => toggleSort("sourcesCount")}>PDFs</TableHead>
                    <TableHead className="cursor-pointer select-none" onClick={() => toggleSort("dataEntriesCount")}>Extracted</TableHead>
                    <TableHead className="cursor-pointer select-none" onClick={() => toggleSort("llmProvider")}>LLM</TableHead>
                    <TableHead className="text-center">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {loading ? (
                    <TableRow>
                      <TableCell colSpan={10} className="text-center text-sm text-muted-foreground">Loading runs...</TableCell>
                    </TableRow>
                  ) : runs.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={10} className="text-center text-sm text-muted-foreground">No runs found</TableCell>
                    </TableRow>
                  ) : filteredRuns.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={10} className="text-center text-sm text-muted-foreground">
                        No runs match the selected filter. Try another status or clear the filter.
                      </TableCell>
                    </TableRow>
                  ) : filteredRuns.map((run) => (
                    <TableRow key={run.id}>
                      <TableCell>
                        <input
                          type="checkbox"
                          className="rounded"
                          checked={selectedRuns.includes(run.id)}
                          onChange={(e) => {
                            if (e.target.checked) {
                              setSelectedRuns([...selectedRuns, run.id])
                            } else {
                              setSelectedRuns(selectedRuns.filter(id => id !== run.id))
                            }
                          }}
                        />
                      </TableCell>
                      <TableCell className="font-medium">
                        <div>
                          <div>{normalizeRetryName(run.name)}</div>
                          <div className="text-xs text-muted-foreground">ID: {run.id}</div>
                        </div>
                      </TableCell>
                      <TableCell>
                        {(() => {
                          const { label, icon: Icon } = getSourceTypeLabel((run as any).sourceType);
                          return (
                            <div className="flex items-center gap-1 text-xs text-muted-foreground">
                              <Icon className="h-3 w-3" />
                              {label}
                            </div>
                          );
                        })()}
                      </TableCell>
                      <TableCell>
                        <Badge variant={getStatusVariant(run.status)} className="flex items-center gap-1 w-fit">
                          {getStatusIcon(run.status)}
                          {run.status}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        {formatCreatedAt(run.startDate)}
                      </TableCell>
                      <TableCell className="text-muted-foreground tabular-nums">
                        {run.completedAt
                          ? formatRunDuration(run.startDate, run.completedAt)
                          : "—"}
                      </TableCell>
                      <TableCell>{Number(run.sourcesCount ?? 0).toLocaleString()}</TableCell>
                      <TableCell>{run.dataEntriesCount.toLocaleString()}</TableCell>
                      <TableCell>{getLlmLabel(run.llmProvider)}</TableCell>
                      <TableCell className="text-center">
                        <div className="inline-flex items-center justify-center space-x-1">
                          <Button variant="ghost" size="sm" onClick={() => navigate(`/runs/${run.id}`)}>
                            <Eye className="h-3 w-3" />
                          </Button>
                          <Button variant="ghost" size="sm" onClick={() => onRetry(run.id)} title="Retry (New Run)">
                            <RotateCcw className="h-3 w-3" />
                          </Button>
                          {run.status === "running" && (
                            <Button variant="ghost" size="sm" onClick={() => onPause(run.id)}>
                              <Pause className="h-3 w-3" />
                            </Button>
                          )}
                          {run.status === "paused" && (
                            <Button variant="ghost" size="sm" onClick={() => onResume(run.id)}>
                              <Play className="h-3 w-3" />
                            </Button>
                          )}
                          {run.status === "waiting" && (
                            <Button variant="ghost" size="sm" onClick={() => onStart(run.id)} title="Start Extraction">
                              <Play className="h-3 w-3" />
                            </Button>
                          )}
                          {(run.status === "aborted" || run.status === "failed") && (
                            <Button variant="ghost" size="sm" onClick={() => onContinue(run.id)} title="Continue (re-start extraction on this run)">
                              <FastForward className="h-3 w-3" />
                            </Button>
                          )}
                          {run.status !== "completed" && run.status !== "completed_with_review" && run.status !== "failed" && run.status !== "aborted" && (
                            <Button variant="ghost" size="sm" onClick={() => onStop(run.id)}>
                              <Square className="h-3 w-3" />
                            </Button>
                          )}
                          <Button variant="ghost" size="sm" onClick={() => onExport(run.id)}>
                            <Download className="h-3 w-3" />
                          </Button>
                          <Button variant="ghost" size="sm" onClick={() => onDelete(run.id, run.name)} title="Delete run">
                            <Trash2 className="h-3 w-3 text-muted-foreground hover:text-destructive" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>

            {/* Pagination */}
            <div className="flex items-center justify-between mt-4">
              <div className="text-sm text-muted-foreground">
                Page {page} of {Math.max(1, Math.ceil(total / (pageSize || 1)))} • {total.toLocaleString()} total
                {statusFilter && (
                  <span className="ml-1">
                    • {filteredRuns.length} {filteredRuns.length === 1 ? "match" : "matches"}
                  </span>
                )}
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => dispatch(setPage(Math.max(1, page - 1)))}
                  disabled={page <= 1 || loading}
                >
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => dispatch(setPage(page + 1))}
                  disabled={page >= Math.ceil(total / pageSize) || loading}
                >
                  Next
                </Button>
                <div className="flex items-center gap-1 text-sm">
                  <span>Rows:</span>
                  <select
                    className="h-8 rounded border px-2 bg-background"
                    value={pageSize}
                    onChange={(e) => dispatch(setPageSize(parseInt(e.target.value) || 10))}
                    disabled={loading}
                  >
                    {[10, 20, 50].map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {/* Bulk Actions */}
            {selectedRuns.length > 0 && (
              <div className="mt-4 p-3 bg-muted rounded-md">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">
                    {selectedRuns.length} run(s) selected
                  </span>
                  <div className="flex items-center space-x-2">
                    <Button variant="outline" size="sm" onClick={() => Promise.all(selectedRuns.map(onPause))}>
                      <Pause className="h-3 w-3 mr-1" />
                      Bulk Pause
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => Promise.all(selectedRuns.map(onStop))}>
                      <Square className="h-3 w-3 mr-1" />
                      Bulk Stop
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => selectedRuns.forEach(onExport)}>
                      <Download className="h-3 w-3 mr-1" />
                      Bulk Export
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-destructive hover:text-destructive"
                      onClick={() => setBulkDeleteOpen(true)}
                    >
                      <Trash2 className="h-3 w-3 mr-1" />
                      Delete Selected
                    </Button>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Delete single run confirmation */}
      <AlertDialog open={!!deleteRunId} onOpenChange={(open) => !open && setDeleteRunId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete run</AlertDialogTitle>
            <AlertDialogDescription>
              Delete run &quot;{deleteRunName || deleteRunId}&quot;? This cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={confirmDeleteSingle} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Bulk delete confirmation */}
      <AlertDialog open={bulkDeleteOpen} onOpenChange={setBulkDeleteOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete runs</AlertDialogTitle>
            <AlertDialogDescription>
              Delete {selectedRuns.length} run(s)? This cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={confirmBulkDelete} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
