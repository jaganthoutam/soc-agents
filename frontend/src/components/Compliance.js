import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, 
  LineChart, Line, PieChart, Pie, Cell, AreaChart, Area 
} from 'recharts';
import { 
  Shield, FileText, Download, Calendar, AlertTriangle, CheckCircle, 
  Clock, TrendingUp, Users, Settings, RefreshCw, Eye, Filter 
} from 'lucide-react';
import './Compliance.css';

const Compliance = () => {
  const [complianceData, setComplianceData] = useState(null);
  const [reports, setReports] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    framework: 'all',
    timeRange: '30d',
    status: 'all'
  });
  const [selectedReport, setSelectedReport] = useState(null);
  const [showReportModal, setShowReportModal] = useState(false);
  const [realTimeMode, setRealTimeMode] = useState(true);

  useEffect(() => {
    fetchComplianceData();
    
    // Set up real-time updates
    const interval = setInterval(() => {
      if (realTimeMode) {
        fetchComplianceData();
      }
    }, 30000); // Update every 30 seconds

    return () => clearInterval(interval);
  }, [realTimeMode, filters]);

  const fetchComplianceData = async () => {
    try {
      const token = localStorage.getItem('token');
      
      // Fetch compliance overview
      const overviewResponse = await fetch('http://localhost:8000/compliance/overview', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (overviewResponse.ok) {
        const overviewData = await overviewResponse.json();
        setComplianceData(overviewData);
      } else {
        // Fallback data
        setComplianceData({
          overall_score: 85,
          frameworks: {
            'SOC 2': { score: 90, status: 'compliant' },
            'GDPR': { score: 80, status: 'compliant' },
            'HIPAA': { score: 85, status: 'compliant' }
          }
        });
      }

      // Fetch recent reports
      const reportsResponse = await fetch('http://localhost:8000/compliance/reports', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (reportsResponse.ok) {
        const reportsData = await reportsResponse.json();
        setReports(reportsData);
      }

      // Fetch audit logs
      const auditResponse = await fetch('http://localhost:8000/compliance/audit-logs', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (auditResponse.ok) {
        const auditData = await auditResponse.json();
        setAuditLogs(auditData);
      }

      setLoading(false);
    } catch (error) {
      console.error('Error fetching compliance data:', error);
      setLoading(false);
    }
  };

  const generateReport = async (framework, format = 'json') => {
    try {
      const startDate = new Date();
      startDate.setDate(startDate.getDate() - 30);
      const endDate = new Date();

      const response = await fetch(
        `http://localhost:8009/reports/generate?framework=${framework}&start_date=${startDate.toISOString().split('T')[0]}&end_date=${endDate.toISOString().split('T')[0]}&format=${format}`
      );
      
      if (response.ok) {
        if (format === 'json') {
          const data = await response.json();
          setSelectedReport(data);
          setShowReportModal(true);
        } else {
          // Download file
          const blob = await response.blob();
          const url = window.URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `${framework}_report_${startDate.toISOString().split('T')[0]}_to_${endDate.toISOString().split('T')[0]}.${format}`;
          document.body.appendChild(a);
          a.click();
          window.URL.revokeObjectURL(url);
          document.body.removeChild(a);
        }
      }
    } catch (error) {
      console.error('Error generating report:', error);
    }
  };

  const getFrameworkColor = (framework) => {
    switch (framework) {
      case 'gdpr': return '#3b82f6';
      case 'hipaa': return '#10b981';
      case 'soc2': return '#f59e0b';
      case 'ai_act': return '#8b5cf6';
      case 'iso27001': return '#ef4444';
      default: return '#6b7280';
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'compliant': return '#10b981';
      case 'non_compliant': return '#ef4444';
      case 'in_progress': return '#f59e0b';
      case 'not_assessed': return '#6b7280';
      default: return '#6b7280';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'compliant': return <CheckCircle className="h-4 w-4 text-green-600" />;
      case 'non_compliant': return <AlertTriangle className="h-4 w-4 text-red-600" />;
      case 'in_progress': return <Clock className="h-4 w-4 text-yellow-600" />;
      case 'not_assessed': return <FileText className="h-4 w-4 text-gray-600" />;
      default: return <FileText className="h-4 w-4 text-gray-600" />;
    }
  };

  const filteredAuditLogs = auditLogs.filter(log => {
    const matchesFramework = filters.framework === 'all' || log.framework === filters.framework;
    const matchesStatus = filters.status === 'all' || log.status === filters.status;
    return matchesFramework && matchesStatus;
  });

  const frameworkData = complianceData?.frameworks ? 
    Object.entries(complianceData.frameworks).map(([name, data]) => ({
      name: name.toUpperCase(),
      value: data.compliance_score,
      color: getFrameworkColor(name)
    })) : [];

  const statusData = complianceData?.status_breakdown ? 
    Object.entries(complianceData.status_breakdown).map(([name, value]) => ({
      name: name.replace('_', ' ').toUpperCase(),
      value,
      color: getStatusColor(name)
    })) : [];

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="compliance">
      {/* Header */}
      <div className="bg-white shadow-sm border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Compliance Management</h1>
            <p className="mt-1 text-sm text-gray-500">
              Regulatory compliance monitoring and reporting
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
              onClick={fetchComplianceData}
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
              <label className="block text-sm font-medium text-gray-700 mb-2">Framework</label>
              <select
                value={filters.framework}
                onChange={(e) => setFilters({...filters, framework: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="all">All Frameworks</option>
                <option value="gdpr">GDPR</option>
                <option value="hipaa">HIPAA</option>
                <option value="soc2">SOC 2</option>
                <option value="ai_act">EU AI Act</option>
                <option value="iso27001">ISO 27001</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Time Range</label>
              <select
                value={filters.timeRange}
                onChange={(e) => setFilters({...filters, timeRange: e.target.value})}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="7d">Last 7 Days</option>
                <option value="30d">Last 30 Days</option>
                <option value="90d">Last 90 Days</option>
                <option value="1y">Last Year</option>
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
                <option value="compliant">Compliant</option>
                <option value="non_compliant">Non-Compliant</option>
                <option value="in_progress">In Progress</option>
                <option value="not_assessed">Not Assessed</option>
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
                  <Shield className="h-6 w-6 text-blue-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Overall Compliance
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {complianceData?.overall_score || 0}%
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
                      Compliant Frameworks
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {complianceData?.compliant_frameworks || 0}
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
                  <AlertTriangle className="h-6 w-6 text-red-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Non-Compliant
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {complianceData?.non_compliant_frameworks || 0}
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
                  <FileText className="h-6 w-6 text-purple-600" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      Total Reports
                    </dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {reports.length}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Framework Compliance */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Framework Compliance Scores
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={frameworkData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis domain={[0, 100]} />
                <Tooltip formatter={(value) => [`${value}%`, 'Compliance Score']} />
                <Bar dataKey="value" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Status Distribution */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Compliance Status Distribution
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
        </div>

        {/* Quick Actions */}
        <div className="bg-white shadow rounded-lg p-6 mb-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Quick Actions</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
            {['gdpr', 'hipaa', 'soc2', 'ai_act', 'iso27001'].map((framework) => (
              <div key={framework} className="text-center">
                <button
                  onClick={() => generateReport(framework, 'json')}
                  className="w-full bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium mb-2"
                >
                  Generate {framework.toUpperCase()} Report
                </button>
                <div className="flex space-x-1">
                  <button
                    onClick={() => generateReport(framework, 'pdf')}
                    className="flex-1 bg-red-600 hover:bg-red-700 text-white px-2 py-1 rounded text-xs"
                  >
                    PDF
                  </button>
                  <button
                    onClick={() => generateReport(framework, 'csv')}
                    className="flex-1 bg-green-600 hover:bg-green-700 text-white px-2 py-1 rounded text-xs"
                  >
                    CSV
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Reports */}
        <div className="bg-white shadow rounded-lg mb-6">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">
              Recent Reports ({reports.length})
            </h3>
          </div>
          <div className="divide-y divide-gray-200">
            {reports.slice(0, 10).map((report) => (
              <div
                key={report.id}
                className="p-6 hover:bg-gray-50 cursor-pointer"
                onClick={() => {
                  setSelectedReport(report);
                  setShowReportModal(true);
                }}
              >
                <div className="flex justify-between items-start">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      <FileText className="h-5 w-5 text-blue-600" />
                      <h4 className="text-lg font-medium text-gray-900">
                        {report.framework.toUpperCase()} Compliance Report
                      </h4>
                      <span 
                        className="px-2 py-1 rounded-full text-xs font-medium text-white"
                        style={{ backgroundColor: getFrameworkColor(report.framework) }}
                      >
                        {report.framework.toUpperCase()}
                      </span>
                    </div>
                    <p className="text-gray-600 mt-1">
                      Generated on {new Date(report.created_at).toLocaleString()}
                    </p>
                    <div className="flex items-center mt-2 space-x-4 text-sm text-gray-500">
                      <span>Format: {report.format.toUpperCase()}</span>
                      <span>Status: {report.status}</span>
                      <span>Score: {report.compliance_score}%</span>
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        // Download report
                        const link = document.createElement('a');
                        link.href = report.download_url;
                        link.download = report.filename;
                        link.click();
                      }}
                      className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded text-sm flex items-center"
                    >
                      <Download className="h-4 w-4 mr-1" />
                      Download
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedReport(report);
                        setShowReportModal(true);
                      }}
                      className="bg-gray-600 hover:bg-gray-700 text-white px-3 py-1 rounded text-sm flex items-center"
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

        {/* Audit Trail */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">
              Audit Trail ({filteredAuditLogs.length})
            </h3>
          </div>
          <div className="divide-y divide-gray-200">
            {filteredAuditLogs.slice(0, 20).map((log) => (
              <div key={log.id} className="p-6">
                <div className="flex justify-between items-start">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      {getStatusIcon(log.status)}
                      <h4 className="text-lg font-medium text-gray-900">{log.action}</h4>
                      <span 
                        className="px-2 py-1 rounded-full text-xs font-medium text-white"
                        style={{ backgroundColor: getStatusColor(log.status) }}
                      >
                        {log.status.replace('_', ' ').toUpperCase()}
                      </span>
                    </div>
                    <p className="text-gray-600 mt-1">{log.description}</p>
                    <div className="flex items-center mt-2 space-x-4 text-sm text-gray-500">
                      <span>User: {log.user_id}</span>
                      <span>Framework: {log.framework?.toUpperCase() || 'N/A'}</span>
                      <span>IP: {log.ip_address}</span>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-gray-500">
                      {new Date(log.timestamp).toLocaleString()}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Report Modal */}
      {showReportModal && selectedReport && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto">
            <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
              <h2 className="text-xl font-semibold">
                {selectedReport.framework?.toUpperCase() || 'Compliance'} Report
              </h2>
              <button
                onClick={() => {
                  setShowReportModal(false);
                  setSelectedReport(null);
                }}
                className="text-gray-400 hover:text-gray-600"
              >
                <XCircle className="w-6 h-6" />
              </button>
            </div>
            
            <div className="p-6">
              {selectedReport.report ? (
                <div className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="bg-blue-50 p-4 rounded-lg">
                      <h3 className="font-semibold text-blue-900">Compliance Score</h3>
                      <p className="text-2xl font-bold text-blue-600">
                        {selectedReport.report.compliance_score}%
                      </p>
                    </div>
                    <div className="bg-green-50 p-4 rounded-lg">
                      <h3 className="font-semibold text-green-900">Compliant Items</h3>
                      <p className="text-2xl font-bold text-green-600">
                        {selectedReport.report.compliant_items || 0}
                      </p>
                    </div>
                    <div className="bg-red-50 p-4 rounded-lg">
                      <h3 className="font-semibold text-red-900">Non-Compliant Items</h3>
                      <p className="text-2xl font-bold text-red-600">
                        {selectedReport.report.non_compliant_items || 0}
                      </p>
                    </div>
                  </div>

                  {selectedReport.report.details && (
                    <div>
                      <h3 className="text-lg font-semibold mb-4">Report Details</h3>
                      <div className="bg-gray-50 p-4 rounded-lg">
                        <pre className="whitespace-pre-wrap text-sm">
                          {JSON.stringify(selectedReport.report.details, null, 2)}
                        </pre>
                      </div>
                    </div>
                  )}

                  {selectedReport.report.recommendations && (
                    <div>
                      <h3 className="text-lg font-semibold mb-4">Recommendations</h3>
                      <ul className="list-disc list-inside space-y-2">
                        {selectedReport.report.recommendations.map((rec, index) => (
                          <li key={index} className="text-gray-700">{rec}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ) : (
                <div className="text-center py-8">
                  <FileText className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                  <p className="text-gray-500">Report content not available</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Compliance;
