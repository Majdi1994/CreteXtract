import { Label } from "@/components/ui/label"

export type LlmModelsByProvider = Record<string, { value: string; label: string }[]>

interface LLMSelectProps {
  id: string
  value: string
  onChange: (value: string) => void
  modelsByProvider: LlmModelsByProvider
  label?: string
  hint?: string
}

const OPTGROUP_LABELS: Record<string, string> = {
  openai: "OpenAI",
  gemini: "Google Gemini",
  anthropic: "Anthropic Claude",
  deepseek: "DeepSeek",
}

export function LLMSelect({
  id,
  value,
  onChange,
  modelsByProvider,
  label = "LLM Model",
  hint = "One model for the whole run. Configure API keys in Config tab.",
}: LLMSelectProps) {
  const providers = ["openai", "gemini", "anthropic", "deepseek"] as const
  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      <select
        id={id}
        className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {providers.map((provider) => {
          const models = modelsByProvider[provider] ?? []
          if (models.length === 0) return null
          return (
            <optgroup key={provider} label={OPTGROUP_LABELS[provider] ?? provider}>
              {models.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </optgroup>
          )
        })}
      </select>
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  )
}
