import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import Cases from './components/Cases';
import CaseManagement from './components/CaseManagement';
import ThreatAnalysis from './components/ThreatAnalysis';
import IncidentResponse from './components/IncidentResponse';
import Compliance from './components/Compliance';
import RBAC from './components/RBAC';
import DataEnrichment from './components/DataEnrichment';
import Settings from './components/Settings';
import Events from './components/Events';
import Analytics from './components/Analytics';
import AIMonitoring from './components/AIMonitoring';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import './App.css';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  useEffect(() => {
    // Check if user is already authenticated
    const token = localStorage.getItem('token');
    if (token) {
      // Verify token with backend
      fetch('http://localhost:8000/users/me', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      .then(response => {
        if (response.ok) {
          return response.json();
        }
        throw new Error('Authentication failed');
      })
      .then(userData => {
        setUser(userData);
        setIsAuthenticated(true);
      })
      .catch(error => {
        console.error('Auth check failed:', error);
        localStorage.removeItem('token');
      })
      .finally(() => {
        setLoading(false);
      });
    } else {
      setLoading(false);
    }
  }, []);

  const handleLogin = (token, userData) => {
    localStorage.setItem('token', token);
    setUser(userData);
    setIsAuthenticated(true);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setUser(null);
    setIsAuthenticated(false);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Login onLogin={handleLogin} />;
  }

  return (
    <Router>
      <div className="app-layout">
        <Sidebar 
          user={user} 
          onLogout={handleLogout}
          isCollapsed={sidebarCollapsed}
          onToggle={() => setSidebarCollapsed(!sidebarCollapsed)}
        />
        <div className={`main-content ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
          <Header 
            user={user} 
            onLogout={handleLogout}
            sidebarCollapsed={sidebarCollapsed}
            onToggleSidebar={() => setSidebarCollapsed(!sidebarCollapsed)}
          />
          <main className="content-area">
            <Routes>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/cases" element={<Cases />} />
              <Route path="/case-management" element={<CaseManagement />} />
              <Route path="/threat-analysis" element={<ThreatAnalysis />} />
              <Route path="/incident-response" element={<IncidentResponse />} />
              <Route path="/compliance" element={<Compliance />} />
              <Route path="/rbac" element={<RBAC />} />
              <Route path="/data-enrichment" element={<DataEnrichment />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="/events" element={<Events />} />
              <Route path="/analytics" element={<Analytics />} />
              <Route path="/ai-monitoring" element={<AIMonitoring />} />
            </Routes>
          </main>
        </div>
      </div>
    </Router>
  );
}

export default App;
