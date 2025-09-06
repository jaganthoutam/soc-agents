import React, { useState, useEffect } from 'react';
import './CaseManagement.css';

const CaseManagement = () => {
  const [cases, setCases] = useState([]);
  const [selectedCase, setSelectedCase] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    status: '',
    severity: '',
    search: ''
  });
  const [analytics, setAnalytics] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newCase, setNewCase] = useState({
    title: '',
    description: '',
    severity: 'medium',
    tenant_id: 'default'
  });

  useEffect(() => {
    fetchCases();
    fetchAnalytics();
  }, []);

  const fetchCases = async () => {
    try {
      const response = await fetch('http://localhost:8004/cases');
      const data = await response.json();
      setCases(data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching cases:', error);
      setLoading(false);
    }
  };

  const fetchAnalytics = async () => {
    try {
      const response = await fetch('http://localhost:8004/cases/analytics');
      const data = await response.json();
      setAnalytics(data);
    } catch (error) {
      console.error('Error fetching analytics:', error);
    }
  };

  const fetchCaseDetails = async (caseId) => {
    try {
      const response = await fetch(`http://localhost:8004/cases/${caseId}`);
      const data = await response.json();
      setSelectedCase(data);
    } catch (error) {
      console.error('Error fetching case details:', error);
    }
  };

  const createCase = async () => {
    try {
      const response = await fetch('http://localhost:8004/cases', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(newCase),
      });
      
      if (response.ok) {
        setShowCreateModal(false);
        setNewCase({ title: '', description: '', severity: 'medium', tenant_id: 'default' });
        fetchCases();
        fetchAnalytics();
      }
    } catch (error) {
      console.error('Error creating case:', error);
    }
  };

  const updateCaseStatus = async (caseId, status) => {
    try {
      const response = await fetch(`http://localhost:8004/cases/${caseId}/status`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          status: status,
          user_id: 'current_user'
        }),
      });
      
      if (response.ok) {
        fetchCases();
        if (selectedCase && selectedCase.id === caseId) {
          fetchCaseDetails(caseId);
        }
      }
    } catch (error) {
      console.error('Error updating case status:', error);
    }
  };

  const assignCase = async (caseId, assignee) => {
    try {
      const response = await fetch(`http://localhost:8004/cases/${caseId}/assign`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ assignee }),
      });
      
      if (response.ok) {
        fetchCases();
        if (selectedCase && selectedCase.id === caseId) {
          fetchCaseDetails(caseId);
        }
      }
    } catch (error) {
      console.error('Error assigning case:', error);
    }
  };

  const addNote = async (caseId, note) => {
    try {
      const response = await fetch(`http://localhost:8004/cases/${caseId}/notes`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          note: note,
          user_id: 'current_user'
        }),
      });
      
      if (response.ok) {
        fetchCaseDetails(caseId);
      }
    } catch (error) {
      console.error('Error adding note:', error);
    }
  };

  const filteredCases = cases.filter(caseItem => {
    const matchesStatus = !filters.status || caseItem.status === filters.status;
    const matchesSeverity = !filters.severity || caseItem.severity === filters.severity;
    const matchesSearch = !filters.search || 
      caseItem.title.toLowerCase().includes(filters.search.toLowerCase()) ||
      caseItem.description.toLowerCase().includes(filters.search.toLowerCase());
    
    return matchesStatus && matchesSeverity && matchesSearch;
  });

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical': return 'bg-red-100 text-red-800';
      case 'high': return 'bg-orange-100 text-orange-800';
      case 'medium': return 'bg-yellow-100 text-yellow-800';
      case 'low': return 'bg-green-100 text-green-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'open': return 'bg-red-100 text-red-800';
      case 'investigating': return 'bg-blue-100 text-blue-800';
      case 'resolved': return 'bg-green-100 text-green-800';
      case 'closed': return 'bg-gray-100 text-gray-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="case-management">
      {/* Header */}
      <div className="bg-white shadow-sm border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center">
          <h1 className="text-2xl font-bold text-gray-900">Case Management</h1>
          <button
            onClick={() => setShowCreateModal(true)}
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium"
          >
            Create New Case
          </button>
        </div>
      </div>

      <div className="flex">
        {/* Sidebar with Analytics */}
        <div className="w-1/4 bg-gray-50 p-6">
          <h2 className="text-lg font-semibold mb-4">Analytics</h2>
          {analytics && (
            <div className="space-y-4">
              <div className="bg-white p-4 rounded-lg shadow">
                <h3 className="font-medium text-gray-900">Total Cases</h3>
                <p className="text-2xl font-bold text-blue-600">{analytics.total_cases}</p>
              </div>
              <div className="bg-white p-4 rounded-lg shadow">
                <h3 className="font-medium text-gray-900">Open Cases</h3>
                <p className="text-2xl font-bold text-red-600">{analytics.open_cases}</p>
              </div>
              <div className="bg-white p-4 rounded-lg shadow">
                <h3 className="font-medium text-gray-900">Resolution Rate</h3>
                <p className="text-2xl font-bold text-green-600">{analytics.resolution_rate.toFixed(1)}%</p>
              </div>
              <div className="bg-white p-4 rounded-lg shadow">
                <h3 className="font-medium text-gray-900">Avg Resolution Time</h3>
                <p className="text-2xl font-bold text-purple-600">{analytics.avg_resolution_time_hours}h</p>
              </div>
            </div>
          )}

          {/* Filters */}
          <div className="mt-8">
            <h3 className="text-lg font-semibold mb-4">Filters</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Status</label>
                <select
                  value={filters.status}
                  onChange={(e) => setFilters({...filters, status: e.target.value})}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                >
                  <option value="">All Statuses</option>
                  <option value="open">Open</option>
                  <option value="investigating">Investigating</option>
                  <option value="resolved">Resolved</option>
                  <option value="closed">Closed</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Severity</label>
                <select
                  value={filters.severity}
                  onChange={(e) => setFilters({...filters, severity: e.target.value})}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                >
                  <option value="">All Severities</option>
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Search</label>
                <input
                  type="text"
                  value={filters.search}
                  onChange={(e) => setFilters({...filters, search: e.target.value})}
                  placeholder="Search cases..."
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                />
              </div>
            </div>
          </div>
        </div>

        {/* Main Content */}
        <div className="flex-1 p-6">
          {/* Cases List */}
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200">
              <h2 className="text-lg font-semibold">Cases ({filteredCases.length})</h2>
            </div>
            <div className="divide-y divide-gray-200">
              {filteredCases.map((caseItem) => (
                <div
                  key={caseItem.id}
                  className="p-6 hover:bg-gray-50 cursor-pointer"
                  onClick={() => fetchCaseDetails(caseItem.id)}
                >
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <h3 className="text-lg font-medium text-gray-900">{caseItem.title}</h3>
                      <p className="text-gray-600 mt-1">{caseItem.description}</p>
                      <div className="flex items-center mt-2 space-x-4">
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${getSeverityColor(caseItem.severity)}`}>
                          {caseItem.severity.toUpperCase()}
                        </span>
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(caseItem.status)}`}>
                          {caseItem.status.toUpperCase()}
                        </span>
                        {caseItem.assigned_to && (
                          <span className="text-sm text-gray-500">Assigned to: {caseItem.assigned_to}</span>
                        )}
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-sm text-gray-500">
                        Created: {new Date(caseItem.created_at).toLocaleDateString()}
                      </p>
                      <p className="text-sm text-gray-500">
                        Events: {caseItem.events?.length || 0}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Case Details Modal */}
      {selectedCase && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto">
            <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
              <h2 className="text-xl font-semibold">{selectedCase.title}</h2>
              <button
                onClick={() => setSelectedCase(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            
            <div className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Case Info */}
                <div>
                  <h3 className="text-lg font-semibold mb-4">Case Information</h3>
                  <div className="space-y-3">
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Status</label>
                      <select
                        value={selectedCase.status}
                        onChange={(e) => updateCaseStatus(selectedCase.id, e.target.value)}
                        className="mt-1 block w-full border border-gray-300 rounded-lg px-3 py-2"
                      >
                        <option value="open">Open</option>
                        <option value="investigating">Investigating</option>
                        <option value="resolved">Resolved</option>
                        <option value="closed">Closed</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Assignee</label>
                      <input
                        type="text"
                        value={selectedCase.assigned_to || ''}
                        onChange={(e) => assignCase(selectedCase.id, e.target.value)}
                        placeholder="Enter assignee"
                        className="mt-1 block w-full border border-gray-300 rounded-lg px-3 py-2"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Severity</label>
                      <span className={`inline-block px-2 py-1 rounded-full text-xs font-medium ${getSeverityColor(selectedCase.severity)}`}>
                        {selectedCase.severity.toUpperCase()}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Events */}
                <div>
                  <h3 className="text-lg font-semibold mb-4">Security Events ({selectedCase.events?.length || 0})</h3>
                  <div className="space-y-2 max-h-64 overflow-y-auto">
                    {selectedCase.events?.map((event, index) => (
                      <div key={index} className="bg-gray-50 p-3 rounded-lg">
                        <div className="flex justify-between items-start">
                          <div>
                            <p className="font-medium">{event.title}</p>
                            <p className="text-sm text-gray-600">{event.description}</p>
                          </div>
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${getSeverityColor(event.severity)}`}>
                            {event.severity.toUpperCase()}
                          </span>
                        </div>
                        <p className="text-xs text-gray-500 mt-1">
                          {new Date(event.timestamp).toLocaleString()}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Notes Section */}
              <div className="mt-6">
                <h3 className="text-lg font-semibold mb-4">Notes ({selectedCase.notes?.length || 0})</h3>
                <div className="space-y-3 max-h-48 overflow-y-auto">
                  {selectedCase.notes?.map((note, index) => (
                    <div key={index} className="bg-gray-50 p-3 rounded-lg">
                      <p className="text-sm">{note.note}</p>
                      <p className="text-xs text-gray-500 mt-1">
                        {note.user_id} - {new Date(note.timestamp).toLocaleString()}
                      </p>
                    </div>
                  ))}
                </div>
                
                <div className="mt-4">
                  <textarea
                    placeholder="Add a note..."
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                    rows="3"
                    onKeyPress={(e) => {
                      if (e.key === 'Enter' && e.ctrlKey) {
                        addNote(selectedCase.id, e.target.value);
                        e.target.value = '';
                      }
                    }}
                  />
                  <p className="text-xs text-gray-500 mt-1">Press Ctrl+Enter to add note</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Create Case Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4">
            <div className="px-6 py-4 border-b border-gray-200">
              <h2 className="text-xl font-semibold">Create New Case</h2>
            </div>
            
            <div className="p-6">
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Title</label>
                  <input
                    type="text"
                    value={newCase.title}
                    onChange={(e) => setNewCase({...newCase, title: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                    placeholder="Enter case title"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Description</label>
                  <textarea
                    value={newCase.description}
                    onChange={(e) => setNewCase({...newCase, description: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                    rows="3"
                    placeholder="Enter case description"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Severity</label>
                  <select
                    value={newCase.severity}
                    onChange={(e) => setNewCase({...newCase, severity: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>
              </div>
              
              <div className="flex justify-end space-x-3 mt-6">
                <button
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  onClick={createCase}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                >
                  Create Case
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default CaseManagement;
