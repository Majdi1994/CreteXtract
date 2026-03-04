import { StatusCard } from "@/components/dashboard/StatusCard"
import { EngineControls } from "@/components/dashboard/EngineControls"
import { LiveLogViewer } from "@/components/dashboard/LiveLogViewer"
import { StatusBreakdown } from "@/components/dashboard/StatusBreakdown"
import { RecentRuns } from "@/components/dashboard/RecentRuns"
import { WelcomeTeaser } from "@/components/dashboard/WelcomeTeaser"
import { 
  PlayCircle, 
  FileText, 
  Download, 
  TrendingUp,
  Clock,
  Play
} from "lucide-react"
import { useEffect } from "react"
import { useAppDispatch, useAppSelector } from "@/hooks/store"
import { fetchDashboard } from "@/features/dashboard/dashboardSlice"
import { Link } from "react-router-dom"
import { Button } from "@/components/ui/button"
import { useState, useCallback } from "react"
import { GripHorizontal } from "lucide-react"

export default function Dashboard() {
  const dispatch = useAppDispatch()
  const { counts, loading, error } = useAppSelector((s) => s.dashboard)
  const [liveLogHeight, setLiveLogHeight] = useState(720)
  const [isDragging, setIsDragging] = useState(false)
  const [dragStartY, setDragStartY] = useState(0)
  const [dragStartHeight, setDragStartHeight] = useState(720)

  const handleLiveLogResize = useCallback((e: MouseEvent) => {
    if (!isDragging) return
    const delta = e.clientY - dragStartY
    const min = 400
    const max = Math.max(800, window.innerHeight * 0.85)
    setLiveLogHeight(Math.min(max, Math.max(min, dragStartHeight + delta)))
  }, [isDragging, dragStartY, dragStartHeight])

  const startDrag = useCallback((e: React.MouseEvent) => {
    e.preventDefault()
    setIsDragging(true)
    setDragStartY(e.clientY)
    setDragStartHeight(liveLogHeight)
  }, [liveLogHeight])

  useEffect(() => {
    if (!isDragging) return
    const up = () => setIsDragging(false)
    window.addEventListener("mouseup", up)
    window.addEventListener("mousemove", handleLiveLogResize)
    return () => {
      window.removeEventListener("mouseup", up)
      window.removeEventListener("mousemove", handleLiveLogResize)
    }
  }, [isDragging, handleLiveLogResize])

  useEffect(() => {
    dispatch(fetchDashboard())
  }, [dispatch])

  if (loading) {
    return (
      <div className="min-h-full flex flex-col bg-muted/30">
        <div className="shrink-0 border-b border-border bg-card px-6 py-4">
          <div className="h-8 w-48 bg-muted animate-pulse rounded" />
          <div className="h-4 w-64 bg-muted animate-pulse rounded mt-2" />
        </div>
        <div className="flex-1 px-4 py-4 md:px-6 max-w-[1600px] w-full mx-auto">
          <div className="grid gap-3 grid-cols-2 lg:grid-cols-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-[150px] bg-muted/50 animate-pulse rounded-lg" />
            ))}
          </div>
          <div className="mt-6 h-64 bg-muted/50 animate-pulse rounded-lg" />
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-full flex flex-col bg-muted/30">
        <div className="shrink-0 border-b border-border bg-card px-6 py-4">
          <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
        </div>
        <div className="flex-1 px-4 py-4 md:px-6 max-w-[1600px] w-full mx-auto">
          <div className="rounded-lg border border-destructive/50 bg-destructive/10 p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <p className="text-destructive font-medium">Failed to load dashboard</p>
            <Button variant="outline" size="sm" onClick={() => dispatch(fetchDashboard())}>
              Retry
            </Button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-full flex flex-col bg-muted/30">
      {/* Header - same style as Runs page */}
      <div className="shrink-0 border-b border-border bg-card px-6 py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
            <p className="text-sm text-muted-foreground mt-1">
              Track runs, monitor extraction, and manage data collection.
            </p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <Link
              to="/exports"
              className="text-sm text-muted-foreground hover:text-foreground transition-colors hidden sm:inline"
            >
              Download
            </Link>
            <Link
              to="/reports"
              className="text-sm text-muted-foreground hover:text-foreground transition-colors hidden sm:inline"
            >
              Reports
            </Link>
            <span className="text-xs text-muted-foreground flex items-center gap-1.5">
              <Clock className="h-3.5 w-3.5" />
              {new Date().toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })}
            </span>
            <Button asChild size="sm" variant="success" className="shrink-0">
              <Link to="/runs/create">
                <Play className="h-4 w-4 mr-1.5" />
                Start new run
              </Link>
            </Button>
          </div>
        </div>
      </div>

      {/* Main Content - no overflow here so scrollbar stays on viewport right */}
      <div className="flex-1 flex flex-col min-h-0 px-4 py-4 md:px-6 gap-4 max-w-[1600px] w-full mx-auto">
        <WelcomeTeaser />

        {/* Getting started - card grid */}
        <section className="space-y-2">
          <h2 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
            Getting started
          </h2>
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="dashboard-card dashboard-card-tint-primary p-4 relative">
              <div className="flex items-start justify-between gap-2">
                <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                  <PlayCircle className="h-4 w-4 text-primary shrink-0" />
                  Start a new run
                </h3>
                <Link to="/runs/create" className="text-xs text-primary font-medium hover:underline shrink-0">View report</Link>
              </div>
              <p className="mt-1.5 text-xs text-muted-foreground">
                Go to Runs → Start New Run, choose PDF Upload or Web Search / Links, pick your ZIP + Excel schema, and select the LLM you trust.
              </p>
            </div>
            <div className="dashboard-card dashboard-card-tint-blue p-4 relative">
              <div className="flex items-start justify-between gap-2">
                <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                  <TrendingUp className="h-4 w-4 text-info shrink-0" />
                  Monitor & troubleshoot
                </h3>
                <Link to="/runs" className="text-xs text-primary font-medium hover:underline shrink-0">View report</Link>
              </div>
              <p className="mt-1.5 text-xs text-muted-foreground">
                Watch run status on this Dashboard and the Runs page. Open a run to see logs, validation, and API analytics if something fails.
              </p>
            </div>
            <div className="dashboard-card dashboard-card-tint-accent p-4 relative">
              <div className="flex items-start justify-between gap-2">
                <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
                  <Download className="h-4 w-4 text-accent shrink-0" />
                  Review results & reports
                </h3>
                <Link to="/exports" className="text-xs text-primary font-medium hover:underline shrink-0">View report</Link>
              </div>
              <p className="mt-1.5 text-xs text-muted-foreground">
                From Run Details export data or PDFs, then use the Exports and Reports tabs to download summaries and compare LLM performance.
              </p>
            </div>
          </div>
          <div className="dashboard-card dashboard-card-tint-muted p-4 flex items-start gap-3">
            <FileText className="h-5 w-5 text-primary mt-0.5 shrink-0" />
            <div className="min-w-0">
              <h3 className="text-sm font-semibold text-foreground">About this platform</h3>
              <p className="mt-1.5 text-xs text-muted-foreground">
                CreteXtract helps you turn unstructured PDFs and web pages into clean, tabular datasets using the LLM you trust.
                You stay in control of the schema, prompts, and validation rules, while the system automates crawling, extraction,
                and quality checks using your API keys configured in the Config tab.
              </p>
              <Link to="/about" className="text-xs text-primary font-medium hover:underline mt-2 inline-block">
                Story, mission, vision & contact →
              </Link>
            </div>
          </div>
        </section>

        {/* Overview */}
        <section className="space-y-3">
          <h2 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
            Overview
          </h2>
          <div className="grid gap-3 grid-cols-2 lg:grid-cols-4 lg:grid-rows-[150px]">
          <StatusCard
            title="Active Runs"
            value={counts.runsActive}
            icon={PlayCircle}
            variant="info"
            trend={{ value: 15, isPositive: true }}
          />
          <StatusCard
            title="Sources Processed"
            icon={FileText}
            value={counts.sourcesProcessed}
            description="Total sources crawled and processed"
            trend={{ value: 0, isPositive: true }}
            trendLabel="sources"
          />
          <StatusCard
            title="Export Files"
            value={counts.exportFiles}
            icon={Download}
            variant="default"
            trend={{ value: 8, isPositive: true }}
          />
          <RecentRuns />
        </div>

        {/* Engine Control - full width (same as Run Status Overview below) */}
        <div className="w-full">
          <EngineControls />
        </div>

        {/* Run Status Overview - full width (same as metric row) */}
        <div className="w-full">
          <StatusBreakdown />
        </div>
        </section>

        {/* Live activity - resizable height */}
        <section
          className="flex flex-col space-y-1.5 shrink-0"
          style={{ height: liveLogHeight }}
        >
          <div
            className="flex items-center gap-2 cursor-n-resize select-none group"
            onMouseDown={startDrag}
            title="Drag to resize"
          >
            <div className="flex items-center gap-1.5 text-muted-foreground group-hover:text-foreground">
              <GripHorizontal className="h-4 w-4" />
              <h2 className="text-xs font-semibold uppercase tracking-wider">
                Live activity
              </h2>
            </div>
            <span className="rounded-full bg-emerald-500/20 text-emerald-700 dark:text-emerald-400 text-[10px] font-medium px-2 py-0.5">
              Live
            </span>
          </div>
          <div className="flex-1 min-h-0 flex flex-col dashboard-card overflow-hidden h-full">
            <LiveLogViewer />
          </div>
        </section>
      </div>
    </div>
  )
}