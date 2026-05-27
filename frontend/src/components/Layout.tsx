import { NavLink, Outlet } from 'react-router-dom'
import './Layout.css'

export function Layout() {
  return (
    <div className="layout">
      <nav className="nav">
        <NavLink to="/" className="nav-brand">
          F1 Immersion
        </NavLink>
        <div className="nav-links">
          <NavLink to="/" end>
            Health
          </NavLink>
          <NavLink to="/sessions">Sessions</NavLink>
        </div>
      </nav>
      <Outlet />
    </div>
  )
}
