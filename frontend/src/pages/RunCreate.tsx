import { useState, useRef, DragEvent, useEffect } from "react";
import JSZip from "jszip";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useNavigate, Link } from "react-router-dom";
import { RunsAPI } from "@/features/runs/api";
import { ConfigAPI } from "@/features/config/api";
import { toast } from "sonner";
import { Upload, FileArchive, Archive, Table as TableIcon, X, Play, Loader2, Search, Globe, Link as LinkIcon, CheckCircle2, RefreshCw } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { PromptFileUpload } from "@/components/ui/prompt-file-upload";
import { LLMSelect } from "@/components/run/LLMSelect";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";

// Fallback LLM list if API is unavailable. Backend exposes full list via GET /config/llm-models.
const LLM_MODELS_FALLBACK: Record<string, { value: string; label: string }[]> = {
  openai: [
    { value: "gpt-5.6-sol", label: "GPT-5.6 Sol" },
    { value: "gpt-5.6-terra", label: "GPT-5.6 Terra" },
    { value: "gpt-5.6-luna", label: "GPT-5.6 Luna" },
  ],
  gemini: [
    { value: "gemini-3.1-pro-preview", label: "Gemini 3.1 Pro Preview" },
    { value: "gemini-3.7-flash", label: "Gemini 3.7 Flash" },
    { value: "gemini-3.1-flash-lite", label: "Gemini 3.1 Flash-Lite" },
  ],
  anthropic: [{ value: "claude-3-5-sonnet-20241022", label: "Claude 3.5 Sonnet" }],
  deepseek: [{ value: "deepseek-chat", label: "DeepSeek Chat" }],
};

type LlmModelsByProvider = Record<string, { value: string; label: string }[]>;

function groupLlmModels(list: { value: string; label: string; provider: string }[]): LlmModelsByProvider {
  const grouped: LlmModelsByProvider = { openai: [], gemini: [], anthropic: [], deepseek: [] };
  list.forEach((model) => {
    const provider = model.provider || "gemini";
    if (!grouped[provider]) grouped[provider] = [];
    grouped[provider].push({ value: model.value, label: model.label });
  });
  return grouped;
}

interface LlmModelPickerProps {
  id: string;
  label?: string;
  value: string;
  onChange: (value: string) => void;
  modelsByProvider: LlmModelsByProvider;
  refreshing: boolean;
  refreshStatus: string;
  onRefresh: () => void;
}

function LlmModelPicker({
  id,
  label,
  value,
  onChange,
  modelsByProvider,
  refreshing,
  refreshStatus,
  onRefresh,
}: LlmModelPickerProps) {
  return (
    <div className="space-y-2">
      <LLMSelect
        id={id}
        label={label}
        value={value}
        onChange={onChange}
        modelsByProvider={modelsByProvider}
        hint="The dropdown uses the live provider catalog after refresh. Every selected model is preflight-checked before Datalab."
      />
      <div className="flex flex-wrap items-center gap-2">
        <Button type="button" variant="outline" size="sm" onClick={onRefresh} disabled={refreshing}>
          {refreshing ? <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="mr-2 h-3.5 w-3.5" />}
          Refresh latest models
        </Button>
        {refreshStatus && <span className="text-xs text-muted-foreground">{refreshStatus}</span>}
      </div>
    </div>
  );
}

interface FileDropZoneProps {
  accept: string;
  label: string;
  description: string;
  icon: React.ReactNode;
  file: File | null;
  onFileSelect: (file: File | null) => void;
}

function FileDropZone({ accept, label, description, icon, file, onFileSelect }: FileDropZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragOver(false);
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      onFileSelect(droppedFile);
    }
  };

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  return (
    <div
      className={`relative border-2 border-dashed rounded-xl p-6 text-center transition-all cursor-pointer
        ${isDragOver ? "border-primary bg-primary/5" : "border-muted-foreground/25 hover:border-primary/50"}
        ${file ? "bg-primary/5 border-primary/50" : ""}`}
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onClick={() => inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        onChange={(e) => onFileSelect(e.target.files?.[0] || null)}
      />

      {file ? (
        <div className="flex items-center justify-center gap-3">
          {icon}
          <div className="text-left">
            <p className="font-medium text-foreground">{file.name}</p>
            <p className="text-sm text-muted-foreground">
              {(file.size / 1024 / 1024).toFixed(2)} MB
            </p>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="ml-2"
            onClick={(e) => {
              e.stopPropagation();
              onFileSelect(null);
            }}
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
      ) : (
        <>
          <div className="flex justify-center mb-3">
            {icon}
          </div>
          <p className="font-medium text-foreground">{label}</p>
          <p className="text-sm text-muted-foreground mt-1">{description}</p>
        </>
      )}
    </div>
  );
}

export default function RunCreate() {
  const navigate = useNavigate();
  const [creating, setCreating] = useState(false);
  const [starting, setStarting] = useState(false);
  const [sourceType, setSourceType] = useState<"pdf" | "search" | "links">("pdf");

  const [name, setName] = useState("");
  const [llmProvider, setLlmProvider] = useState("gpt-5.6-terra");
  const [llmModelsByProvider, setLlmModelsByProvider] = useState<Record<string, { value: string; label: string }[]>>(LLM_MODELS_FALLBACK);
  const [refreshingModels, setRefreshingModels] = useState(false);
  const [modelCatalogStatus, setModelCatalogStatus] = useState("");
  const [appVersion, setAppVersion] = useState("");
  const [pdfsZip, setPdfsZip] = useState<File | null>(null);
  const [excelSchema, setExcelSchema] = useState<File | null>(null);
  const [enableRowCounting, setEnableRowCounting] = useState(true);
  const [canonicalInputFields, setCanonicalInputFields] = useState("");
  const [canonicalTargetFields, setCanonicalTargetFields] = useState("");
  
  // Cache control flags
  const [cacheFlags, setCacheFlags] = useState({
    surya_read: true,
    surya_write: true,
    llm_read: true,
    llm_write: true,
    schema_read: true,
    schema_write: true,
    validation_read: true,
    validation_write: true,
  });
  
  // Prompt files (replaces textarea)
  const [extractionPromptFile, setExtractionPromptFile] = useState<File | null>(null);
  const [validationPromptFile, setValidationPromptFile] = useState<File | null>(null);
  const [validationMaxRetries, setValidationMaxRetries] = useState(0);
  /** When ZIP is selected, list of PDF filenames inside it. Used to show per-PDF expected row count inputs. */
  const [pdfNamesFromZip, setPdfNamesFromZip] = useState<string[] | null>(null);
  /** Optional expected row count per PDF (only entries with a number are sent). */
  const [expectedRowsByFile, setExpectedRowsByFile] = useState<Record<string, number | "">>({});
  
  // Chunking settings (null = use global config)
  const [enableChunkedExtraction, setEnableChunkedExtraction] = useState<boolean | null>(null);
  const [chunkSize, setChunkSize] = useState<number | null>(null);
  
  // Deep Research (search) mode state
  const [searchQueryFile, setSearchQueryFile] = useState<File | null>(null);
  const [searchExcelSchema, setSearchExcelSchema] = useState<File | null>(null);
  
  // Manual Links mode state
  const [linksText, setLinksText] = useState("");
  const [linksExcelSchema, setLinksExcelSchema] = useState<File | null>(null);

  // Fetch available LLM models from backend (user configures API keys in Config tab)
  useEffect(() => {
    ConfigAPI.health()
      .then((health) => setAppVersion(health.version))
      .catch(() => { /* version remains hidden if backend health is unavailable */ });
    ConfigAPI.llmModels()
      .then((list) => {
        setLlmModelsByProvider(groupLlmModels(list));
      })
      .catch(() => { /* keep fallback */ });
  }, []);

  const refreshLlmModels = async () => {
    setRefreshingModels(true);
    try {
      const result = await ConfigAPI.refreshLlmModels();
      if (!result.models.length) throw new Error("No models were returned");
      setLlmModelsByProvider(groupLlmModels(result.models));

      const available = new Set(result.models.map((model) => model.value));
      const preferred = result.models.find((model) => model.value === "gpt-5.6-terra")?.value ?? result.models[0].value;
      setLlmProvider((current) => available.has(current) ? current : preferred);

      const live = result.liveProviders.length ? `Live: ${result.liveProviders.join(", ")}` : "Live: none";
      const fallback = result.fallbackProviders.length ? `Fallback: ${result.fallbackProviders.join(", ")}` : "Fallback: none";
      setModelCatalogStatus(`${live}. ${fallback}. Checked ${new Date(result.refreshedAt).toLocaleString()}.`);

      if (result.warnings.length) {
        toast.warning(`Model catalog updated with ${result.warnings.length} provider warning(s)`);
      } else if (result.liveProviders.length) {
        toast.success(`Updated models from ${result.liveProviders.length} live provider catalog(s)`);
      } else {
        toast.info("No provider keys were available; curated models remain active");
      }
    } catch (err: any) {
      toast.error("Failed to refresh model catalog: " + (err?.message || String(err)));
    } finally {
      setRefreshingModels(false);
    }
  };

  // When PDF ZIP is selected, read it and list PDF filenames for optional expected-row-count inputs
  useEffect(() => {
    if (!pdfsZip) {
      setPdfNamesFromZip(null);
      setExpectedRowsByFile({});
      return;
    }
    let cancelled = false;
    JSZip.loadAsync(pdfsZip)
      .then((zip) => {
        if (cancelled) return;
        const names: string[] = [];
        zip.forEach((_path, entry) => {
          if (!entry.dir && entry.name.toLowerCase().endsWith(".pdf")) {
            const base = entry.name.includes("/") ? entry.name.split("/").pop()! : entry.name;
            if (base && !names.includes(base)) names.push(base);
          }
        });
        names.sort();
        setPdfNamesFromZip(names);
        setExpectedRowsByFile((prev) => {
          const next: Record<string, number | ""> = {};
          names.forEach((n) => { next[n] = prev[n] ?? ""; });
          return next;
        });
      })
      .catch(() => {
        if (!cancelled) setPdfNamesFromZip(null);
      });
    return () => { cancelled = true; };
  }, [pdfsZip]);

  const onSubmitPdf = async (e: React.FormEvent, autoStart: boolean = false) => {
    e.preventDefault();

    if (!pdfsZip) {
      toast.error("Please upload a ZIP file containing PDF documents");
      return;
    }

    if (!excelSchema) {
      toast.error("Please upload an Excel schema file");
      return;
    }

    setCreating(true);
    try {
      const run = await RunsAPI.create({
        pdfsZip,
        excelSchema,
        name: name || "Untitled Run",
        llmProvider,
        extractionPrompt: extractionPromptFile || undefined,
        validationPrompt: validationPromptFile || undefined,
        validationEnabled: !!validationPromptFile,
        validationMaxRetries,
        enableRowCounting,
        canonicalInputFields,
        canonicalTargetFields,
        cacheFlags,
        enableChunkedExtraction: enableChunkedExtraction ?? undefined,
        chunkSize: chunkSize ?? undefined,
        expectedRowCounts: (() => {
          const counts: Record<string, number> = {};
          Object.entries(expectedRowsByFile).forEach(([file, val]) => {
            const n = typeof val === "number" ? val : parseInt(String(val), 10);
            if (Number.isInteger(n) && n >= 1) counts[file] = n;
          });
          if (Object.keys(counts).length === 0) return undefined;
          return new File([JSON.stringify(counts)], "expected_row_counts.json", { type: "application/json" });
        })(),
      });

      toast.success(`Run created: ${run.name} (${run.sourcesCount} sources)`);

      if (autoStart) {
        setStarting(true);
        try {
          await RunsAPI.start(run.id);
          toast.success("Extraction started!");
        } catch (err: any) {
          toast.error("Failed to start extraction: " + (err?.message || String(err)));
        }
        setStarting(false);
      }

      navigate(`/runs/${run.id}`);
    } catch (err: any) {
      toast.error("Failed to create run: " + (err?.message || String(err)));
    } finally {
      setCreating(false);
    }
  };

  const onSubmitSearch = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!searchQueryFile) {
      toast.error("Please upload a search query file");
      return;
    }

    if (!searchExcelSchema) {
      toast.error("Please upload an Excel schema file");
      return;
    }

    setCreating(true);
    try {
      const queryText = await searchQueryFile.text();
      const run = await RunsAPI.createFromSearch({
        name: name || "Deep Research Run",
        query: queryText,
        excelSchema: searchExcelSchema,
        llmProvider,
        extractionPrompt: extractionPromptFile || undefined,
        validationPrompt: validationPromptFile || undefined,
        validationEnabled: !!validationPromptFile,
        validationMaxRetries,
      });

      toast.success(`Deep Research started: ${run.name}`);
      navigate(`/runs/${run.id}`);
    } catch (err: any) {
      toast.error("Failed to create run: " + (err?.message || String(err)));
    } finally {
      setCreating(false);
    }
  };

  const onSubmitLinks = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!linksText.trim()) {
      toast.error("Please enter at least one URL");
      return;
    }

    if (!linksExcelSchema) {
      toast.error("Please upload an Excel schema file");
      return;
    }

    setCreating(true);
    try {
      const run = await RunsAPI.createFromLinks({
        name: name || "Manual Links Run",
        links: linksText,
        excelSchema: linksExcelSchema,
        llmProvider,
        extractionPrompt: extractionPromptFile || undefined,
        validationPrompt: validationPromptFile || undefined,
        validationEnabled: !!validationPromptFile,
        validationMaxRetries,
      });

      toast.success(`Manual Links run created: ${run.name} (${run.sourcesCount} sources)`);
      navigate(`/runs/${run.id}`);
    } catch (err: any) {
      toast.error("Failed to create run: " + (err?.message || String(err)));
    } finally {
      setCreating(false);
    }
  };

  const isPdfValid = pdfsZip && excelSchema;
  const isSearchValid = searchQueryFile && searchExcelSchema;
  const isLinksValid = linksText.trim().length > 0 && linksExcelSchema;

  // Stepper: derive from current state so it updates when files/name change
  const filesDone = sourceType === "pdf"
    ? !!(pdfsZip && excelSchema)
    : sourceType === "search"
      ? !!(searchQueryFile && searchExcelSchema)
      : !!(linksText.trim() && linksExcelSchema);
  const nameDone = !!name.trim();
  const currentStep = !filesDone ? 2 : !nameDone ? 3 : 5;
  const steps: { step: number; label: string }[] = [
    { step: 1, label: "Choose source" },
    { step: 2, label: "Upload files" },
    { step: 3, label: "Name & model" },
    { step: 4, label: "Prompts" },
    { step: 5, label: "Create run" },
  ];

  return (
    <div className="min-h-full bg-background p-4 md:p-6">
      <Breadcrumb className="mb-4">
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link to="/runs">Runs</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>New run</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>
      <Card className="mx-auto w-full max-w-7xl">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Upload className="h-5 w-5" />
            Create New Extraction Run
            {appVersion && <span className="rounded bg-muted px-2 py-0.5 text-xs font-medium text-muted-foreground">{appVersion}</span>}
          </CardTitle>
          <CardDescription>
            Choose a source for your extraction: upload PDFs or search the web using AI.
          </CardDescription>
          {/* Step-by-step guide: updates when files or name change */}
          <div
            key={`stepper-${filesDone}-${nameDone}-${sourceType}`}
            className="flex flex-wrap items-center gap-2 sm:gap-0 pt-4 border-b border-border pb-6"
          >
            {steps.map(({ step, label }, index) => {
              const isComplete = step === 1 || (step === 2 && filesDone) || (step === 3 && nameDone) || step === 4;
              const isActive = step === currentStep;
              return (
                <div key={step} className="flex items-center">
                  <div className={`flex items-center gap-1.5 sm:gap-2 ${isActive ? "text-primary" : isComplete ? "text-muted-foreground" : "text-muted-foreground/70"}`}>
                    <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold border-2 ${isActive ? "border-primary bg-primary text-primary-foreground" : isComplete ? "border-muted-foreground bg-muted" : "border-muted-foreground/50 bg-muted/50"}`}>
                      {isComplete && step < 5 ? <CheckCircle2 className="h-4 w-4" /> : step}
                    </span>
                    <span className={`text-xs font-medium hidden sm:inline ${isActive ? "text-primary" : ""}`}>{label}</span>
                  </div>
                  {index < steps.length - 1 && <span className="mx-1 sm:mx-2 w-4 sm:w-8 h-px bg-border shrink-0" aria-hidden />}
                </div>
              );
            })}
          </div>
        </CardHeader>
        <CardContent>
          <Tabs value={sourceType} onValueChange={(v) => setSourceType(v as "pdf" | "search" | "links")} className="space-y-6">
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="pdf" className="flex items-center gap-2">
                <FileArchive className="h-4 w-4" />
                PDF Upload
              </TabsTrigger>
              <TabsTrigger value="search" className="flex items-center gap-2">
                <Globe className="h-4 w-4" />
                Web Search (AI)
              </TabsTrigger>
              <TabsTrigger value="links" className="flex items-center gap-2">
                <LinkIcon className="h-4 w-4" />
                Manual Links
              </TabsTrigger>
            </TabsList>

            {/* PDF Upload Mode */}
            <TabsContent value="pdf">
              <form onSubmit={(e) => onSubmitPdf(e, false)} className="space-y-6">
                {/* File Upload Section */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>PDF Documents (ZIP)</Label>
                    <FileDropZone
                      accept=".zip"
                      label="Drop ZIP file here"
                      description="Contains PDF files to extract"
                      icon={<Archive className="h-10 w-10 text-primary/70" />}
                      file={pdfsZip}
                      onFileSelect={setPdfsZip}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label>Excel Schema</Label>
                    <FileDropZone
                      accept=".xlsx,.xls"
                      label="Drop Excel file here"
                      description="Defines extraction columns"
                      icon={<TableIcon className="h-10 w-10 text-green-500/70" />}
                      file={excelSchema}
                      onFileSelect={setExcelSchema}
                    />
                  </div>
                </div>

                {/* PDFs in this run + optional expected row count (shown as soon as ZIP is read) */}
                {pdfNamesFromZip && pdfNamesFromZip.length > 0 && (
                  <div className="space-y-3 rounded-lg border border-border bg-card p-4 shadow-sm">
                    <div>
                      <h3 className="text-sm font-semibold text-foreground">PDFs in this run</h3>
                      <p className="text-xs text-muted-foreground mt-1">
                        All {pdfNamesFromZip.length} PDF(s) from your ZIP are listed below. Optionally set an expected row count for any file (used when Row Counting is enabled); leave blank to let the LLM guess.
                      </p>
                    </div>
                    <div className="rounded-md border bg-muted/30">
                      <ScrollArea className="h-64 w-full">
                        <Table>
                          <TableHeader>
                            <TableRow className="bg-muted/50 hover:bg-muted/50">
                              <TableHead className="w-[60%] font-semibold">PDF name</TableHead>
                              <TableHead className="w-[40%] font-semibold">Expected row count</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {pdfNamesFromZip.map((filename) => (
                              <TableRow key={filename}>
                                <TableCell className="font-medium text-foreground">{filename}</TableCell>
                                <TableCell>
                                  <Input
                                    type="number"
                                    min={1}
                                    placeholder="Optional"
                                    className="h-8 w-32"
                                    value={(() => {
                                      const x = expectedRowsByFile[filename];
                                      if (x === "" || typeof x !== "number" || !Number.isInteger(x) || x < 1) return "";
                                      return x;
                                    })()}
                                    onChange={(e) => {
                                      const v = e.target.value.trim();
                                      if (v === "") {
                                        setExpectedRowsByFile((prev) => ({ ...prev, [filename]: "" }));
                                        return;
                                      }
                                      const n = parseInt(v, 10);
                                      setExpectedRowsByFile((prev) => ({ ...prev, [filename]: !Number.isNaN(n) && n >= 1 ? n : "" }));
                                    }}
                                  />
                                </TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </ScrollArea>
                      <p className="text-xs text-muted-foreground px-3 py-2 border-t bg-muted/20">
                        Showing all {pdfNamesFromZip.length} PDFs. Scroll to see more. Filled values are used when Row Counting is on; blank rows use the LLM.
                      </p>
                    </div>
                  </div>
                )}

                {/* Run Configuration */}
                <div className="space-y-4 pt-2">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="name">Run Name</Label>
                      <Input
                        id="name"
                        placeholder="My Extraction Run"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                      />
                    </div>

                    <div className="space-y-2">
                      <LlmModelPicker
                        id="llm"
                        value={llmProvider}
                        onChange={setLlmProvider}
                        modelsByProvider={llmModelsByProvider}
                        refreshing={refreshingModels}
                        refreshStatus={modelCatalogStatus}
                        onRefresh={refreshLlmModels}
                      />
                    </div>
                  </div>

                  {/* Prompt Files Section - always visible */}
                  <div className="space-y-4">
                    <p className="text-sm font-semibold">Prompts & Validation</p>
                    <div className="rounded-lg border bg-muted/30 p-4 space-y-3 text-sm text-muted-foreground">
                      <p className="font-semibold text-foreground">What to include</p>
                      <p>These prompts are for your own domain: describe your table structure, how to count or identify rows, and the rules each column must satisfy.</p>
                      <div>
                        <span className="font-semibold text-foreground">Extraction prompt</span>: Drives row counting (when enabled) and the main extraction instructions. Describe: what each row in your table represents; how to identify and count rows from the PDFs; any formatting or units (e.g. dates, numbers); and what to extract into each schema column.
                      </div>
                      <div>
                        <span className="font-semibold text-foreground">Validation prompt</span>: Defines what to expect in each column and all constraints. Include: column name, allowed values or formats, ranges, required vs optional, and rules (e.g. “must be a number”, “one of: A, B, C”). The system uses this to accept or flag extracted rows.
                      </div>
                    </div>
                    <PromptFileUpload
                      label="Extraction Prompt"
                      description="Instructions for row counting and what data to extract (.txt file)"
                      value={extractionPromptFile}
                      onChange={setExtractionPromptFile}
                    />

                    <PromptFileUpload
                      label="Validation Prompt"
                      description="Per-column expectations and constraints for validation (.txt file)"
                      value={validationPromptFile}
                      onChange={setValidationPromptFile}
                    />

                    {validationPromptFile && (
                      <div className="space-y-2">
                        <Label htmlFor="maxRetries">Max Validation Retries</Label>
                        <select
                          id="maxRetries"
                          className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                          value={validationMaxRetries}
                          onChange={(e) => setValidationMaxRetries(Number(e.target.value))}
                        >
                          <option value="0">0 retries</option>
                          <option value="1">1 retry</option>
                          <option value="2">2 retries</option>
                          <option value="3">3 retries</option>
                          <option value="5">5 retries</option>
                          <option value="10">10 retries</option>
                        </select>
                      </div>
                    )}
                  </div>

                  {/* Row Counting Toggle */}
                  <div className="space-y-3 rounded-lg border p-4">
                    <div>
                      <Label className="text-base">Scientific row roles</Label>
                      <p className="text-sm text-muted-foreground">
                        Optional comma-separated locked-schema fields. Inputs define row identity;
                        targets are preserved when they differ and are checked for completeness.
                      </p>
                    </div>
                    <div className="grid gap-3 md:grid-cols-2">
                      <div className="space-y-2">
                        <Label htmlFor="canonicalInputFields">Canonical input fields</Label>
                        <Input
                          id="canonicalInputFields"
                          placeholder="e.g. Zone, Rf, Rb, w/b, T, t"
                          value={canonicalInputFields}
                          onChange={(e) => setCanonicalInputFields(e.target.value)}
                        />
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="canonicalTargetFields">Target/output fields</Label>
                        <Input
                          id="canonicalTargetFields"
                          placeholder="e.g. Cs, D"
                          value={canonicalTargetFields}
                          onChange={(e) => setCanonicalTargetFields(e.target.value)}
                        />
                      </div>
                    </div>
                  </div>

                  {/* Row Counting Toggle */}
                  <div className="flex items-center justify-between rounded-lg border p-4">
                    <div className="space-y-0.5">
                      <Label htmlFor="rowCounting" className="text-base">Enable Row Counting</Label>
                      <p className="text-sm text-muted-foreground">
                        Pre-analyze PDFs to count expected rows before extraction. Improves accuracy but takes longer.
                      </p>
                    </div>
                    <label className="relative inline-flex items-center cursor-pointer">
                      <input
                        type="checkbox"
                        id="rowCounting"
                        className="sr-only peer"
                        checked={enableRowCounting}
                        onChange={(e) => setEnableRowCounting(e.target.checked)}
                      />
                      <div className="w-11 h-6 bg-muted peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-ring rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary"></div>
                    </label>
                  </div>

                  {/* Chunked Extraction Settings */}
                  <div className="space-y-3 rounded-lg border p-4">
                    <div className="flex items-center justify-between">
                      <div className="space-y-0.5">
                        <Label className="text-base">Chunked Extraction</Label>
                        <p className="text-sm text-muted-foreground">
                          Split large extractions into smaller batches to avoid token limits.
                        </p>
                      </div>
                      <select
                        className="h-9 rounded-md border border-input bg-transparent px-3 py-1 text-sm"
                        value={enableChunkedExtraction === null ? "default" : enableChunkedExtraction ? "true" : "false"}
                        onChange={(e) => {
                          const val = e.target.value;
                          setEnableChunkedExtraction(val === "default" ? null : val === "true");
                        }}
                      >
                        <option value="default">Use Global Config</option>
                        <option value="true">Enabled</option>
                        <option value="false">Disabled</option>
                      </select>
                    </div>
                    <div className="flex items-center justify-between pt-2 border-t">
                      <div className="space-y-0.5">
                        <Label className="text-sm">Rows per Chunk</Label>
                        <p className="text-xs text-muted-foreground">
                          0 = auto-calculate based on schema fields
                        </p>
                      </div>
                      <input
                        type="number"
                        min="0"
                        max="100"
                        className="h-9 w-24 rounded-md border border-input bg-transparent px-3 py-1 text-sm"
                        placeholder="Auto"
                        value={chunkSize ?? ""}
                        onChange={(e) => setChunkSize(e.target.value === "" ? null : Number(e.target.value))}
                      />
                    </div>
                  </div>

                  {/* Cache Control */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="space-y-0.5">
                        <Label className="text-base">Cache Control</Label>
                        <p className="text-sm text-muted-foreground">
                          Control read/write caching per API class for debugging or fresh runs.
                        </p>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3 p-3 rounded-lg border bg-muted/20">
                      {[
                        { key: "surya", label: "PDF Conversion" },
                        { key: "llm", label: "LLM Extraction" },
                        { key: "schema", label: "Schema Inference" },
                        { key: "validation", label: "Validation" },
                      ].map(({ key, label }) => (
                        <div key={key} className="space-y-2">
                          <span className="text-xs font-medium">{label}</span>
                          <div className="flex gap-2">
                            <label className="flex items-center gap-1 text-xs cursor-pointer">
                              <input
                                type="checkbox"
                                className="h-3 w-3"
                                checked={cacheFlags[`${key}_read` as keyof typeof cacheFlags]}
                                onChange={(e) => setCacheFlags(prev => ({ ...prev, [`${key}_read`]: e.target.checked }))}
                              />
                              Read
                            </label>
                            <label className="flex items-center gap-1 text-xs cursor-pointer">
                              <input
                                type="checkbox"
                                className="h-3 w-3"
                                checked={cacheFlags[`${key}_write` as keyof typeof cacheFlags]}
                                onChange={(e) => setCacheFlags(prev => ({ ...prev, [`${key}_write`]: e.target.checked }))}
                              />
                              Write
                            </label>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex justify-end gap-3 pt-4 border-t">
                  <Button type="button" variant="outline" onClick={() => navigate(-1)}>
                    Cancel
                  </Button>
                  <Button type="submit" variant="secondary" disabled={!isPdfValid || creating}>
                    {creating ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Creating...
                      </>
                    ) : (
                      "Create Run"
                    )}
                  </Button>
                  <Button
                    type="button"
                    disabled={!isPdfValid || creating || starting}
                    onClick={(e) => onSubmitPdf(e as any, true)}
                  >
                    {starting ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Starting...
                      </>
                    ) : (
                      <>
                        <Play className="mr-2 h-4 w-4" />
                        Create & Start
                      </>
                    )}
                  </Button>
                </div>
              </form>
            </TabsContent>

            {/* Web Search Mode */}
            <TabsContent value="search">
              <form onSubmit={onSubmitSearch} className="space-y-6">
                <div className="space-y-4">
                  <div className="rounded-lg border p-4 bg-muted/30">
                    <div className="flex items-start gap-3">
                      <Search className="h-5 w-5 text-primary mt-0.5" />
                      <div>
                        <h4 className="font-medium">AI-Powered Web Search</h4>
                        <p className="text-sm text-muted-foreground mt-1">
                          Enter a research query and Gemini will search the web, find relevant sources, 
                          and the Chrome extension will crawl the content for extraction.
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label>Search Query (.txt file)</Label>
                    <p className="text-xs text-muted-foreground">
                      This is your <span className="font-medium">deep search prompt</span>: in a .txt file, describe what you want to find (topic, key phrases, inclusion/exclusion rules, years, document types). The system will use it to drive the web search.
                    </p>
                    <PromptFileUpload
                      label="Search Query"
                      description="Deep search prompt as plain text"
                      value={searchQueryFile}
                      onChange={setSearchQueryFile}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label>Excel Schema (Required)</Label>
                    <FileDropZone
                      accept=".xlsx,.xls"
                      label="Drop Excel file here"
                      description="Defines extraction columns"
                      icon={<TableIcon className="h-10 w-10 text-green-500/70" />}
                      file={searchExcelSchema}
                      onFileSelect={setSearchExcelSchema}
                    />
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="searchName">Run Name</Label>
                      <Input
                        id="searchName"
                        placeholder="Deep Research Run"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                      />
                    </div>

                    <div className="space-y-2">
                      <LlmModelPicker
                        id="searchLlm"
                        label="LLM Model (for extraction)"
                        value={llmProvider}
                        onChange={setLlmProvider}
                        modelsByProvider={llmModelsByProvider}
                        refreshing={refreshingModels}
                        refreshStatus={modelCatalogStatus}
                        onRefresh={refreshLlmModels}
                      />
                    </div>
                  </div>

                  {/* Prompt Files Section - always visible */}
                  <div className="space-y-4">
                    <p className="text-sm font-semibold">Prompts & Validation</p>
                    <div className="rounded-lg border bg-muted/30 p-4 space-y-3 text-sm text-muted-foreground">
                      <p className="font-semibold text-foreground">What to include</p>
                      <p>These prompts are for your own domain: describe your table structure, how to count or identify rows, and the rules each column must satisfy.</p>
                      <div>
                        <span className="font-semibold text-foreground">Extraction prompt</span>: Drives row counting (when enabled) and the main extraction instructions. Describe: what each row in your table represents; how to identify and count rows from the PDFs; any formatting or units (e.g. dates, numbers); and what to extract into each schema column.
                      </div>
                      <div>
                        <span className="font-semibold text-foreground">Validation prompt</span>: Defines what to expect in each column and all constraints. Include: column name, allowed values or formats, ranges, required vs optional, and rules (e.g. “must be a number”, “one of: A, B, C”). The system uses this to accept or flag extracted rows.
                      </div>
                    </div>
                    <PromptFileUpload
                      label="Extraction Prompt"
                      description="Instructions for row counting and what data to extract (.txt file)"
                      value={extractionPromptFile}
                      onChange={setExtractionPromptFile}
                    />

                    <PromptFileUpload
                      label="Validation Prompt"
                      description="Per-column expectations and constraints for validation (.txt file)"
                      value={validationPromptFile}
                      onChange={setValidationPromptFile}
                    />

                    {validationPromptFile && (
                      <div className="space-y-2">
                        <Label htmlFor="maxRetriesSearch">Max Validation Retries</Label>
                        <select
                          id="maxRetriesSearch"
                          className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                          value={validationMaxRetries}
                          onChange={(e) => setValidationMaxRetries(Number(e.target.value))}
                        >
                          <option value="1">1 retry</option>
                          <option value="2">2 retries</option>
                          <option value="3">3 retries</option>
                          <option value="5">5 retries</option>
                          <option value="10">10 retries</option>
                        </select>
                      </div>
                    )}
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex justify-end gap-3 pt-4 border-t">
                  <Button type="button" variant="outline" onClick={() => navigate(-1)}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={!isSearchValid || creating}>
                    {creating ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Searching...
                      </>
                    ) : (
                      <>
                        <Search className="mr-2 h-4 w-4" />
                        Start Deep Research
                      </>
                    )}
                  </Button>
                </div>
              </form>
            </TabsContent>

            {/* Manual Links Mode */}
            <TabsContent value="links">
              <form onSubmit={onSubmitLinks} className="space-y-6">
                <div className="space-y-4">
                  <div className="rounded-lg border p-4 bg-muted/30">
                    <div className="flex items-start gap-3">
                      <LinkIcon className="h-5 w-5 text-primary mt-0.5" />
                      <div>
                        <h4 className="font-medium">Manual URL Input</h4>
                        <p className="text-sm text-muted-foreground mt-1">
                          Paste URLs (one per line) and the Chrome extension will crawl the content for extraction.
                          Supports both HTML pages and PDF links.
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="linksText">URLs (one per line)</Label>
                    <Textarea
                      id="linksText"
                      rows={6}
                      placeholder="https://example.com/source1&#10;https://example.com/source2&#10;https://example.com/paper.pdf"
                      value={linksText}
                      onChange={(e) => setLinksText(e.target.value)}
                      className="font-mono text-sm"
                    />
                    <p className="text-xs text-muted-foreground">
                      {linksText.split('\n').filter(l => l.trim()).length} URL(s) entered
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label>Excel Schema (Required)</Label>
                    <FileDropZone
                      accept=".xlsx,.xls"
                      label="Drop Excel file here"
                      description="Defines extraction columns"
                      icon={<TableIcon className="h-10 w-10 text-green-500/70" />}
                      file={linksExcelSchema}
                      onFileSelect={setLinksExcelSchema}
                    />
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="linksName">Run Name</Label>
                      <Input
                        id="linksName"
                        placeholder="Manual Links Run"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                      />
                    </div>

                    <div className="space-y-2">
                      <LlmModelPicker
                        id="linksLlm"
                        label="LLM Model (for extraction)"
                        value={llmProvider}
                        onChange={setLlmProvider}
                        modelsByProvider={llmModelsByProvider}
                        refreshing={refreshingModels}
                        refreshStatus={modelCatalogStatus}
                        onRefresh={refreshLlmModels}
                      />
                    </div>
                  </div>

                  {/* Prompt Files Section - always visible */}
                  <div className="space-y-4">
                    <p className="text-sm font-semibold">Prompts & Validation</p>
                    <div className="rounded-lg border bg-muted/30 p-4 space-y-3 text-sm text-muted-foreground">
                      <p className="font-semibold text-foreground">What to include</p>
                      <p>These prompts are for your own domain: describe your table structure, how to count or identify rows, and the rules each column must satisfy.</p>
                      <div>
                        <span className="font-semibold text-foreground">Extraction prompt</span>: Drives row counting (when enabled) and the main extraction instructions. Describe: what each row in your table represents; how to identify and count rows from the PDFs; any formatting or units (e.g. dates, numbers); and what to extract into each schema column.
                      </div>
                      <div>
                        <span className="font-semibold text-foreground">Validation prompt</span>: Defines what to expect in each column and all constraints. Include: column name, allowed values or formats, ranges, required vs optional, and rules (e.g. “must be a number”, “one of: A, B, C”). The system uses this to accept or flag extracted rows.
                      </div>
                    </div>
                    <PromptFileUpload
                      label="Extraction Prompt"
                      description="Instructions for row counting and what data to extract (.txt file)"
                      value={extractionPromptFile}
                      onChange={setExtractionPromptFile}
                    />

                    <PromptFileUpload
                      label="Validation Prompt"
                      description="Per-column expectations and constraints for validation (.txt file)"
                      value={validationPromptFile}
                      onChange={setValidationPromptFile}
                    />

                    {validationPromptFile && (
                      <div className="space-y-2">
                        <Label htmlFor="maxRetriesLinks">Max Validation Retries</Label>
                        <select
                          id="maxRetriesLinks"
                          className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                          value={validationMaxRetries}
                          onChange={(e) => setValidationMaxRetries(Number(e.target.value))}
                        >
                          <option value="1">1 retry</option>
                          <option value="2">2 retries</option>
                          <option value="3">3 retries</option>
                          <option value="5">5 retries</option>
                          <option value="10">10 retries</option>
                        </select>
                      </div>
                    )}
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex justify-end gap-3 pt-4 border-t">
                  <Button type="button" variant="outline" onClick={() => navigate(-1)}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={!isLinksValid || creating}>
                    {creating ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Creating...
                      </>
                    ) : (
                      <>
                        <LinkIcon className="mr-2 h-4 w-4" />
                        Create & Crawl
                      </>
                    )}
                  </Button>
                </div>
              </form>
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>
    </div>
  );
}
