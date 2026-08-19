/**
 * Centralized LLM provider/model labels for consistent display across Runs, RunDetails, Reports, and RunCreate.
 */
export const LLM_LABELS: Record<string, string> = {
  "gpt-5.6-sol": "GPT-5.6 Sol",
  "gpt-5.6-terra": "GPT-5.6 Terra",
  "gpt-5.6-luna": "GPT-5.6 Luna",
  "gpt-5.3-codex": "GPT-5.3 Codex",
  "gpt-5.2": "GPT-5.2",
  "gpt-5": "GPT-5",
  openai: "OpenAI",

  "gemini-3.1-pro-preview": "Gemini 3.1 Pro Preview",
  "gemini-3.7-flash": "Gemini 3.7 Flash",
  "gemini-3.1-flash-lite": "Gemini 3.1 Flash-Lite",
  "gemini-3-pro-preview": "Gemini 3 Pro",
  "gemini-3-flash-preview": "Gemini 3 Flash Preview",
  gemini: "Gemini",

  "claude-opus-4-6": "Claude Opus 4.6",
  "claude-sonnet-4-5": "Claude Sonnet 4.5",
  "claude-haiku-4-5": "Claude Haiku 4.5",
  anthropic: "Claude",

  "deepseek-chat": "DeepSeek V3.2 (Chat)",
  "deepseek-reasoner": "DeepSeek V3.2 Reasoner",
  "deepseek-coder": "DeepSeek Coder",
  deepseek: "DeepSeek",
}

export function getLlmLabel(providerOrModel: string): string {
  const modelId = providerOrModel.includes("::") ? providerOrModel.split("::", 2)[1] : providerOrModel
  return LLM_LABELS[modelId] ?? modelId
}
