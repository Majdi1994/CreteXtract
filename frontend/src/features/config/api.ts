import { http } from "@/lib/http";

export type ConfigValueType = "string" | "number" | "boolean" | "json";
export type ConfigInputType = "text" | "textarea" | "select" | "multiselect" | "switch" | "number" | "secret";
export type ConfigCategory = "general" | "llm" | "extraction" | "api_keys" | "advanced";

export type ConfigEntry = {
  key: string;
  userId?: string | null;
  value: string;
  valueType: ConfigValueType;
  inputType: ConfigInputType;
  allowedValues: string[];
  defaultValue?: string;
  category: ConfigCategory;
  description: string;
  sensitive: boolean;
  required: boolean;
  displayOrder: number;
  lastModified: string;
  isUserOverride?: boolean;
};

export type ConfigCategoryInfo = {
  category: ConfigCategory;
  count: number;
};

export type LlmModelOption = {
  value: string;
  label: string;
  provider: string;
  source?: "live" | "curated";
};

export type LlmModelRefreshResult = {
  models: LlmModelOption[];
  refreshedAt: string;
  liveProviders: string[];
  fallbackProviders: string[];
  warnings: { provider: string; message: string }[];
};

export type HealthResult = {
  status: string;
  application: string;
  version: string;
  semver: string;
  timestamp: string;
};

export const ConfigAPI = {
  health: () => http<HealthResult>(`/health`),
  list: () => http<ConfigEntry[]>(`/config`),
  upsert: (entry: Partial<ConfigEntry> & { key: string }) =>
    http<ConfigEntry>(`/config`, { method: "POST", body: JSON.stringify(entry) }),
  remove: (key: string) => http<void>(`/config/${encodeURIComponent(key)}`, { method: "DELETE" }),
  reset: (key: string) => http<{ message: string; value: string }>(`/config/${encodeURIComponent(key)}/reset`, { method: "POST" }),
  importConfig: (data: Record<string, string>) =>
    http<void>(`/config/import`, { method: "POST", body: JSON.stringify({ data }) }),
  categories: () => http<ConfigCategoryInfo[]>(`/config/categories`),
  /** Curated fallback models for run creation. */
  llmModels: () => http<LlmModelOption[]>(`/config/llm-models`),
  /** Access-specific live provider catalogs. Provider keys remain server-side. */
  refreshLlmModels: () =>
    http<LlmModelRefreshResult>(`/config/llm-models/refresh`, { method: "POST" }),
};
