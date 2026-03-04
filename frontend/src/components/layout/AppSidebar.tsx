import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { 
  LayoutDashboard, 
  PlayCircle, 
  FileText, 
  Download, 
  Globe, 
  Database, 
  Settings,
  Wifi,
  WifiOff,
  LogOut,
  User,
  Search,
  BarChart3,
  Info
} from "lucide-react"
import { NavLink, useLocation } from "react-router-dom"
import { useEffect, useState } from "react"
import { http, API_BASE_URL, getStoredAuthToken } from "@/lib/http"
import { useAuth } from "@/contexts/AuthContext"
import { FeedbackDialog } from "./FeedbackDialog"
import { CreteXtractLogo } from "./CreteXtractLogo"
import { ProfileAPI } from "@/features/profile/api"

interface AppSidebarProps {
  className?: string
}

const MAIN_NAV = [
  { name: "Dashboard", href: "/", icon: LayoutDashboard, description: "System overview & live monitoring" },
  { name: "Runs", href: "/runs", icon: PlayCircle, description: "Manage data collection runs" },
  { name: "Deep Research", href: "/deep-research", icon: Search, description: "AI-powered research & crawling" },
  { name: "Sources", href: "/sources", icon: FileText, description: "Browse extracted sources" },
  { name: "Exports", href: "/exports", icon: Download, description: "Download generated reports" },
]

const OTHER_NAV = [
  { name: "My Page", href: "/my-page", icon: User, description: "Profile, photo & project description" },
  { name: "Cache", href: "/cache", icon: Database, description: "Inspect system caches" },
  { name: "Reports", href: "/reports", icon: BarChart3, description: "Run & LLM analytics" },
  { name: "Config", href: "/config", icon: Settings, description: "System configuration" },
  { name: "About", href: "/about", icon: Info, description: "Story, mission, vision & contact" },
]

function NavGroup({ label, items }: { label: string; items: typeof MAIN_NAV }) {
  const location = useLocation()
  return (
    <div className="space-y-1">
      <p className="px-3 pt-4 pb-1 text-[10px] font-semibold uppercase tracking-wider text-sidebar-foreground/50">
        {label}
      </p>
      {items.map((item) => {
        const isActive = item.href === "/" ? location.pathname === "/" : location.pathname.startsWith(item.href)
        return (
          <NavLink
            key={item.name}
            to={item.href}
            className={cn(
              "group flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
              isActive
                ? "bg-sidebar-accent text-sidebar-primary"
                : "text-sidebar-foreground hover:bg-sidebar-accent/50 hover:text-sidebar-accent-foreground"
            )}
          >
            <item.icon
              className={cn(
                "mr-3 h-4 w-4 flex-shrink-0",
                isActive ? "text-sidebar-primary" : "text-sidebar-foreground/60"
              )}
            />
            <div className="flex-1 min-w-0">
              <span className="block truncate">{item.name}</span>
              <p className="text-xs text-sidebar-foreground/50 mt-0.5 truncate">{item.description}</p>
            </div>
          </NavLink>
        )
      })}
    </div>
  )
}

export function AppSidebar({ className }: AppSidebarProps) {
  const [isConnected, setIsConnected] = useState(true)
  const [sidebarPhotoUrl, setSidebarPhotoUrl] = useState<string | null>(null)
  const { user, logout } = useAuth()

  useEffect(() => {
    let active = true
    const ping = async () => {
      try {
        await http<{ status: string }>(`/health`, { silent: true })
        if (active) setIsConnected(true)
      } catch (_) {
        if (active) setIsConnected(false)
      }
    }
    ping()
    const id = setInterval(ping, 5000)
    return () => { active = false; clearInterval(id) }
  }, [])

  // Load profile photo for sidebar avatar when user is logged in
  useEffect(() => {
    if (!user) {
      setSidebarPhotoUrl((prev) => {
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
        setSidebarPhotoUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev)
          return URL.createObjectURL(blob)
        })
      })
      .catch(() => setSidebarPhotoUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev)
        return null
      }))
    return () => {
      revoked = true
      setSidebarPhotoUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev)
        return null
      })
    }
  }, [user])

  return (
    <div className={cn("flex h-full w-64 flex-col bg-sidebar border-r border-sidebar-border", className)}>
      {/* Header */}
      <div className="flex h-16 items-center justify-between px-4 border-b border-sidebar-border shrink-0">
        <div className="flex items-center gap-3 min-w-0">
          <CreteXtractLogo className="h-10 w-10 shrink-0" />
          <div className="min-w-0">
            <h1 className="text-sm font-semibold text-sidebar-foreground truncate">CreteXtract</h1>
            <p className="text-xs text-sidebar-foreground/60 truncate">Data Collection Platform</p>
          </div>
        </div>
      </div>

      {/* Connection Status */}
      <div className="px-6 py-3 border-b border-sidebar-border">
        <div className="flex items-center space-x-2">
          {isConnected ? (
            <>
              <Wifi className="h-4 w-4 text-success" />
              <span className="text-xs text-sidebar-foreground">Connected to {API_BASE_URL.replace(/^https?:\/\//, "").replace(/\/$/, "")}</span>
            </>
          ) : (
            <>
              <WifiOff className="h-4 w-4 text-destructive" />
              <span className="text-xs text-sidebar-foreground">Disconnected</span>
            </>
          )}
        </div>
      </div>

      {/* Navigation - grouped */}
      <nav className="flex-1 overflow-y-auto px-3 py-2">
        <NavGroup label="Menu" items={MAIN_NAV} />
        <NavGroup label="Other" items={OTHER_NAV} />
      </nav>

      {/* Footer - Brand, Feedback + User Menu */}
      <div className="border-t border-sidebar-border p-3 space-y-3">
        <div className="px-2">
          <p className="text-lg font-bold text-sidebar-foreground leading-tight">CreteXtract</p>
          <p className="text-xs text-sidebar-foreground/70 mt-0.5">Reliable Data Collection</p>
        </div>
        <FeedbackDialog />
        <div className="flex items-center space-x-3">
          <div className="h-8 w-8 rounded-full bg-success flex items-center justify-center overflow-hidden shrink-0">
            {sidebarPhotoUrl ? (
              <img src={sidebarPhotoUrl} alt="" className="h-full w-full object-cover" />
            ) : (
              <User className="h-4 w-4 text-success-foreground" />
            )}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-sidebar-foreground truncate">
              {user?.email || "Guest"}
            </p>
            <p className="text-xs text-sidebar-foreground/60 truncate">
              {user ? "Authenticated" : "Not signed in"}
            </p>
          </div>
          {user && (
            <Button
              variant="ghost"
              size="icon"
              onClick={logout}
              className="h-8 w-8 text-success hover:text-success/80"
              title="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>
    </div>
  )
}