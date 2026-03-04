import { useState, useRef, useEffect } from "react"
import { useNavigate, useSearchParams } from "react-router-dom"
import { Search, Bell, User } from "lucide-react"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { useAuth } from "@/contexts/AuthContext"
import { GeoTime } from "./GeoTime"
import { cn } from "@/lib/utils"
import { ProfileAPI } from "@/features/profile/api"
import { API_BASE_URL, getStoredAuthToken } from "@/lib/http"

export function TopHeader() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { user } = useAuth()
  const [headerPhotoUrl, setHeaderPhotoUrl] = useState<string | null>(null)
  const [query, setQuery] = useState("")
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const qFromUrl = searchParams.get("q") ?? ""
  useEffect(() => {
    setQuery(qFromUrl)
  }, [qFromUrl])

  // Load profile photo for header avatar when user is logged in
  useEffect(() => {
    if (!user) {
      setHeaderPhotoUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev)
        return null
      })
      return
    }
    let revoked = false
    ProfileAPI.get()
      .then((profile) => {
        if (revoked || !profile?.photoUrl) return
        const token = getStoredAuthToken()
        if (!token) return
        return fetch(`${API_BASE_URL}/me/profile/photo?t=${Date.now()}`, {
          headers: { Authorization: `Bearer ${token}` },
        }).then((res) => (res.ok ? res.blob() : null))
      })
      .then((blob) => {
        if (revoked || !blob) return
        setHeaderPhotoUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev)
          return URL.createObjectURL(blob)
        })
      })
      .catch(() => setHeaderPhotoUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev)
        return null
      }))
    return () => {
      revoked = true
      setHeaderPhotoUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev)
        return null
      })
    }
  }, [user])

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = query.trim()
    if (trimmed) {
      navigate(`/runs?q=${encodeURIComponent(trimmed)}`)
    } else {
      navigate("/runs")
    }
  }

  return (
    <header className="shrink-0 flex items-center gap-6 px-6 py-3 border-b border-border bg-card/80 backdrop-blur-sm">
      {/* Search */}
      <form onSubmit={handleSearch} className="flex-1 max-w-md min-w-[180px]">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground pointer-events-none" />
          <Input
            ref={inputRef}
            type="search"
            placeholder="Search runs..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className={cn(
              "pl-9 pr-4 h-9 bg-muted/50 border-border rounded-lg",
              "placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-primary/20"
            )}
            aria-label="Search runs"
          />
        </div>
      </form>

      {/* Right: user, notifications, flag, local time - pushed to top right */}
      <div className="flex items-center gap-6 shrink-0 ml-auto">
        <div className="hidden sm:flex items-center gap-2.5 text-sm text-muted-foreground">
          <div className="h-8 w-8 rounded-full bg-muted flex items-center justify-center overflow-hidden shrink-0">
            {headerPhotoUrl ? (
              <img src={headerPhotoUrl} alt="" className="h-full w-full object-cover" />
            ) : (
              <User className="h-4 w-4 text-muted-foreground" />
            )}
          </div>
          <span className="truncate max-w-[140px]">{user?.email?.split("@")[0] ?? "Guest"}</span>
        </div>
        <Popover open={notificationsOpen} onOpenChange={setNotificationsOpen}>
          <PopoverTrigger asChild>
            <Button variant="ghost" size="icon" className="h-9 w-9 text-muted-foreground hover:text-foreground" title="Notifications" aria-label="Notifications">
              <Bell className="h-4 w-4" />
            </Button>
          </PopoverTrigger>
          <PopoverContent align="end" className="w-80">
            <div className="space-y-2">
              <h3 className="font-semibold text-sm text-foreground">Notifications</h3>
              <p className="text-sm text-muted-foreground">No new notifications.</p>
            </div>
          </PopoverContent>
        </Popover>
        <GeoTime />
      </div>
    </header>
  )
}
