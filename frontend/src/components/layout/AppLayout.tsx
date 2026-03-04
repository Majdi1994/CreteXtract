import { AppSidebar } from "./AppSidebar"
import { TopHeader } from "./TopHeader"
import { Outlet } from "react-router-dom"

export function AppLayout() {
  return (
    <div className="h-screen flex bg-background">
      <AppSidebar />
      <div className="flex-1 flex flex-col min-h-0">
        <TopHeader />
        <main className="flex-1 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}