import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { X } from "lucide-react"
import { cn } from "@/lib/utils"

const STORAGE_KEY = "cretextract-welcome-dismissed"

const MOTTO = "From unstructured data to structured insight: your control, our automation."

export function WelcomeTeaser() {
  const [dismissed, setDismissed] = useState(true)

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (!raw) {
        setDismissed(false)
        return
      }
      const { date } = JSON.parse(raw)
      const today = new Date().toDateString()
      if (date !== today) setDismissed(false)
    } catch {
      setDismissed(false)
    }
  }, [])

  const handleDismiss = () => {
    setDismissed(true)
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ date: new Date().toDateString() }))
    } catch {}
  }

  if (dismissed) return null

  return (
    <div
      className={cn(
        "relative rounded-xl border border-primary/20 bg-gradient-to-br from-primary/10 via-background to-primary/5",
        "px-5 py-4 md:px-6 md:py-5 pr-12",
        "animate-in fade-in-0 slide-in-from-top-2 duration-500"
      )}
    >
      <div className="relative z-10">
        <p className="text-lg font-semibold text-foreground md:text-xl leading-snug tracking-tight">
          Welcome to CreteXtract.
        </p>
        <p className="mt-1.5 text-sm text-muted-foreground max-w-2xl leading-relaxed">
          {MOTTO}
        </p>
        <Button
          variant="ghost"
          size="icon"
          className="absolute top-2 right-2 h-8 w-8 text-muted-foreground hover:text-foreground rounded-md"
          onClick={handleDismiss}
          title="Don't show again today"
        >
          <X className="h-4 w-4" />
        </Button>
      </div>
      <div
        className="absolute bottom-0 right-0 w-64 h-32 bg-gradient-to-tl from-primary/10 to-transparent pointer-events-none rounded-tl-full"
        aria-hidden
      />
    </div>
  )
}
