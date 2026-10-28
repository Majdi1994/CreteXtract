// Simple API layer for Runs using centralized HTTP helper.
import { http, API_BASE_URL } from "@/lib/http";

export type Run = {
  id: string;
  name: string;
  sourceType?: "pdf" | "links" | "deep_research";
  status: "waiting" | "running" | "paused" | "completed" | "completed_with_review" | "failed" | "aborted" | "searching" | "researching" | "crawling";
  startDate: string;
  completedAt?: string | null;
  sourcesCount: number;
  dataEntriesCount: number;
  llmProvider: string;
  prompt?: string;
  pdfsDir?: string;
  excelPath?: string;
  outputDir?: string;
  searchMethods: string[];
  searchQueries: string[];
  links?: Array<{ url: string; title?: string }>;
  schemaFileId?: string;
  zipFileId?: string;
  enableRowCounting?: boolean;
  canonicalInputFields?: string;
  canonicalTargetFields?: string;
  deepResearchQuery?: string;
  deepResearchResult?: string;
  validationEnabled?: boolean;
  validationMaxRetries?: number;
  cacheFlags?: CacheFlags;
  extractionPromptFileId?: string;
  validationPromptFileId?: string;
  enableChunkedExtraction?: boolean;
  chunkSize?: number;
  qualitySummary?: {
    status?: string;
    review_required?: boolean;
    warning?: string;
    sources_requiring_review?: Array<{
      filename: string;
      status: string;
      quality_flags: string[];
    }>;
  };
};

export type FileInfo = {
  id: string;
  filename: string;
  originalName: string;
  mimeType: string;
  sizeBytes: number;
  fileType: string;
  runId?: string;
  createdAt: string;
};

export type Paged<T> = { items: T[]; total: number; page: number; pageSize: number };
export type RunsQuery = { page?: number; pageSize?: number; q?: string; sort?: string; all?: boolean };

export type LogEntry = {
  timestamp: string;
  source: string;
  level: string;
  message: string;
};

export type LogsResponse = {
  runId: string;
  content: string;
  lines: LogEntry[];
  total: number;
  message?: string;
};

export type EngineStatus = {
  runId: string;
  state: string;
  crashed?: boolean;
  crashCount?: number;
  crashes?: Array<{
    worker: string;
    file: string;
    content: string;
  }>;
  message?: string;
  [key: string]: any;
};

export type IPCMetadata = {
  runId: string;
  metadata: any;
};

export type EngineLogEntry = {
  timestamp: string;
  level: string;
  message: string;
  source: string;
};

export type EngineLogsResponse = {
  runId: string;
  stdout: string;
  stderr: string;
  extractionLog: string;
  entries: EngineLogEntry[];
  total: number;
};

export type RunProgress = {
  runId: string;
  processed: number;
  total: number;
  currentFile: string;
  status: string;
  entriesExtracted: number;
  percentComplete: number;
  updatedAt: string | null;
};

export type RunExtractedDataResponse = {
  exists: boolean;
  message?: string;
  data: any[];
  count: number;
  page?: number;
  pageSize?: number;
  fields?: string[];
};

export type RunInspectionResponse = {
  exists: boolean;
  rows: number;
  fields: string[];
  overall: { applicable: number; total: number; ratio: number };
  perField: Record<string, { applicable: number; total: number; ratio: number }>;
};

export type SchemaFieldDef = {
  name: string;
  type?: string;
  description?: string;
};

export type SchemaMapping = {
  title?: string;
  canonicalized?: boolean;
  schemaVersion?: string;
  fieldMapping?: Record<string, string>;
  fields?: string[];
  fieldDefs?: SchemaFieldDef[];
};

export type SchemaMappingResponse = {
  exists: boolean;
  mapping: SchemaMapping | null;
};

export type CacheFlags = {
  surya_read?: boolean;
  surya_write?: boolean;
  llm_read?: boolean;
  llm_write?: boolean;
  schema_read?: boolean;
  schema_write?: boolean;
  validation_read?: boolean;
  validation_write?: boolean;
};

export type CreateRunPayload = {
  pdfsZip: File;
  excelSchema: File;
  name?: string;
  llmProvider?: string;
  extractionPrompt?: File;
  validationPrompt?: File;
  validationEnabled?: boolean;
  validationMaxRetries?: number;
  enableRowCounting?: boolean;
  canonicalInputFields?: string;
  canonicalTargetFields?: string;
  cacheFlags?: CacheFlags;
  enableChunkedExtraction?: boolean;
  chunkSize?: number;
  /** Optional JSON file mapping source filename to expected row count (e.g. {"94.pdf": 24}). Skips LLM row counting when provided. */
  expectedRowCounts?: File;
};

export type ValidationRule = {
  ruleId: string;
  name: string;
  passed: boolean;  // Effective pass (warnings always pass)
  rawPassed: boolean;  // Original pass/fail for display
  severity: string;
  description?: string;
  columns?: string[];
  constraint?: string;
  details: Record<string, any>;
  affectedRows?: number[];
};

export type ValidationResult = {
  exists: boolean;
  message?: string;
  summary?: {
    overallPassRate: number;
    totalRows: number;
    acceptedRows: number | null;
    rejectedRows: number | null;
    totalRules: number;
    enabledRules: number;
  };
  rules?: ValidationRule[];
  generatedConfig?: Record<string, any>;
  rowFlags?: Array<Record<string, any>>;
  rowFlagsTotal?: number;
  validationPrompt?: string;
};

export type AIIssue = {
  study: string | null;
  issue: string;
  severity: string;
  affected_rows?: number | null;
};

export type CellScore = {
  row: number;
  column: string;
  value: string | null;
  score: number;
  penalties: string[];
  found_in_source: boolean | null;
  is_null: boolean;
  excluded_from_accuracy?: boolean;
  blank_reason?: string | null;
  grounding_status?: string | null;
};

export type ValidationScoresResponse = {
  exists: boolean;
  message?: string;
  table_score?: number;
  total_cells?: number;
  scored_cells?: number;
  coverage_score?: number;
  non_null_cells?: number;
  intentional_blank_cells?: number;
  missing_cells?: number;
  score_interpretation?: string;
  row_scores?: Record<string, number>;
  column_scores?: Record<string, number>;
  cell_scores?: CellScore[];
};

export type EnhancedValidationReport = {
  exists: boolean;
  message?: string;
  report?: {
    run_id: string;
    total_rows: number;
    total_columns: number;
    rule_validation_pass_rate: number;
    accepted_rows: number;
    rejected_rows: number;
    grounding_score: number;
    cells_found_in_source: number;
    cells_not_found: number;
    row_count_accuracy: number;
    sources_with_mismatch: number;
    avg_coverage: number;
    avg_outlier_rate: number;
    total_errors: number;
    error_breakdown: Record<string, number>;
    ai_quality_score: number;
    ai_summary: string;
    objective_grade?: string;
    objective_narrative?: string;
    table_score?: number;
    literal_match_score?: number;
    provenance_completeness_score?: number;
    effective_coverage?: number;
    intentional_blank_cells?: number;
    accuracy_scored_cells?: number;
    grounding_metric_name?: string;
    table_score_interpretation?: string;
    objective_assessment_is_advisory?: boolean;
    ai_report?: {
      overall_quality_score: number;
      data_completeness: string;
      grounding_confidence: string;
      row_count_accuracy: string;
      issues: AIIssue[];
      recommendations: string[];
      summary: string;
      score_method?: string;
      narrative_model_score?: number | null;
    };
    source_grounding?: {
      grounding_score: number;
      cells_checked: number;
      cells_found: number;
      cells_not_found: number;
      literal_match_score?: number;
      provenance_completeness_score?: number;
      literal_cells_not_found?: number;
      status_counts?: Record<string, number>;
    };
  };
};

export type CacheEvent = {
  type: "hit" | "miss" | "skip";
  provider: string;
  details: string;
  source: string;
  line: number;
  raw: string;
};

export type CacheProviderStats = {
  hits: number;
  misses: number;
  skips: number;
  total: number;
  hitRate: number;
};

export type CacheStatsResponse = {
  runId: string;
  events: CacheEvent[];
  summary: {
    totalHits: number;
    totalMisses: number;
    totalSkips: number;
    byProvider: Record<string, CacheProviderStats>;
  };
  total: number;
};

export type ApiCall = {
  id?: string;
  provider: string;
  model: string;
  durationMs: number;
  cacheHit?: boolean;
  promptHash?: string;
  responsePreview?: string;
  source: string;
  line: number;
};

export type ApiProviderStats = {
  calls: number;
  totalTimeMs: number;
  avgTimeMs: number;
  minTimeMs: number;
  maxTimeMs: number;
  models: Record<string, { calls: number; totalTimeMs: number; avgTimeMs: number }>;
};

export type ApiAnalyticsResponse = {
  runId: string;
  calls: ApiCall[];
  summary: {
    totalCalls: number;
    totalTimeMs: number;
    avgTimeMs: number;
    byProvider: Record<string, ApiProviderStats>;
  };
  total: number;
};

export type ExecutionHistory = {
  id: string;
  runId: string;
  executionType: "initial" | "reparse" | "retry" | "validation_only";
  status: "running" | "completed" | "failed" | "aborted";
  startedAt: string;
  completedAt?: string;
  sourceFilter?: string;
  totalApiCalls: number;
  totalApiTimeMs: number;
  entriesExtracted: number;
  error?: string;
};

export type ExecutionHistoryResponse = {
  runId: string;
  executions: ExecutionHistory[];
  total: number;
};

export type ApiCallRecord = {
  id: string;
  executionId: string;
  provider: string;
  model: string;
  callType?: string;
  durationMs: number;
  cacheHit: boolean;
  promptHash?: string;
  responsePreview?: string;
  systemPrompt?: string;
  userPrompt?: string;
  fullResponse?: string;
  tokensIn?: number;
  tokensOut?: number;
  createdAt: string;
};

export type OutwardCall = {
  id: string;
  executionId: string;
  runId: string;
  type: string;
  library: string;
  timestamp: string;
  method: string;
  url: string;
  requestHeaders?: Record<string, string>;
  requestBody?: string;
  responseStatus?: number;
  responseHeaders?: Record<string, string>;
  responseBody?: string;
  durationMs: number;
  error?: string;
  provider?: string;
  model?: string;
  createdAt: string;
};

export type OutwardCallsSummary = {
  total: number;
  totalTimeMs: number;
  llmCalls: number;
  httpCalls: number;
  byLibrary: Record<string, number>;
};

export type ExecutionDetailResponse = ExecutionHistory & {
  apiCalls: ApiCallRecord[];
  outwardCalls: OutwardCall[];
  summary: {
    totalCalls: number;
    llmCalls: number;
    httpCalls: number;
    totalTimeMs: number;
    avgTimeMs: number;
    byProvider: Record<string, {
      calls: number;
      totalTimeMs: number;
      models: Record<string, { calls: number; totalTimeMs: number }>;
    }>;
  };
  outwardCallsSummary: OutwardCallsSummary;
};

export type OutwardCallsPagedResponse = {
  executionId: string;
  items: OutwardCall[];
  total: number;
  page: number;
  pageSize: number;
};


export const RunsAPI = {
  list: (params: RunsQuery = {}) => {
    const sp = new URLSearchParams();
    if (params.page) sp.set("page", String(params.page));
    if (params.pageSize) sp.set("pageSize", String(params.pageSize));
    if (params.q) sp.set("q", params.q);
    if (params.sort) sp.set("sort", params.sort);
    if (params.all) sp.set("all", "true");
    const qs = sp.toString();
    return http<Paged<Run>>(`/runs${qs ? `?${qs}` : ""}`);
  },
  get: (id: string) => http<Run>(`/runs/${id}`),
  getIpc: (id: string) => http<IPCMetadata>(`/runs/${id}/ipc`),
  getEngineStatus: (id: string) => http<EngineStatus>(`/runs/${id}/engine/status`),
  getExtractedData: (id: string, params?: { page?: number; pageSize?: number; sort?: string }) => {
    const sp = new URLSearchParams();
    if (params?.page) sp.set("page", String(params.page));
    if (params?.pageSize) sp.set("pageSize", String(params.pageSize));
    if (params?.sort) sp.set("sort", params.sort);
    const qs = sp.toString();
    return http<RunExtractedDataResponse>(`/runs/${id}/data${qs ? `?${qs}` : ""}`);
  },
  getInspection: (id: string) => http<RunInspectionResponse>(`/runs/${id}/inspection`),
  getSchemaMapping: (id: string) => http<SchemaMappingResponse>(`/runs/${id}/schema-mapping`),
  getFiles: (id: string, type?: string) => {
    const params = type ? `?type=${type}` : '';
    return http<{ items: FileInfo[]; total: number; runId: string }>(`/runs/${id}/files${params}`);
  },
  getLogs: (id: string, tailLines: number = 500) => 
    http<LogsResponse>(`/runs/${id}/logs?tailLines=${tailLines}`),
  getEngineLogs: (id: string, tailKb: number = 64) => 
    http<EngineLogsResponse>(`/runs/${id}/engine/logs?tailKb=${tailKb}`),
  getProgress: (id: string) => http<RunProgress>(`/runs/${id}/progress`),
  pause: (id: string) => http<void>(`/runs/${id}/pause`, { method: "POST" }),
  resume: (id: string) => http<void>(`/runs/${id}/resume`, { method: "POST" }),
  stop: (id: string) => http<void>(`/runs/${id}/stop`, { method: "POST" }),
  delete: (id: string) => http<{ message: string }>(`/runs/${id}/delete`, { method: "POST" }),
  skipCrawling: (id: string) => http<{ skippedJobs: number; skippedSources: number; runStatus: string }>(`/runs/${id}/skip-crawling`, { method: "POST" }),
  export: (id: string) => http<{ url: string }>(`/runs/${id}/export`, { method: "POST" }),
  
  /** Start extraction process for an existing run */
  start: (id: string, instructions?: string) => 
    http<{ message: string; runId: string }>(
      `/runs/${id}/start`, 
      { 
        method: "POST",
        body: instructions ? JSON.stringify({ instructions }) : undefined
      }
    ),

  retry: (id: string, autoStart: boolean = true) =>
    http<Run>(`/runs/${id}/retry`, {
      method: "POST",
      body: JSON.stringify({ autoStart }),
    }),
  
  /** Get validation results for a run */
  getValidation: (id: string) => http<ValidationResult>(`/runs/${id}/validation`),

  /** Get validated/filtered data for a run */
  getValidatedData: (id: string, params?: { page?: number; pageSize?: number }) => {
    const sp = new URLSearchParams();
    if (params?.page) sp.set("page", String(params.page));
    if (params?.pageSize) sp.set("pageSize", String(params.pageSize));
    const qs = sp.toString();
    return http<RunExtractedDataResponse>(`/runs/${id}/validated-data${qs ? `?${qs}` : ""}`);
  },

  /** Create a new run with file uploads */
  create: async (payload: CreateRunPayload): Promise<Run> => {
    const form = new FormData();
    form.append("pdfsZip", payload.pdfsZip);
    form.append("excelSchema", payload.excelSchema);
    if (payload.name) form.append("name", payload.name);
    if (payload.llmProvider) form.append("llmProvider", payload.llmProvider);
    if (payload.extractionPrompt) form.append("extractionPrompt", payload.extractionPrompt);
    if (payload.validationPrompt) form.append("validationPrompt", payload.validationPrompt);
    form.append("validationEnabled", String(payload.validationEnabled ?? false));
    form.append("validationMaxRetries", String(payload.validationMaxRetries ?? 3));
    form.append("enableRowCounting", String(payload.enableRowCounting ?? true));
    if (payload.canonicalInputFields?.trim()) form.append("canonicalInputFields", payload.canonicalInputFields.trim());
    if (payload.canonicalTargetFields?.trim()) form.append("canonicalTargetFields", payload.canonicalTargetFields.trim());
    if (payload.expectedRowCounts) form.append("expectedRowCounts", payload.expectedRowCounts);
    if (payload.enableChunkedExtraction !== undefined) {
      form.append("enableChunkedExtraction", String(payload.enableChunkedExtraction));
    }
    if (payload.chunkSize !== undefined) {
      form.append("chunkSize", String(payload.chunkSize));
    }
    if (payload.cacheFlags) {
      form.append("cacheFlags", JSON.stringify(payload.cacheFlags));
    }

    const token = localStorage.getItem("cretextract_token");
    const headers: Record<string, string> = {};
    if (token) headers["Authorization"] = `Bearer ${token}`;
    
    const res = await fetch(`${API_BASE_URL}/runs`, {
      method: "POST",
      body: form,
      headers,
      credentials: "include",
      // Do not set Content-Type; the browser will set multipart boundaries
    });
    
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(text || `Create run failed: ${res.status}`);
    }
    
    return (await res.json()) as Run;
  },

  /** Create a new run from Deep Research (web search) */
  createFromSearch: async (payload: { 
    name: string; 
    query: string; 
    excelSchema: File;
    llmProvider?: string; 
    extractionPrompt?: File;
    validationPrompt?: File;
    validationEnabled?: boolean;
    validationMaxRetries?: number;
  }): Promise<Run> => {
    const form = new FormData();
    form.append("excelSchema", payload.excelSchema);
    form.append("query", payload.query);
    form.append("name", payload.name);
    if (payload.llmProvider) form.append("llmProvider", payload.llmProvider);
    if (payload.extractionPrompt) form.append("extractionPrompt", payload.extractionPrompt);
    if (payload.validationPrompt) form.append("validationPrompt", payload.validationPrompt);
    form.append("validationEnabled", String(payload.validationEnabled ?? false));
    form.append("validationMaxRetries", String(payload.validationMaxRetries ?? 3));
    
    const token = localStorage.getItem("cretextract_token");
    const headers: Record<string, string> = {};
    if (token) headers["Authorization"] = `Bearer ${token}`;
    
    const res = await fetch(`${API_BASE_URL}/runs/from-search`, {
      method: "POST",
      body: form,
      headers,
      credentials: "include",
    });
    
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(text || `Create run failed: ${res.status}`);
    }
    
    return (await res.json()) as Run;
  },

  /** Create a new run from manually provided URLs */
  createFromLinks: async (payload: { 
    name: string; 
    links: string;
    excelSchema: File;
    llmProvider?: string; 
    extractionPrompt?: File;
    validationPrompt?: File;
    validationEnabled?: boolean;
    validationMaxRetries?: number;
  }): Promise<Run> => {
    const form = new FormData();
    form.append("excelSchema", payload.excelSchema);
    form.append("links", payload.links);
    form.append("name", payload.name);
    if (payload.llmProvider) form.append("llmProvider", payload.llmProvider);
    if (payload.extractionPrompt) form.append("extractionPrompt", payload.extractionPrompt);
    if (payload.validationPrompt) form.append("validationPrompt", payload.validationPrompt);
    form.append("validationEnabled", String(payload.validationEnabled ?? false));
    form.append("validationMaxRetries", String(payload.validationMaxRetries ?? 3));
    
    const token = localStorage.getItem("cretextract_token");
    const headers: Record<string, string> = {};
    if (token) headers["Authorization"] = `Bearer ${token}`;
    
    const res = await fetch(`${API_BASE_URL}/runs/from-links`, {
      method: "POST",
      body: form,
      headers,
      credentials: "include",
    });
    
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(text || `Create run failed: ${res.status}`);
    }
    
    return (await res.json()) as Run;
  },

  /** Export run as PDF report */
  exportPdf: (id: string) => http<{ url: string; filename: string; exportId: number }>(`/runs/${id}/export-pdf`, {
    method: "POST",
  }),

  exportZip: (id: string, sourceIds?: string[]) =>
    http<{ url: string; filename: string; exportId: number }>(`/runs/${id}/export-zip`, {
      method: "POST",
      body: sourceIds?.length ? JSON.stringify({ sourceIds }) : undefined,
    }),

  /** Upload validation prompt for an existing run (post-extraction) */
  uploadValidationPrompt: async (id: string, validationPrompt: File, maxRetries: number = 3): Promise<{
    success: boolean;
    message: string;
    validationPromptFileId: string;
    validationEnabled: boolean;
    validationMaxRetries: number;
  }> => {
    const form = new FormData();
    form.append("validationPrompt", validationPrompt);
    form.append("validationMaxRetries", String(maxRetries));
    
    const token = localStorage.getItem("cretextract_token");
    const headers: Record<string, string> = {};
    if (token) headers["Authorization"] = `Bearer ${token}`;
    
    const res = await fetch(`${API_BASE_URL}/runs/${id}/validation/upload`, {
      method: "POST",
      body: form,
      headers,
      credentials: "include",
    });
    
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(text || `Upload failed: ${res.status}`);
    }
    
    return res.json();
  },

  /** Run validation on extracted data without re-extracting */
  runValidation: (id: string) => http<{ success: boolean; message: string; runId: string }>(`/runs/${id}/validation/run`, {
    method: "POST",
  }),

  /** Re-run validation logic using existing config (no LLM regeneration) */
  rerunValidation: (id: string) => http<{ success: boolean; message: string; totalRows: number; acceptedRows: number; passRate: number }>(`/runs/${id}/validation/rerun`, {
    method: "POST",
  }),

  /** Get enhanced validation report (source grounding, AI analysis, etc.) */
  getEnhancedValidation: (id: string) => http<EnhancedValidationReport>(`/runs/${id}/validation/enhanced`),

  /** Run enhanced validation (source grounding, row count, AI report) */
  runEnhancedValidation: (id: string) => http<{ success: boolean; message: string; report: any }>(`/runs/${id}/validation/enhanced`, {
    method: "POST",
  }),

  /** Run full validation pipeline (config generation + rule validation + enhanced + PDF report) */
  runFullValidation: async (
    id: string, 
    validationPrompt?: File,
    model: string = "gemini",
    cacheEnabled: boolean = true
  ): Promise<{
    success: boolean;
    message: string;
    runId: string;
  }> => {
    const form = new FormData();
    if (validationPrompt) {
      form.append("validationPrompt", validationPrompt);
    }
    form.append("model", model);
    form.append("cacheEnabled", cacheEnabled ? "true" : "false");
    
    const token = localStorage.getItem("cretextract_token");
    const headers: Record<string, string> = {};
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    
    const res = await fetch(`${API_BASE_URL}/runs/${id}/validation/run`, {
      method: "POST",
      body: form,
      headers,
      credentials: "include",
    });
    
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(text || `Full validation failed: ${res.status}`);
    }
    
    return res.json();
  },

  /** Get cache statistics for a run */
  getCacheStats: (id: string) => http<CacheStatsResponse>(`/runs/${id}/cache`),

  /** Get API call analytics for a run */
  getApiAnalytics: (id: string) => http<ApiAnalyticsResponse>(`/runs/${id}/api-analytics`),

  /** Get cell scoring report for a run */
  getValidationScores: (id: string, includeCells: boolean = false) => 
    http<ValidationScoresResponse>(`/runs/${id}/validation/scores?include_cells=${includeCells}`),

  /** Clear all validation results for a run */
  clearValidation: async (id: string): Promise<{ success: boolean; message: string }> => {
    const token = localStorage.getItem("cretextract_token");
    const headers: Record<string, string> = {};
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    
    const res = await fetch(`${API_BASE_URL}/runs/${id}/validation/clear`, {
      method: "DELETE",
      headers,
      credentials: "include",
    });
    
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(text || `Clear validation failed: ${res.status}`);
    }
    
    return res.json();
  },

  /** Import a previously exported run ZIP file */
  importZip: async (zipFile: File): Promise<Run> => {
    const form = new FormData();
    form.append("zipFile", zipFile);
    
    const token = localStorage.getItem("cretextract_token");
    const headers: Record<string, string> = {};
    if (token) headers["Authorization"] = `Bearer ${token}`;
    
    const res = await fetch(`${API_BASE_URL}/runs/import-zip`, {
      method: "POST",
      body: form,
      headers,
      credentials: "include",
    });
    
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(text || `Import failed: ${res.status}`);
    }
    
    return (await res.json()) as Run;
  },

  /** Get execution history for a run */
  getExecutions: (runId: string) => 
    http<ExecutionHistoryResponse>(`/runs/${runId}/executions`),

  /** Get details of a single execution including API calls */
  getExecutionDetails: (executionId: string) => 
    http<ExecutionDetailResponse>(`/executions/${executionId}`),


  /** Get paginated outward calls for an execution */
  getExecutionOutwardCalls: (executionId: string, params?: { page?: number; pageSize?: number }) => {
    const sp = new URLSearchParams();
    if (params?.page) sp.set("page", String(params.page));
    if (params?.pageSize) sp.set("pageSize", String(params.pageSize));
    const qs = sp.toString();
    return http<OutwardCallsPagedResponse>(`/executions/${executionId}/outward-calls${qs ? `?${qs}` : ""}`);
  },
};
