import { useState, useEffect } from "react"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Input } from "@/components/ui/input"
import { MessageCircle, Loader2 } from "lucide-react"
import { useAuth } from "@/contexts/AuthContext"
import { http } from "@/lib/http"
import { toast } from "sonner"

const SUPPORT_EMAIL = "flahmajdi@gmail.com"

export function FeedbackDialog() {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const [email, setEmail] = useState(user?.email ?? "")

  useEffect(() => {
    if (user?.email) setEmail(user.email)
  }, [user?.email])
  const [message, setMessage] = useState("")
  const [sending, setSending] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = message.trim()
    if (!trimmed) {
      toast.error("Please enter a message.")
      return
    }
    setSending(true)
    try {
      // Log on server for records
      await http<{ ok?: boolean }>(`/feedback`, {
        method: "POST",
        body: JSON.stringify({
          email: email.trim() || undefined,
          message: trimmed,
        }),
      })
      // Open user's email client so the message is sent to the support address
      const subject = encodeURIComponent("CreteXtract feedback")
      const bodyParts = [
        email.trim() ? `From: ${email.trim()}` : "",
        "",
        trimmed,
      ].filter(Boolean)
      const body = encodeURIComponent(bodyParts.join("\n"))
      window.location.href = `mailto:${SUPPORT_EMAIL}?subject=${subject}&body=${body}`
      toast.success("Your email client will open. Send the message to reach us.")
      setMessage("")
      setOpen(false)
    } catch {
      // Error already surfaced by http()
    } finally {
      setSending(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          variant="ghost"
          size="sm"
          className="w-full justify-start text-sidebar-foreground hover:bg-sidebar-accent/50 hover:text-sidebar-accent-foreground"
        >
          <MessageCircle className="mr-3 h-4 w-4 shrink-0" />
          Leave feedback
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Leave feedback or a message</DialogTitle>
          <DialogDescription>
            Your message goes to the platform maintainer at{" "}
            <a href={`mailto:${SUPPORT_EMAIL}`} className="text-primary underline hover:no-underline">
              {SUPPORT_EMAIL}
            </a>
            . Suggestions, bug reports, or feature ideas are welcome. When you send, your email client will open with this address so you can send the message directly.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="feedback-email">Your email (optional)</Label>
            <Input
              id="feedback-email"
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="bg-background"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="feedback-message">Message</Label>
            <Textarea
              id="feedback-message"
              placeholder="Tell us what's on your mind..."
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              rows={4}
              className="resize-none bg-background"
              required
            />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={sending}>
              {sending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Sending...
                </>
              ) : (
                "Send message"
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
