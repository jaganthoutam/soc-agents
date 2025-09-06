import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, 
  LineChart, Line, PieChart, Pie, Cell, AreaChart, Area 
} from 'recharts';
import { 
  Shield, AlertTriangle, TrendingUp, Eye, Search, Filter, 
  Download, RefreshCw, Zap, Target, Activity, Globe 
} from 'lucide-react';
import './ThreatAnalysis.css';

const ThreatAnalysis = () => {
  const [threats, setThreats] = useState([]);
  const [threatStats, setThreatStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    timeRange: '24h',
    severity: 'all',
    threatType: 'all',
    status: 'all'
  });
  const [selectedThreat, setSelectedThreat] = useState(null);
  const [realTimeMode, setRealTimeMode] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchThreatData();
    
    // Set up real-time updates
    const interval = setInterval(() => {
      if (realTimeMode) {
        fetchThreatData();
      }
    }, 10000); // Update every 10 seconds

    return () => clearInterval(interval);
  }, [realTimeMode, filters]);

  const fetchThreatData = async () => {
    try {
      const token = localStorage.getItem('token');
      
      // Fetch threat events
      const threatsResponse = await fetch('http://localhost:8000/threats', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (threatsResponse.ok) {
        const threatsData = await threatsResponse.json();
        setThreats(threatsData);
      }

      // Fetch threat statistics
      const statsResponse = await fetch('http://localhost:8000/threats/stats', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (statsResponse.ok) {
        const statsData = await statsResponse.json();
        setThreatStats(statsData);
      }

      setLoading(false);
    } catch (error) {
      console.error('Error fetching threat data:', error);
      setLoading(false);
    }
  };

  const filteredThreats = threats.filter(threat => {
    const matchesSearch = !searchQuery || 
      threat.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      threat.description.toLowerCase().includes(searchQuery.toLowerCase());
    
    const matchesSeverity = filters.severity === 'all' || threat.severity === filters.severity;
    const matchesType = filters.threatType === 'all' || threat.threat_type === filters.threatType;
    const matchesStatus = filters.status === 'all' || threat.status === filters.status;
    
    return matchesSearch && matchesSeverity && matchesType && matchesStatus;
  });

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical': return '#dc2626';
      case 'high': return '#ea580c';
      case 'medium': return '#d97706';
      case 'low': return '#16a34a';
      default: return '#6b7280';
    }
  };

  const getThreatTypeIcon = (type) => {
    switch (type) {
      case 'malware': return <Shield className="h-4 w-4 text-red-500" />;
      case 'intrusion': return <AlertTriangle className="h-4 w-4 text-orange-500" />;
      case 'data_exfiltration': return <Download className="h-4 w-4 text-purple-500" />;
      case 'lateral_movement': return <TrendingUp className="h-4 w-4 text-blue-500" />;
      case 'phishing': return <Target className="h-4 w-4 text-yellow-500" />;
      default: return <Activity className="h-4 w-4 text-gray-500" />;
    }
  };

  const threatTypeData = threatStats?.threat_type_breakdown ? 
    Object.entries(threatStats.threat_type_breakdown).map(([name, value]) => ({
      name: name.replace('_', ' ').toUpperCase(),
      value,
      color: getSeverityColor(name)
    })) : [];

  const severityData = threatStats?.severity_breakdown ? 
    Object.entries(threatStats.severity_breakdown).map(([name, value]) => ({
      name: name.toUpperCase(),
      value,
      color: getSeverityColor(name)
    })) : [];

  const timelineData = threatStats?.timeline_data || [];

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="threat-analysis">
      {/* Header */}
      <div className="bg-white shadow-sm border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Threat Analysis</h1>
            <p className="mt-1 text-sm text-gray-500">
              Real-time threat detection and analysis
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
              onClick={fetchThreatData}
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
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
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
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Severity</label>
              <select
                value={filters.severity}
                onChange={(e) => setFilters({...filters, severity: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="all">All Severities</option>
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Threat Type</label>
              <select
                value={filters.threatType}
                onChange={(e) => setFilters({...filters, threatType: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="all">All Types</option>
                <option value="malware">Malware</option>
                <option value="intrusion">Intrusion</option>
                <option value="data_exfiltration">Data Exfiltration</option>
                <option value="lateral_movement">Lateral Movement</option>
                <option value="phishing">Phishing</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Status</label>
              <select
                value={filters.status}
                onChange={(e) => setFilters({...filters, status: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="all">All Statuses</option>
                <option value="active">Active</option>
                <option value="investigating">Investigating</option>
                <option value="contained">Contained</option>
                <option value="resolved">Resolved</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Search</label>
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search threats..."
                  className="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg"
                />
              </div>
            </div>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <Shield className="h-6 w-6 text-red-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Total Threats
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {threatStats?.total_threats || 0}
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
                  <AlertTriangle className="h-6 w-6 text-orange-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Active Threats
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {threatStats?.active_threats || 0}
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
                  <Zap className="h-6 w-6 text-yellow-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      High Risk
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {threatStats?.high_risk_threats || 0}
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
                  <TrendingUp className="h-6 w-6 text-green-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Detection Rate
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {threatStats?.detection_rate || 0}%
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Threat Types */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Threats by Type
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={threatTypeData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {threatTypeData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Severity Distribution */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Severity Distribution
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={severityData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Threat Timeline */}
        {timelineData.length > 0 && (
          <div className="bg-white shadow rounded-lg p-6 mb-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Threat Timeline
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={timelineData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip />
                <Area 
                  type="monotone" 
                  dataKey="threats" 
                  stroke="#3b82f6" 
                  fill="#3b82f6" 
                  fillOpacity={0.3}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Threats List */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">
              Detected Threats ({filteredThreats.length})
            </h3>
          </div>
          <div className="divide-y divide-gray-200">
            {filteredThreats.map((threat) => (
              <div
                key={threat.id}
                className="p-6 hover:bg-gray-50 cursor-pointer"
                onClick={() => setSelectedThreat(threat)}
              >
                <div className="flex justify-between items-start">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      {getThreatTypeIcon(threat.threat_type)}
                      <h4 className="text-lg font-medium text-gray-900">{threat.title}</h4>
                      <span 
                        className="px-2 py-1 rounded-full text-xs font-medium text-white"
                        style={{ backgroundColor: getSeverityColor(threat.severity) }}
                      >
                        {threat.severity.toUpperCase()}
                      </span>
                    </div>
                    <p className="text-gray-600 mt-1">{threat.description}</p>
                    <div className="flex items-center mt-2 space-x-4 text-sm text-gray-500">
                      <span>Type: {threat.threat_type.replace('_', ' ').toUpperCase()}</span>
                      <span>Confidence: {threat.confidence}%</span>
                      <span>Risk Score: {threat.risk_score}</span>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-gray-500">
                      {new Date(threat.timestamp).toLocaleString()}
                    </p>
                    <p className="text-sm text-gray-500">
                      Host: {threat.hostname || 'Unknown'}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Threat Details Modal */}
      {selectedThreat && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto">
            <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
              <h2 className="text-xl font-semibold">{selectedThreat.title}</h2>
              <button
                onClick={() => setSelectedThreat(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                <XCircle className="w-6 h-6" />
              </button>
            </div>
            
            <div className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h3 className="text-lg font-semibold mb-4">Threat Details</h3>
                  <div className="space-y-3">
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Type</label>
                      <p className="text-sm text-gray-900">{selectedThreat.threat_type}</p>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Severity</label>
                      <span 
                        className="inline-block px-2 py-1 rounded-full text-xs font-medium text-white"
                        style={{ backgroundColor: getSeverityColor(selectedThreat.severity) }}
                      >
                        {selectedThreat.severity.toUpperCase()}
                      </span>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Confidence</label>
                      <p className="text-sm text-gray-900">{selectedThreat.confidence}%</p>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Risk Score</label>
                      <p className="text-sm text-gray-900">{selectedThreat.risk_score}</p>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="text-lg font-semibold mb-4">Indicators</h3>
                  <div className="space-y-2">
                    {selectedThreat.indicators?.map((indicator, index) => (
                      <div key={index} className="bg-gray-50 p-3 rounded-lg">
                        <div className="flex justify-between items-start">
                          <div>
                            <p className="font-medium">{indicator.type}</p>
                            <p className="text-sm text-gray-600">{indicator.value}</p>
                          </div>
                          <span className="text-xs text-gray-500">
                            {indicator.confidence}% confidence
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-6">
                <h3 className="text-lg font-semibold mb-4">Description</h3>
                <p className="text-gray-700">{selectedThreat.description}</p>
              </div>

              {selectedThreat.recommendations && (
                <div className="mt-6">
                  <h3 className="text-lg font-semibold mb-4">Recommendations</h3>
                  <ul className="list-disc list-inside space-y-2">
                    {selectedThreat.recommendations.map((rec, index) => (
                      <li key={index} className="text-gray-700">{rec}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ThreatAnalysis;
