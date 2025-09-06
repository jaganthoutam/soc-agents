import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, 
  LineChart, Line, PieChart, Pie, Cell, AreaChart, Area 
} from 'recharts';
import { 
  Play, Pause, Square, RotateCcw, Settings, Eye, 
  Clock, CheckCircle, AlertTriangle, Zap, Users, 
  Activity, Target, Shield, RefreshCw 
} from 'lucide-react';
import './IncidentResponse.css';

const IncidentResponse = () => {
  const [responses, setResponses] = useState([]);
  const [playbooks, setPlaybooks] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    status: 'all',
    playbook: 'all',
    timeRange: '24h'
  });
  const [selectedResponse, setSelectedResponse] = useState(null);
  const [selectedPlaybook, setSelectedPlaybook] = useState(null);
  const [realTimeMode, setRealTimeMode] = useState(true);

  useEffect(() => {
    fetchData();
    
    // Set up real-time updates
    const interval = setInterval(() => {
      if (realTimeMode) {
        fetchData();
      }
    }, 15000); // Update every 15 seconds

    return () => clearInterval(interval);
  }, [realTimeMode, filters]);

  const fetchData = async () => {
    try {
      const token = localStorage.getItem('token');
      
      // Fetch active responses
      const responsesResponse = await fetch('http://localhost:8000/responses', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (responsesResponse.ok) {
        const responsesData = await responsesResponse.json();
        setResponses(responsesData);
      } else {
        // Fallback data
        setResponses([]);
      }

      // Fetch playbooks
      const playbooksResponse = await fetch('http://localhost:8000/playbooks', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (playbooksResponse.ok) {
        const playbooksData = await playbooksResponse.json();
        setPlaybooks(playbooksData);
      }

      // Fetch statistics
      const statsResponse = await fetch('http://localhost:8000/incident-response/stats', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (statsResponse.ok) {
        const statsData = await statsResponse.json();
        setStats(statsData);
      }

      setLoading(false);
    } catch (error) {
      console.error('Error fetching incident response data:', error);
      setLoading(false);
    }
  };

  const filteredResponses = responses.filter(response => {
    const matchesStatus = filters.status === 'all' || response.status === filters.status;
    const matchesPlaybook = filters.playbook === 'all' || response.playbook_id === filters.playbook;
    return matchesStatus && matchesPlaybook;
  });

  const getStatusColor = (status) => {
    switch (status) {
      case 'running': return '#3b82f6';
      case 'completed': return '#10b981';
      case 'failed': return '#ef4444';
      case 'paused': return '#f59e0b';
      case 'cancelled': return '#6b7280';
      default: return '#6b7280';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'running': return <Play className="h-4 w-4 text-blue-600" />;
      case 'completed': return <CheckCircle className="h-4 w-4 text-green-600" />;
      case 'failed': return <AlertTriangle className="h-4 w-4 text-red-600" />;
      case 'paused': return <Pause className="h-4 w-4 text-yellow-600" />;
      case 'cancelled': return <Square className="h-4 w-4 text-gray-600" />;
      default: return <Clock className="h-4 w-4 text-gray-600" />;
    }
  };

  const executePlaybook = async (playbookId, eventData) => {
    try {
      const response = await fetch(`http://localhost:8002/playbooks/${playbookId}/trigger`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(eventData),
      });
      
      if (response.ok) {
        const result = await response.json();
        console.log('Playbook executed:', result);
        fetchData(); // Refresh data
      }
    } catch (error) {
      console.error('Error executing playbook:', error);
    }
  };

  const pauseResponse = async (responseId) => {
    try {
      const response = await fetch(`http://localhost:8002/responses/${responseId}/pause`, {
        method: 'POST',
      });
      
      if (response.ok) {
        fetchData(); // Refresh data
      }
    } catch (error) {
      console.error('Error pausing response:', error);
    }
  };

  const resumeResponse = async (responseId) => {
    try {
      const response = await fetch(`http://localhost:8002/responses/${responseId}/resume`, {
        method: 'POST',
      });
      
      if (response.ok) {
        fetchData(); // Refresh data
      }
    } catch (error) {
      console.error('Error resuming response:', error);
    }
  };

  const cancelResponse = async (responseId) => {
    try {
      const response = await fetch(`http://localhost:8002/responses/${responseId}/cancel`, {
        method: 'POST',
      });
      
      if (response.ok) {
        fetchData(); // Refresh data
      }
    } catch (error) {
      console.error('Error cancelling response:', error);
    }
  };

  const statusData = stats?.status_breakdown ? 
    Object.entries(stats.status_breakdown).map(([name, value]) => ({
      name: name.toUpperCase(),
      value,
      color: getStatusColor(name)
    })) : [];

  const playbookData = stats?.playbook_usage ? 
    Object.entries(stats.playbook_usage).map(([name, value]) => ({
      name: name.replace('_', ' ').toUpperCase(),
      value,
      color: '#3b82f6'
    })) : [];

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="incident-response">
      {/* Header */}
      <div className="bg-white shadow-sm border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Incident Response</h1>
            <p className="mt-1 text-sm text-gray-500">
              Automated response workflows and playbook management
            </p>
          </div>
          <div className="flex items-center space-x-4">
            <div className="flex items-center">
              <input
                type="checkbox"
                id="real-time"
                checked={realTimeMode}
                onChange={(e) => setRealTimeMode(e.target.checked)}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <label htmlFor="real-time" className="ml-2 text-sm text-gray-700">
                Real-time
              </label>
            </div>
            <button
              onClick={fetchData}
              className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center"
            >
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh
            </button>
          </div>
        </div>
      </div>

      <div className="p-6">
        {/* Filters */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Status</label>
              <select
                value={filters.status}
                onChange={(e) => setFilters({...filters, status: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="all">All Statuses</option>
                <option value="running">Running</option>
                <option value="completed">Completed</option>
                <option value="failed">Failed</option>
                <option value="paused">Paused</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Playbook</label>
              <select
                value={filters.playbook}
                onChange={(e) => setFilters({...filters, playbook: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="all">All Playbooks</option>
                {playbooks.map(playbook => (
                  <option key={playbook.id} value={playbook.id}>{playbook.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Time Range</label>
              <select
                value={filters.timeRange}
                onChange={(e) => setFilters({...filters, timeRange: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="1h">Last Hour</option>
                <option value="24h">Last 24 Hours</option>
                <option value="7d">Last 7 Days</option>
                <option value="30d">Last 30 Days</option>
              </select>
            </div>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <Activity className="h-6 w-6 text-blue-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Active Responses
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {stats?.active_responses || 0}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <CheckCircle className="h-6 w-6 text-green-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Completed
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {stats?.completed_responses || 0}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <Target className="h-6 w-6 text-purple-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Available Playbooks
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {playbooks.length}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <Clock className="h-6 w-6 text-orange-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Avg Response Time
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {stats?.avg_response_time || 0}m
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Response Status */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Response Status Distribution
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={statusData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {statusData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Playbook Usage */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Playbook Usage
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={playbookData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Active Responses */}
        <div className="bg-white shadow rounded-lg mb-6">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">
              Active Responses ({filteredResponses.length})
            </h3>
          </div>
          <div className="divide-y divide-gray-200">
            {filteredResponses.map((response) => (
              <div
                key={response.id}
                className="p-6 hover:bg-gray-50 cursor-pointer"
                onClick={() => setSelectedResponse(response)}
              >
                <div className="flex justify-between items-start">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      {getStatusIcon(response.status)}
                      <h4 className="text-lg font-medium text-gray-900">{response.playbook_name}</h4>
                      <span 
                        className="px-2 py-1 rounded-full text-xs font-medium text-white"
                        style={{ backgroundColor: getStatusColor(response.status) }}
                      >
                        {response.status.toUpperCase()}
                      </span>
                    </div>
                    <p className="text-gray-600 mt-1">Response ID: {response.id}</p>
                    <div className="flex items-center mt-2 space-x-4 text-sm text-gray-500">
                      <span>Started: {new Date(response.started_at).toLocaleString()}</span>
                      <span>Progress: {response.progress}%</span>
                      <span>Steps: {response.completed_steps}/{response.total_steps}</span>
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
                    {response.status === 'running' && (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          pauseResponse(response.id);
                        }}
                        className="bg-yellow-600 hover:bg-yellow-700 text-white px-3 py-1 rounded text-sm"
                      >
                        <Pause className="h-4 w-4" />
                      </button>
                    )}
                    {response.status === 'paused' && (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          resumeResponse(response.id);
                        }}
                        className="bg-green-600 hover:bg-green-700 text-white px-3 py-1 rounded text-sm"
                      >
                        <Play className="h-4 w-4" />
                      </button>
                    )}
                    {(response.status === 'running' || response.status === 'paused') && (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          cancelResponse(response.id);
                        }}
                        className="bg-red-600 hover:bg-red-700 text-white px-3 py-1 rounded text-sm"
                      >
                        <Square className="h-4 w-4" />
                      </button>
                    )}
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedResponse(response);
                      }}
                      className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded text-sm"
                    >
                      <Eye className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Available Playbooks */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">
              Available Playbooks ({playbooks.length})
            </h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 p-6">
            {playbooks.map((playbook) => (
              <div
                key={playbook.id}
                className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center space-x-3 mb-3">
                  <Shield className="h-6 w-6 text-blue-600" />
                  <h4 className="text-lg font-medium text-gray-900">{playbook.name}</h4>
                </div>
                <p className="text-gray-600 text-sm mb-4">{playbook.description}</p>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-500">
                    {playbook.steps?.length || 0} steps
                  </span>
                  <button
                    onClick={() => executePlaybook(playbook.id, {
                      event_type: 'test',
                      severity: 'medium',
                      title: 'Test Event',
                      description: 'Manual playbook execution test'
                    })}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm flex items-center"
                  >
                    <Play className="h-4 w-4 mr-2" />
                    Execute
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Response Details Modal */}
      {selectedResponse && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto">
            <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
              <h2 className="text-xl font-semibold">{selectedResponse.playbook_name}</h2>
              <button
                onClick={() => setSelectedResponse(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                <XCircle className="w-6 h-6" />
              </button>
            </div>
            
            <div className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h3 className="text-lg font-semibold mb-4">Response Details</h3>
                  <div className="space-y-3">
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Status</label>
                      <span 
                        className="inline-block px-2 py-1 rounded-full text-xs font-medium text-white"
                        style={{ backgroundColor: getStatusColor(selectedResponse.status) }}
                      >
                        {selectedResponse.status.toUpperCase()}
                      </span>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Progress</label>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-blue-600 h-2 rounded-full" 
                          style={{ width: `${selectedResponse.progress}%` }}
                        ></div>
                      </div>
                      <p className="text-sm text-gray-500 mt-1">{selectedResponse.progress}% complete</p>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Started</label>
                      <p className="text-sm text-gray-900">{new Date(selectedResponse.started_at).toLocaleString()}</p>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Steps</label>
                      <p className="text-sm text-gray-900">{selectedResponse.completed_steps}/{selectedResponse.total_steps}</p>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="text-lg font-semibold mb-4">Actions</h3>
                  <div className="space-y-2">
                    {selectedResponse.status === 'running' && (
                      <button
                        onClick={() => {
                          pauseResponse(selectedResponse.id);
                          setSelectedResponse(null);
                        }}
                        className="w-full bg-yellow-600 hover:bg-yellow-700 text-white px-4 py-2 rounded text-sm flex items-center justify-center"
                      >
                        <Pause className="h-4 w-4 mr-2" />
                        Pause Response
                      </button>
                    )}
                    {selectedResponse.status === 'paused' && (
                      <button
                        onClick={() => {
                          resumeResponse(selectedResponse.id);
                          setSelectedResponse(null);
                        }}
                        className="w-full bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded text-sm flex items-center justify-center"
                      >
                        <Play className="h-4 w-4 mr-2" />
                        Resume Response
                      </button>
                    )}
                    {(selectedResponse.status === 'running' || selectedResponse.status === 'paused') && (
                      <button
                        onClick={() => {
                          cancelResponse(selectedResponse.id);
                          setSelectedResponse(null);
                        }}
                        className="w-full bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded text-sm flex items-center justify-center"
                      >
                        <Square className="h-4 w-4 mr-2" />
                        Cancel Response
                      </button>
                    )}
                  </div>
                </div>
              </div>

              {selectedResponse.steps && (
                <div className="mt-6">
                  <h3 className="text-lg font-semibold mb-4">Execution Steps</h3>
                  <div className="space-y-2">
                    {selectedResponse.steps.map((step, index) => (
                      <div key={index} className="flex items-center space-x-3 p-3 bg-gray-50 rounded-lg">
                        <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-medium ${
                          step.status === 'completed' ? 'bg-green-100 text-green-800' :
                          step.status === 'running' ? 'bg-blue-100 text-blue-800' :
                          step.status === 'failed' ? 'bg-red-100 text-red-800' :
                          'bg-gray-100 text-gray-800'
                        }`}>
                          {index + 1}
                        </div>
                        <div className="flex-1">
                          <p className="font-medium">{step.name}</p>
                          <p className="text-sm text-gray-600">{step.description}</p>
                        </div>
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                          step.status === 'completed' ? 'bg-green-100 text-green-800' :
                          step.status === 'running' ? 'bg-blue-100 text-blue-800' :
                          step.status === 'failed' ? 'bg-red-100 text-red-800' :
                          'bg-gray-100 text-gray-800'
                        }`}>
                          {step.status.toUpperCase()}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default IncidentResponse;
