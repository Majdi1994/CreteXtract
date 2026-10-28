import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { cn } from "@/lib/utils"
import { LucideIcon, TrendingUp, TrendingDown } from "lucide-react"

interface StatusCardProps {
  title: string
  value: number
  icon: LucideIcon
  trend?: {
    value: number
    isPositive: boolean
  }
  description?: string
  trendLabel?: string
  variant?: "default" | "success" | "warning" | "destructive" | "info"
  className?: string
}

const variantStyles = {
  default: "dashboard-card bg-card border-border",
  success: "dashboard-card bg-success/10 border-success/20",
  warning: "dashboard-card bg-warning/10 border-warning/20",
  destructive: "dashboard-card bg-destructive/10 border-destructive/20",
  info: "dashboard-card bg-info/10 border-info/20"
}

const iconStyles = {
  default: "text-muted-foreground",
  success: "text-success",
  warning: "text-warning",
  destructive: "text-destructive", 
  info: "text-info"
}

export function StatusCard({ 
  title, 
  value, 
  icon: Icon, 
  trend, 
  description,
  trendLabel,
  variant = "default",
  className 
}: StatusCardProps) {
  return (
    <Card className={cn(variantStyles[variant], className)}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2 pt-4 px-4">
        <CardTitle className="text-sm font-medium text-card-foreground">
          {title}
        </CardTitle>
        <Icon className={cn("h-4 w-4", iconStyles[variant])} />
      </CardHeader>
      <CardContent className="px-4 pb-4 pt-0">
        <div className="text-2xl font-bold text-card-foreground">
          {value.toLocaleString()}
        </div>
        {description && (
          <p className="mt-1 text-xs text-muted-foreground">{description}</p>
        )}
        {trend && (
          <div className="flex items-center gap-1.5 mt-1 flex-wrap">
            <span
              className={cn(
                "inline-flex items-center gap-0.5 text-xs font-medium",
                trend.isPositive ? "text-success" : "text-destructive"
              )}
            >
              {trend.isPositive ? (
                <TrendingUp className="h-3.5 w-3.5 shrink-0" />
              ) : (
                <TrendingDown className="h-3.5 w-3.5 shrink-0" />
              )}
              {trend.isPositive ? "+" : ""}{trend.value}%{trendLabel ? ` ${trendLabel}` : ""} vs last period
            </span>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
