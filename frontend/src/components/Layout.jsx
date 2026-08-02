import Sidebar from './Sidebar'

function Layout({ children }) {
  return (
    <div className="h-screen bg-console text-text-primary font-body flex overflow-hidden">
      <Sidebar />

      <div className="flex-1 flex flex-col overflow-hidden min-h-0">
        <header className="flex items-center justify-end gap-3 px-4 sm:px-6 md:px-8 py-4 md:py-5 border-b border-hairline shrink-0">
          <div className="hidden sm:flex items-center gap-2 text-xs text-positive font-medium">
            <span className="w-1.5 h-1.5 rounded-full bg-positive animate-pulse" />
            Monitoring live
          </div>
          <div className="w-8 h-8 md:w-9 md:h-9 rounded-full bg-amber flex items-center justify-center text-console text-sm shrink-0">
            👤
          </div>
        </header>
        <main className="flex-1 px-4 sm:px-6 md:px-8 py-4 md:py-6 overflow-y-auto min-h-0">{children}</main>
      </div>
    </div>
  )
}
export default Layout