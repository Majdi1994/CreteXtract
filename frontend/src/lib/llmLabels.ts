/**
 * Centralized LLM provider/model labels for consistent display across Runs, RunDetails, Reports, and RunCreate.
 */
export const LLM_LABELS: Record<string, string> = {
  "gpt-5.3-codex": "GPT-5.3 Codex",
  "gpt-5.2": "GPT-5.2",
  "gpt-5": "GPT-5",
  openai: "OpenAI",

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
  return LLM_LABELS[providerOrModel] ?? providerOrModel
}
