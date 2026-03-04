import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from "@/components/ui/table"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import {
  Search,
  Plus,
  Eye,
  Trash2,
  RefreshCw,
  Loader2,
} from "lucide-react"
import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { useAppDispatch, useAppSelector } from "@/hooks/store"
import {
  fetchDeepResearchRuns,
  createDeepResearchRun,
  deleteDeepResearchRun,
} from "@/features/deepResearch/deepResearchSlice"
import { toast } from "@/hooks/use-toast"
import { Label } from "@/components/ui/label"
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

export default function DeepResearch() {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const { runs, loading, error } = useAppSelector((s) => s.deepResearch)
  
  const [createDialogOpen, setCreateDialogOpen] = useState(false)
  const [newResearch, setNewResearch] = useState({ name: '', query: '' })
  const [deleteId, setDeleteId] = useState<string | null>(null)

  useEffect(() => {
    dispatch(fetchDeepResearchRuns({}))
  }, [dispatch])

  useEffect(() => {
    if (error) {
      toast({ title: "Error", description: error, variant: "destructive" })
    }
  }, [error])

  const handleCreate = async () => {
    if (!newResearch.name.trim() || !newResearch.query.trim()) {
      toast({ title: "Validation Error", description: "Name and query are required", variant: "destructive" })
      return
    }
    try {
      await dispatch(createDeepResearchRun(newResearch)).unwrap()
      toast({ title: "Success", description: "Deep Research started" })
      setCreateDialogOpen(false)
      setNewResearch({ name: '', query: '' })
    } catch (err: any) {
      toast({ title: "Failed to create", description: err?.message || String(err), variant: "destructive" })
    }
  }

  const handleDelete = async (id: string) => {
    setDeleteId(id)
  }

  const confirmDelete = async () => {
    if (!deleteId) return
    try {
      await dispatch(deleteDeepResearchRun(deleteId)).unwrap()
      toast({ title: "Deleted", description: "Research run deleted" })
      setDeleteId(null)
    } catch (err: any) {
      toast({ title: "Failed to delete", description: err?.message || String(err), variant: "destructive" })
    }
  }

  const handleViewDetails = (id: string) => {
    navigate(`/deep-research/${id}`)
  }

  const getStatusBadge = (status: string) => {
    const variants: Record<string, "default" | "secondary" | "destructive" | "outline"> = {
      pending: "secondary",
      running: "default",
      completed: "outline",
      failed: "destructive",
      timeout: "destructive",
    }
    return <Badge variant={variants[status] || "secondary"}>{status}</Badge>
  }

  return (
    <div className="h-full bg-background">
      {/* Page header - matches Runs layout */}
      <div className="border-b border-border bg-card px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Deep Research</h1>
            <p className="text-sm text-muted-foreground mt-1">
              Extract links for manual research work
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" onClick={() => dispatch(fetchDeepResearchRuns({}))}>
              <RefreshCw className="mr-2 h-4 w-4" />
              Refresh
            </Button>
            <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
              <DialogTrigger asChild>
                <Button>
                  <Plus className="mr-2 h-4 w-4" />
                  New Research
                </Button>
              </DialogTrigger>
              <DialogContent className="sm:max-w-[525px]">
                <DialogHeader>
                  <DialogTitle>Start Deep Research</DialogTitle>
                  <DialogDescription>
                    Enter a research query. Gemini will search and compile a comprehensive report.
                  </DialogDescription>
                </DialogHeader>
                <div className="grid gap-4 py-4">
                  <div className="grid gap-2">
                    <Label htmlFor="name">Research Name</Label>
                    <Input
                      id="name"
                      placeholder="e.g., Machine Learning in Healthcare"
                      value={newResearch.name}
                      onChange={(e) => setNewResearch({ ...newResearch, name: e.target.value })}
                    />
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="query">Research Query</Label>
                    <Textarea
                      id="query"
                      placeholder="e.g., Find recent papers on applying machine learning to medical diagnosis, focusing on deep learning approaches published after 2022"
                      rows={4}
                      value={newResearch.query}
                      onChange={(e) => setNewResearch({ ...newResearch, query: e.target.value })}
                    />
                  </div>
                </div>
                <DialogFooter>
                  <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>Cancel</Button>
                  <Button onClick={handleCreate} disabled={loading}>
                    {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                    Start Research
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </div>
        </div>
      </div>

      {/* Main content */}
      <div className="p-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Search className="h-5 w-5" />
              Research Runs
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading && runs.length === 0 ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
              </div>
            ) : runs.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                No research runs yet. Click "New Research" to start.
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Query</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {runs.map((run) => (
                    <TableRow key={run.id}>
                      <TableCell className="font-medium">{run.name}</TableCell>
                      <TableCell>{getStatusBadge(run.status)}</TableCell>
                      <TableCell className="max-w-[300px] truncate">{run.query}</TableCell>
                      <TableCell>{new Date(run.createdAt).toLocaleString()}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleViewDetails(run.id)}
                            title="View Details"
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleDelete(run.id)}
                            title="Delete"
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>

      <AlertDialog open={!!deleteId} onOpenChange={(open) => !open && setDeleteId(null)}>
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
  )
}
