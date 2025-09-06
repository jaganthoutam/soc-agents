import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { 
  Shield, 
  BarChart3, 
  FileText, 
  Activity, 
  Search, 
  Zap, 
  CheckCircle, 
  Users, 
  Database, 
  Settings, 
  TrendingUp,
  Menu,
  X,
  Brain,
} from 'lucide-react';
import './Sidebar.css';

const Sidebar = ({ user, onLogout, isCollapsed, onToggle }) => {
  const location = useLocation();

  const navItems = [
    { path: '/', label: 'Dashboard', icon: BarChart3, exact: true },
    { path: '/cases', label: 'Cases', icon: FileText },
    { path: '/threat-analysis', label: 'Threat Analysis', icon: Search },
    { path: '/incident-response', label: 'Incident Response', icon: Zap },
    { path: '/events', label: 'Events', icon: Activity },
    { path: '/analytics', label: 'Analytics', icon: TrendingUp },
    { path: '/ai-monitoring', label: 'AI Monitoring', icon: Brain },
    { path: '/compliance', label: 'Compliance', icon: CheckCircle },
    { path: '/rbac', label: 'RBAC', icon: Users },
    { path: '/data-enrichment', label: 'Data Enrichment', icon: Database },
    { path: '/settings', label: 'Settings', icon: Settings },
  ];

  const isActive = (path, exact = false) => {
    if (exact) {
      return location.pathname === path;
    }
    return location.pathname.startsWith(path);
  };

  return (
    <div className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
      {/* Header */}
      <div className="sidebar-header">
        <div className="sidebar-logo">
          <Shield className="logo-icon" />
          {!isCollapsed && <span className="logo-text">SOCs Agent</span>}
        </div>
        <button 
          className="sidebar-toggle"
          onClick={onToggle}
          aria-label="Toggle sidebar"
        >
          {isCollapsed ? <Menu className="h-5 w-5" /> : <X className="h-5 w-5" />}
        </button>
      </div>



      {/* Navigation */}
      <nav className="sidebar-nav">
        <ul className="nav-list">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <li key={item.path} className="nav-item">
                <Link
                  to={item.path}
                  className={`nav-link ${isActive(item.path, item.exact) ? 'active' : ''}`}
                  title={isCollapsed ? item.label : ''}
                >
                  <Icon className="nav-icon" />
                  {!isCollapsed && <span className="nav-label">{item.label}</span>}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Footer */}
    </div>
  );
};

export default Sidebar;
