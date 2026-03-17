import { NavLink } from 'react-router-dom';

const NAV_ITEMS = [
  { to: '/', label: 'Weapons' },
  { to: '/builder', label: 'Builder' },
  { to: '/optimiser', label: 'Optimiser' },
  { to: '/mod-review', label: 'Mod Review' },
] as const;

export default function Header() {
  return (
    <header className="fixed top-0 left-0 right-0 z-50 bg-[#0a0e14] border-b border-[#2a3548]">
      <nav className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
        <span className="text-lg font-bold tracking-wide text-[#00bfff]">
          WF Build Optimiser
        </span>

        <ul className="flex items-center gap-6">
          {NAV_ITEMS.map(({ to, label }) => (
            <li key={to}>
              <NavLink
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `text-sm font-medium transition-colors ${
                    isActive
                      ? 'text-[#00bfff] border-b-2 border-[#00bfff] pb-0.5'
                      : 'text-[#8899aa] hover:text-[#e0e6ed]'
                  }`
                }
              >
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </header>
  );
}
