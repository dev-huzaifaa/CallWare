import { NavLink } from 'react-router-dom'
import Logo from './Logo'

const navItems = [
  { to: '/', label: 'Dashboard', icon: '▦' },
  { to: '/calls', label: 'Calls', icon: '📞' },
  { to: '/agents', label: 'Agents', icon: '🎧' },
  { to: '/ask', label: 'Ask AI', icon: '💬' },
]

function Sidebar() {
  return (
    
    <aside className="w-16 sm:w-20 md:w-56 shrink-0 border-r border-hairline h-screen px-2 md:px-4 py-4 md:py-6 flex flex-col items-center md:items-start overflow-hidden">
     <div className="flex flex-col md:flex-row items-center md:items-center gap-1 md:gap-2 px-2 mb-6 md:mb-8">
           <Logo />
    <span className="font-display font-semibold text-[10px] sm:text-xs md:text-lg leading-none text-center md:text-left">
             Callwave
       </span>
     </div>
      <nav className="space-y-1 w-full">
        {navItems.map(item => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `flex items-center justify-center md:justify-start gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors ${
                isActive
                  ? 'bg-panel text-text-primary font-medium'
                  : 'text-text-muted hover:bg-panel/50 hover:text-text-primary'
              }`
            }
          >
            <span className="text-base">{item.icon}</span>
            <span className="hidden md:inline">{item.label}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
export default Sidebar