import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, 
  LineChart, Line, PieChart, Pie, Cell, AreaChart, Area 
} from 'recharts';
import { 
  Search, Globe, Shield, FileText, Download, RefreshCw, 
  Eye, Filter, Plus, Settings, AlertTriangle, CheckCircle, 
  Clock, TrendingUp, Activity, Zap, XCircle 
} from 'lucide-react';
import './DataEnrichment.css';

const DataEnrichment = () => {
  const [enrichmentData, setEnrichmentData] = useState(null);
  const [enrichmentHistory, setEnrichmentHistory] = useState([]);
  const [threatFeeds, setThreatFeeds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    dataType: 'all',
    source: 'all',
    timeRange: '24h',
    search: ''
  });
  const [selectedEnrichment, setSelectedEnrichment] = useState(null);
  const [showEnrichmentModal, setShowEnrichmentModal] = useState(false);
  const [enrichmentInput, setEnrichmentInput] = useState('');
  const [enrichmentType, setEnrichmentType] = useState('ip');
  const [realTimeMode, setRealTimeMode] = useState(true);

  useEffect(() => {
    fetchEnrichmentData();
    
    // Set up real-time updates
    const interval = setInterval(() => {
      if (realTimeMode) {
        fetchEnrichmentData();
      }
    }, 20000); // Update every 20 seconds

    return () => clearInterval(interval);
  }, [realTimeMode, filters]);

  const fetchEnrichmentData = async () => {
    try {
      const token = localStorage.getItem('token');
      
      // Fetch enrichment overview
      const overviewResponse = await fetch('http://localhost:8000/data-enrichment/overview', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (overviewResponse.ok) {
        const overviewData = await overviewResponse.json();
        setEnrichmentData(overviewData);
      } else {
        // Fallback data
        setEnrichmentData({
          total_enrichments: 0,
          success_rate: 0,
          avg_response_time: 0,
          data_sources: []
        });
      }

      // Fetch enrichment history
      const historyResponse = await fetch('http://localhost:8000/data-enrichment/history', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (historyResponse.ok) {
        const historyData = await historyResponse.json();
        setEnrichmentHistory(historyData);
      } else {
        setEnrichmentHistory([]);
      }

      // Fetch threat feeds
      const feedsResponse = await fetch('http://localhost:8000/data-enrichment/feeds', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (feedsResponse.ok) {
        const feedsData = await feedsResponse.json();
        setThreatFeeds(feedsData);
      }

      setLoading(false);
    } catch (error) {
      console.error('Error fetching enrichment data:', error);
      setLoading(false);
    }
  };

  const enrichData = async (input, type) => {
    try {
      let endpoint = '';
      let payload = {};

      const token = localStorage.getItem('token');
      
      switch (type) {
        case 'ip':
          endpoint = 'http://localhost:8000/data-enrichment/enrich/ip';
          payload = { ip_address: input };
          break;
        case 'domain':
          endpoint = 'http://localhost:8000/data-enrichment/enrich/domain';
          payload = { domain: input };
          break;
        case 'file_hash':
          endpoint = 'http://localhost:8000/data-enrichment/enrich/file_hash';
          payload = { file_hash: input };
          break;
        case 'comprehensive':
          endpoint = 'http://localhost:8000/data-enrichment/enrich';
          payload = { event_data: { type: 'test', value: input } };
          break;
        default:
          return;
      }

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(payload),
      });
      
      if (response.ok) {
        const result = await response.json();
        setSelectedEnrichment(result);
        setShowEnrichmentModal(true);
        fetchEnrichmentData(); // Refresh data
      }
    } catch (error) {
      console.error('Error enriching data:', error);
    }
  };

  const getDataTypeIcon = (type) => {
    switch (type) {
      case 'ip': return <Globe className="h-4 w-4 text-blue-600" />;
      case 'domain': return <Shield className="h-4 w-4 text-green-600" />;
      case 'file_hash': return <FileText className="h-4 w-4 text-purple-600" />;
      case 'comprehensive': return <Zap className="h-4 w-4 text-orange-600" />;
      default: return <Activity className="h-4 w-4 text-gray-600" />;
    }
  };

  const getRiskLevelColor = (level) => {
    switch (level) {
      case 'high': return '#ef4444';
      case 'medium': return '#f59e0b';
      case 'low': return '#10b981';
      case 'unknown': return '#6b7280';
      default: return '#6b7280';
    }
  };

  const getRiskLevelIcon = (level) => {
    switch (level) {
      case 'high': return <AlertTriangle className="h-4 w-4 text-red-600" />;
      case 'medium': return <Clock className="h-4 w-4 text-yellow-600" />;
      case 'low': return <CheckCircle className="h-4 w-4 text-green-600" />;
      case 'unknown': return <Activity className="h-4 w-4 text-gray-600" />;
      default: return <Activity className="h-4 w-4 text-gray-600" />;
    }
  };

  const filteredHistory = enrichmentHistory.filter(item => {
    const matchesType = filters.dataType === 'all' || item.data_type === filters.dataType;
    const matchesSource = filters.source === 'all' || item.source === filters.source;
    const matchesSearch = !filters.search || 
      item.input.toLowerCase().includes(filters.search.toLowerCase()) ||
      item.result?.summary?.toLowerCase().includes(filters.search.toLowerCase());
    
    return matchesType && matchesSource && matchesSearch;
  });

  const dataTypeData = enrichmentData?.data_type_breakdown ? 
    Object.entries(enrichmentData.data_type_breakdown).map(([name, value]) => ({
      name: name.toUpperCase(),
      value,
      color: getRiskLevelColor(name)
    })) : [];

  const sourceData = enrichmentData?.source_breakdown ? 
    Object.entries(enrichmentData.source_breakdown).map(([name, value]) => ({
      name: name.toUpperCase(),
      value,
      color: '#3b82f6'
    })) : [];

  const timelineData = enrichmentData?.timeline_data || [];

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="data-enrichment">
      {/* Header */}
      <div className="bg-white shadow-sm border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Data Enrichment</h1>
            <p className="mt-1 text-sm text-gray-500">
              Threat intelligence enrichment and data analysis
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
              onClick={fetchEnrichmentData}
              className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center"
            >
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh
            </button>
          </div>
        </div>
      </div>

      <div className="p-6">
        {/* Quick Enrichment */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Quick Enrichment</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Data Type</label>
              <select
                value={enrichmentType}
                onChange={(e) => setEnrichmentType(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="ip">IP Address</option>
                <option value="domain">Domain</option>
                <option value="file_hash">File Hash</option>
                <option value="comprehensive">Comprehensive</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-2">Input</label>
              <div className="flex">
                <input
                  type="text"
                  value={enrichmentInput}
                  onChange={(e) => setEnrichmentInput(e.target.value)}
                  placeholder="Enter IP, domain, or hash..."
                  className="flex-1 border border-gray-300 rounded-l-lg px-3 py-2"
                />
                <button
                  onClick={() => enrichData(enrichmentInput, enrichmentType)}
                  disabled={!enrichmentInput}
                  className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white px-4 py-2 rounded-r-lg flex items-center"
                >
                  <Search className="h-4 w-4 mr-2" />
                  Enrich
                </button>
              </div>
            </div>
            <div className="flex items-end">
              <button
                onClick={() => {
                  setEnrichmentInput('');
                  setEnrichmentType('ip');
                }}
                className="w-full bg-gray-300 hover:bg-gray-400 text-gray-800 px-4 py-2 rounded-lg"
              >
                Clear
              </button>
            </div>
          </div>
        </div>

        {/* Filters */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Data Type</label>
              <select
                value={filters.dataType}
                onChange={(e) => setFilters({...filters, dataType: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="all">All Types</option>
                <option value="ip">IP Address</option>
                <option value="domain">Domain</option>
                <option value="file_hash">File Hash</option>
                <option value="comprehensive">Comprehensive</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Source</label>
              <select
                value={filters.source}
                onChange={(e) => setFilters({...filters, source: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="all">All Sources</option>
                <option value="virustotal">VirusTotal</option>
                <option value="crowdstrike">CrowdStrike</option>
                <option value="internal">Internal</option>
                <option value="external">External</option>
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
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Search</label>
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
                <input
                  type="text"
                  value={filters.search}
                  onChange={(e) => setFilters({...filters, search: e.target.value})}
                  placeholder="Search enrichments..."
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
                  <Search className="h-6 w-6 text-blue-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Total Enrichments
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {enrichmentData?.total_enrichments || 0}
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
                  <Shield className="h-6 w-6 text-green-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      High Risk Items
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {enrichmentData?.high_risk_items || 0}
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
                  <Globe className="h-6 w-6 text-purple-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Active Feeds
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {threatFeeds.length}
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
                  <TrendingUp className="h-6 w-6 text-orange-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Success Rate
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {enrichmentData?.success_rate || 0}%
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Data Type Distribution */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Enrichment by Data Type
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={dataTypeData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {dataTypeData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Source Distribution */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Enrichment by Source
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={sourceData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Threat Intelligence Feeds */}
        <div className="bg-white shadow rounded-lg mb-6">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">
              Threat Intelligence Feeds ({threatFeeds.length})
            </h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 p-6">
            {threatFeeds.map((feed) => (
              <div
                key={feed.id}
                className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center space-x-3 mb-3">
                  <Globe className="h-6 w-6 text-blue-600" />
                  <h4 className="text-lg font-medium text-gray-900">{feed.name}</h4>
                  <span 
                    className={`px-2 py-1 rounded-full text-xs font-medium text-white ${
                      feed.status === 'active' ? 'bg-green-600' : 'bg-gray-600'
                    }`}
                  >
                    {feed.status.toUpperCase()}
                  </span>
                </div>
                <p className="text-gray-600 text-sm mb-4">{feed.description}</p>
                <div className="flex items-center justify-between text-sm text-gray-500">
                  <span>Last Update: {new Date(feed.last_update).toLocaleString()}</span>
                  <span>Items: {feed.item_count || 0}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Enrichment History */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">
              Enrichment History ({filteredHistory.length})
            </h3>
          </div>
          <div className="divide-y divide-gray-200">
            {filteredHistory.map((item) => (
              <div
                key={item.id}
                className="p-6 hover:bg-gray-50 cursor-pointer"
                onClick={() => {
                  setSelectedEnrichment(item);
                  setShowEnrichmentModal(true);
                }}
              >
                <div className="flex justify-between items-start">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      {getDataTypeIcon(item.data_type)}
                      <h4 className="text-lg font-medium text-gray-900">{item.input}</h4>
                      <span 
                        className="px-2 py-1 rounded-full text-xs font-medium text-white"
                        style={{ backgroundColor: getRiskLevelColor(item.risk_level) }}
                      >
                        {item.risk_level?.toUpperCase() || 'UNKNOWN'}
                      </span>
                    </div>
                    <p className="text-gray-600 mt-1">{item.result?.summary || 'No summary available'}</p>
                    <div className="flex items-center mt-2 space-x-4 text-sm text-gray-500">
                      <span>Type: {item.data_type.toUpperCase()}</span>
                      <span>Source: {item.source.toUpperCase()}</span>
                      <span>Confidence: {item.confidence || 0}%</span>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-gray-500">
                      {new Date(item.timestamp).toLocaleString()}
                    </p>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedEnrichment(item);
                        setShowEnrichmentModal(true);
                      }}
                      className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded text-sm flex items-center mt-2"
                    >
                      <Eye className="h-4 w-4 mr-1" />
                      View
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Enrichment Details Modal */}
      {showEnrichmentModal && selectedEnrichment && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto">
            <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
              <h2 className="text-xl font-semibold">Enrichment Details</h2>
              <button
                onClick={() => {
                  setShowEnrichmentModal(false);
                  setSelectedEnrichment(null);
                }}
                className="text-gray-400 hover:text-gray-600"
              >
                <XCircle className="w-6 h-6" />
              </button>
            </div>
            
            <div className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h3 className="text-lg font-semibold mb-4">Input Information</h3>
                  <div className="space-y-3">
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Input</label>
                      <p className="text-sm text-gray-900 font-mono">{selectedEnrichment.input}</p>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Data Type</label>
                      <p className="text-sm text-gray-900">{selectedEnrichment.data_type?.toUpperCase()}</p>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Source</label>
                      <p className="text-sm text-gray-900">{selectedEnrichment.source?.toUpperCase()}</p>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Risk Level</label>
                      <span 
                        className="inline-block px-2 py-1 rounded-full text-xs font-medium text-white"
                        style={{ backgroundColor: getRiskLevelColor(selectedEnrichment.risk_level) }}
                      >
                        {selectedEnrichment.risk_level?.toUpperCase() || 'UNKNOWN'}
                      </span>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700">Confidence</label>
                      <p className="text-sm text-gray-900">{selectedEnrichment.confidence || 0}%</p>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="text-lg font-semibold mb-4">Enrichment Results</h3>
                  {selectedEnrichment.result ? (
                    <div className="space-y-3">
                      {Object.entries(selectedEnrichment.result).map(([key, value]) => (
                        <div key={key}>
                          <label className="block text-sm font-medium text-gray-700">
                            {key.replace('_', ' ').toUpperCase()}
                          </label>
                          <p className="text-sm text-gray-900">
                            {typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value)}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-gray-500">No enrichment results available</p>
                  )}
                </div>
              </div>

              {selectedEnrichment.indicators && (
                <div className="mt-6">
                  <h3 className="text-lg font-semibold mb-4">Threat Indicators</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {selectedEnrichment.indicators.map((indicator, index) => (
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
              )}

              {selectedEnrichment.recommendations && (
                <div className="mt-6">
                  <h3 className="text-lg font-semibold mb-4">Recommendations</h3>
                  <ul className="list-disc list-inside space-y-2">
                    {selectedEnrichment.recommendations.map((rec, index) => (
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

export default DataEnrichment;
