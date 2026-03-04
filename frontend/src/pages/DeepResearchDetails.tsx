import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { toast } from "@/hooks/use-toast";
import {
  ArrowLeft,
  RefreshCw,
  Copy,
  Clock,
  Activity,
  FileText,
  Terminal,
  Link,
  ExternalLink,
  RotateCcw,
  Trash2,
  Loader2,
  Search,
  CheckCircle,
  AlertCircle,
  Timer,
} from "lucide-react";
import { useAppDispatch, useAppSelector } from "@/hooks/store";
import {
  fetchDeepResearchRun,
  fetchExtractedLinks,
  fetchDeepResearchReport,
  fetchDeepResearchLogs,
  retryDeepResearchRun,
  reextractDeepResearchLinks,
  deleteDeepResearchRun,
  clearCurrentRun,
} from "@/features/deepResearch/deepResearchSlice";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";

export default function DeepResearchDetails() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const dispatch = useAppDispatch();
  const { currentRun, extractedLinks, report, logs, loading, error } = useAppSelector(
    (s) => s.deepResearch
  );
  const [activeTab, setActiveTab] = useState("overview");
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);

  useEffect(() => {
    if (id) {
      dispatch(fetchDeepResearchRun(id));
      dispatch(fetchExtractedLinks(id)).catch(() => {});
      dispatch(fetchDeepResearchLogs(id)).catch(() => {});
    }
    return () => {
      dispatch(clearCurrentRun());
    };
  }, [dispatch, id]);

  useEffect(() => {
    if (currentRun?.status === "completed" && activeTab === "report") {
      dispatch(fetchDeepResearchReport(id!)).catch(() => {});
    }
  }, [dispatch, id, currentRun?.status, activeTab]);

  useEffect(() => {
    if (!autoRefresh || !id) return;
    if (currentRun?.status === "completed" || currentRun?.status === "failed") {
      setAutoRefresh(false);
      return;
    }
    const interval = setInterval(() => {
      dispatch(fetchDeepResearchRun(id));
      dispatch(fetchDeepResearchLogs(id)).catch(() => {});
    }, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh, id, currentRun?.status, dispatch]);

  useEffect(() => {
    if (currentRun?.status === "pending" || currentRun?.status === "running") {
      setAutoRefresh(true);
    }
  }, [currentRun?.status]);

  useEffect(() => {
    if (error) {
      toast({ title: "Error", description: error, variant: "destructive" });
    }
  }, [error]);

  const handleRefresh = () => {
    if (id) {
      dispatch(fetchDeepResearchRun(id));
      dispatch(fetchExtractedLinks(id)).catch(() => {});
      dispatch(fetchDeepResearchLogs(id)).catch(() => {});
      if (currentRun?.status === "completed") {
        dispatch(fetchDeepResearchReport(id)).catch(() => {});
      }
    }
  };

  const handleRetry = async () => {
    if (!id) return;
    try {
      const result = await dispatch(retryDeepResearchRun(id)).unwrap();
      toast({ title: "Retry Started", description: `New research run created: ${result.name}` });
      navigate(`/deep-research/${result.id}`);
    } catch (err: any) {
      toast({
        title: "Retry Failed",
        description: err?.message || String(err),
        variant: "destructive",
      });
    }
  };

  const handleReextractLinks = async () => {
    if (!id) return;
    try {
      const result = await dispatch(reextractDeepResearchLinks(id)).unwrap();
      toast({ 
        title: "Links Re-extracted", 
        description: `Extracted ${result.extractedLinksCount} links, created ${result.crawlJobsCreated} crawl jobs` 
      });
      dispatch(fetchExtractedLinks(id));
    } catch (err: any) {
      toast({
        title: "Re-extraction Failed",
        description: err?.message || String(err),
        variant: "destructive",
      });
    }
  };

  const handleDelete = async () => {
    if (!id) return;
    setDeleteOpen(true);
  };

  const confirmDelete = async () => {
    if (!id) return;
    setDeleteOpen(false);
    try {
      await dispatch(deleteDeepResearchRun(id)).unwrap();
      toast({ title: "Deleted", description: "Research run deleted" });
      navigate("/deep-research");
    } catch (err: any) {
      toast({
        title: "Delete Failed",
        description: err?.message || String(err),
        variant: "destructive",
      });
    }
  };

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    toast({ title: `${label} copied to clipboard` });
  };

  const getStatusBadge = (status: string) => {
    const config: Record<string, { variant: "default" | "secondary" | "destructive" | "outline"; icon: React.ReactNode }> = {
      pending: { variant: "secondary", icon: <Clock className="h-3 w-3 mr-1" /> },
      running: { variant: "default", icon: <Activity className="h-3 w-3 mr-1 animate-pulse" /> },
      completed: { variant: "outline", icon: <CheckCircle className="h-3 w-3 mr-1 text-green-500" /> },
      failed: { variant: "destructive", icon: <AlertCircle className="h-3 w-3 mr-1" /> },
      timeout: { variant: "destructive", icon: <Timer className="h-3 w-3 mr-1" /> },
    };
    const { variant, icon } = config[status] || config.pending;
    return (
      <Badge variant={variant} className="flex items-center">
        {icon}
        {status}
      </Badge>
    );
  };

  const getDuration = () => {
    if (!currentRun?.createdAt) return null;
    const start = new Date(currentRun.createdAt).getTime();
    const end = currentRun.completedAt
      ? new Date(currentRun.completedAt).getTime()
      : Date.now();
    const seconds = Math.floor((end - start) / 1000);
    if (seconds < 60) return `${seconds}s`;
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    if (minutes < 60) return `${minutes}m ${remainingSeconds}s`;
    const hours = Math.floor(minutes / 60);
    const remainingMinutes = minutes % 60;
    return `${hours}h ${remainingMinutes}m`;
  };

  if (!currentRun && loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (!currentRun) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-4">
        <AlertCircle className="h-12 w-12 text-muted-foreground" />
        <p className="text-muted-foreground">Research run not found</p>
        <Button variant="outline" onClick={() => navigate("/deep-research")}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Deep Research
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => navigate("/deep-research")}>
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold">{currentRun.name}</h1>
              {getStatusBadge(currentRun.status)}
              {autoRefresh && (
                <Badge variant="outline" className="text-xs">
                  <Activity className="h-3 w-3 mr-1 animate-pulse" />
                  Auto-refresh
                </Badge>
              )}
            </div>
            <p className="text-sm text-muted-foreground mt-1">
              ID: {currentRun.id}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={handleRefresh} disabled={loading}>
            <RefreshCw className={`h-4 w-4 mr-2 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          {currentRun.status === "completed" && (
            <Button variant="outline" size="sm" onClick={handleReextractLinks} disabled={loading}>
              <Link className="h-4 w-4 mr-2" />
              Re-extract Links
            </Button>
          )}
          <Button variant="outline" size="sm" onClick={handleRetry} disabled={loading}>
            <RotateCcw className="h-4 w-4 mr-2" />
            Retry
          </Button>
          <Button variant="destructive" size="sm" onClick={handleDelete} disabled={loading}>
            <Trash2 className="h-4 w-4 mr-2" />
            Delete
          </Button>
        </div>
      </div>

      {/* Error Banner */}
      {currentRun.error && (
        <div className="p-4 bg-destructive/10 text-destructive rounded-lg border border-destructive/20">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-5 w-5" />
            <strong>Error:</strong>
          </div>
          <p className="mt-1">{currentRun.error}</p>
        </div>
      )}

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="overview" className="flex items-center gap-2">
            <Search className="h-4 w-4" />
            Overview
          </TabsTrigger>
          <TabsTrigger value="links" className="flex items-center gap-2">
            <Link className="h-4 w-4" />
            Links ({extractedLinks.length})
          </TabsTrigger>
          <TabsTrigger value="report" className="flex items-center gap-2" disabled={currentRun.status !== "completed"}>
            <FileText className="h-4 w-4" />
            Report
          </TabsTrigger>
          <TabsTrigger value="logs" className="flex items-center gap-2">
            <Terminal className="h-4 w-4" />
            Logs
          </TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Query / Prompt</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="relative">
                  <ScrollArea className="h-[200px] rounded-md border p-4 bg-muted/30">
                    <pre className="text-sm whitespace-pre-wrap font-mono">{currentRun.query}</pre>
                  </ScrollArea>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="absolute top-2 right-2"
                    onClick={() => copyToClipboard(currentRun.query, "Query")}
                  >
                    <Copy className="h-4 w-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Details</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Status</span>
                  {getStatusBadge(currentRun.status)}
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Created</span>
                  <span>{new Date(currentRun.createdAt).toLocaleString()}</span>
                </div>
                {currentRun.startedAt && (
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Started</span>
                    <span>{new Date(currentRun.startedAt).toLocaleString()}</span>
                  </div>
                )}
                {currentRun.completedAt && (
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Completed</span>
                    <span>{new Date(currentRun.completedAt).toLocaleString()}</span>
                  </div>
                )}
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Duration</span>
                  <span className="font-mono">{getDuration()}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Links Found</span>
                  <span className="font-mono">{extractedLinks.length}</span>
                </div>
                {currentRun.interactionId && (
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Interaction ID</span>
                    <span className="font-mono text-xs truncate max-w-[200px]" title={currentRun.interactionId}>
                      {currentRun.interactionId}
                    </span>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Links Tab */}
        <TabsContent value="links">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <Link className="h-4 w-4" />
                  Extracted Links ({extractedLinks.length})
                </span>
                {extractedLinks.length > 0 && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      const text = extractedLinks.map((l) => l.url).join("\n");
                      copyToClipboard(text, "All links");
                    }}
                  >
                    <Copy className="h-4 w-4 mr-2" />
                    Copy All
                  </Button>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {extractedLinks.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  {currentRun.status === "completed"
                    ? "No links were extracted from this research"
                    : "Links will appear here once the research completes"}
                </div>
              ) : (
                <ScrollArea className="h-[500px]">
                  <div className="space-y-2">
                    {extractedLinks.map((link, i) => (
                      <div
                        key={i}
                        className="flex items-center justify-between p-3 rounded-lg border bg-card hover:bg-muted/50 transition-colors"
                      >
                        <div className="flex-1 min-w-0 mr-4">
                          <a
                            href={link.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-sm text-blue-500 hover:underline flex items-center gap-1"
                          >
                            <ExternalLink className="h-3 w-3 flex-shrink-0" />
                            <span className="truncate">{link.title || link.url}</span>
                          </a>
                          {link.title && (
                            <p className="text-xs text-muted-foreground truncate mt-1">
                              {link.url}
                            </p>
                          )}
                        </div>
                        {link.relevanceScore && (
                          <Badge variant="outline" className="text-xs">
                            {link.relevanceScore}%
                          </Badge>
                        )}
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Report Tab */}
        <TabsContent value="report">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <FileText className="h-4 w-4" />
                  Research Report
                </span>
                {report && (
                  <Button variant="ghost" size="sm" onClick={() => copyToClipboard(report, "Report")}>
                    <Copy className="h-4 w-4 mr-2" />
                    Copy
                  </Button>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {!report ? (
                <div className="text-center py-8 text-muted-foreground">
                  {currentRun.status === "completed"
                    ? "Loading report..."
                    : "Report will be available once the research completes"}
                </div>
              ) : (
                <ScrollArea className="h-[600px] rounded-md border p-4 bg-muted/30">
                  <pre className="text-sm whitespace-pre-wrap">{report}</pre>
                </ScrollArea>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Logs Tab */}
        <TabsContent value="logs">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <Terminal className="h-4 w-4" />
                  Polling Logs
                </span>
                {logs && (
                  <Button variant="ghost" size="sm" onClick={() => copyToClipboard(logs, "Logs")}>
                    <Copy className="h-4 w-4 mr-2" />
                    Copy
                  </Button>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {!logs ? (
                <div className="text-center py-8 text-muted-foreground">
                  No logs available yet
                </div>
              ) : (
                <ScrollArea className="h-[500px] rounded-md border bg-black p-4">
                  <pre className="text-xs text-green-400 font-mono whitespace-pre-wrap">{logs}</pre>
                </ScrollArea>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      <AlertDialog open={deleteOpen} onOpenChange={setDeleteOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete research run</AlertDialogTitle>
            <AlertDialogDescription>
              Delete this research run? This cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={confirmDelete} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
