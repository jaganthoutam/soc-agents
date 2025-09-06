import React, { useState, useEffect, useCallback } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line, PieChart, Pie, Cell, AreaChart, Area } from 'recharts';
import { TrendingUp, TrendingDown, Users, Shield, AlertTriangle, Activity, Download, Calendar, Clock, FileText } from 'lucide-react';
import './Analytics.css';

const Analytics = () => {
  const [timeRange, setTimeRange] = useState('7d');
  const [loading, setLoading] = useState(false);
  const [analyticsData, setAnalyticsData] = useState({
    overview: {
      totalEvents: 0,
      threatsDetected: 0,
      casesResolved: 0,
      avgResponseTime: 0
    },
    threatTrends: [],
    topThreats: [],
    caseStatus: [],
    responseTime: [],
    userActivity: [],
    complianceScore: 0
  });

  const fetchAnalyticsData = useCallback(async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      
      // Fetch all analytics data from API
      const [
        overviewResponse,
        threatTrendsResponse,
        topThreatsResponse,
        caseStatusResponse,
        responseTimeResponse,
        userActivityResponse,
        complianceScoreResponse
      ] = await Promise.all([
        fetch(`http://localhost:8000/analytics/overview`, {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        fetch(`http://localhost:8000/analytics/threat-trends?timeRange=${timeRange}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        fetch(`http://localhost:8000/analytics/top-threats`, {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        fetch(`http://localhost:8000/analytics/case-status`, {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        fetch(`http://localhost:8000/analytics/response-time?timeRange=${timeRange}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        fetch(`http://localhost:8000/analytics/user-activity?timeRange=${timeRange}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        fetch(`http://localhost:8000/analytics/compliance-score`, {
          headers: { 'Authorization': `Bearer ${token}` }
        })
      ]);

      const overview = overviewResponse.ok ? await overviewResponse.json() : {
        totalEvents: 0,
        threatsDetected: 0,
        casesResolved: 0,
        avgResponseTime: 0
      };

      const threatTrends = threatTrendsResponse.ok ? await threatTrendsResponse.json() : [];
      const topThreats = topThreatsResponse.ok ? await topThreatsResponse.json() : [];
      const caseStatus = caseStatusResponse.ok ? await caseStatusResponse.json() : [];
      const responseTime = responseTimeResponse.ok ? await responseTimeResponse.json() : [];
      const userActivity = userActivityResponse.ok ? await userActivityResponse.json() : [];
      const complianceScore = complianceScoreResponse.ok ? await complianceScoreResponse.json() : 0;

      setAnalyticsData({
        overview,
        threatTrends,
        topThreats,
        caseStatus,
        responseTime,
        userActivity,
        complianceScore
      });
    } catch (error) {
      console.error('Error fetching analytics:', error);
      // Set empty data on error
      setAnalyticsData({
        overview: {
          totalEvents: 0,
          threatsDetected: 0,
          casesResolved: 0,
          avgResponseTime: 0
        },
        threatTrends: [],
        topThreats: [],
        caseStatus: [],
        responseTime: [],
        userActivity: [],
        complianceScore: 0
      });
    } finally {
      setLoading(false);
    }
  }, [timeRange]);

  useEffect(() => {
    fetchAnalyticsData();
  }, [fetchAnalyticsData]);



  const exportReport = () => {
    const dataStr = JSON.stringify(analyticsData, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `analytics-report-${timeRange}.json`;
    link.click();
  };

  if (loading) {
    return (
      <div className="analytics-container">
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="analytics-container">
      <div className="analytics-header">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Analytics Dashboard</h1>
          <p className="text-gray-600 mt-2">Comprehensive security analytics and insights</p>
        </div>
        <div className="flex gap-4">
          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4 text-gray-500" />
            <select
              value={timeRange}
              onChange={(e) => setTimeRange(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm"
            >
              <option value="24h">Last 24 hours</option>
              <option value="7d">Last 7 days</option>
              <option value="30d">Last 30 days</option>
              <option value="90d">Last 90 days</option>
            </select>
          </div>
          <button
            onClick={exportReport}
            className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
          >
            <Download className="w-4 h-4" />
            Export Report
          </button>
        </div>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="overview-card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Total Events</p>
              <p className="text-2xl font-bold text-gray-900">{analyticsData.overview.totalEvents.toLocaleString()}</p>
            </div>
            <Activity className="w-8 h-8 text-blue-600" />
          </div>
          <div className="flex items-center mt-2">
            <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
            <span className="text-sm text-green-600">+12.5%</span>
            <span className="text-sm text-gray-500 ml-2">vs last period</span>
          </div>
        </div>

        <div className="overview-card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Threats Detected</p>
              <p className="text-2xl font-bold text-gray-900">{analyticsData.overview.threatsDetected}</p>
            </div>
            <Shield className="w-8 h-8 text-red-600" />
          </div>
          <div className="flex items-center mt-2">
            <TrendingDown className="w-4 h-4 text-green-500 mr-1" />
            <span className="text-sm text-green-600">-8.2%</span>
            <span className="text-sm text-gray-500 ml-2">vs last period</span>
          </div>
        </div>

        <div className="overview-card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Cases Resolved</p>
              <p className="text-2xl font-bold text-gray-900">{analyticsData.overview.casesResolved}</p>
            </div>
            <Users className="w-8 h-8 text-green-600" />
          </div>
          <div className="flex items-center mt-2">
            <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
            <span className="text-sm text-green-600">+15.3%</span>
            <span className="text-sm text-gray-500 ml-2">vs last period</span>
          </div>
        </div>

        <div className="overview-card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Avg Response Time</p>
              <p className="text-2xl font-bold text-gray-900">{analyticsData.overview.avgResponseTime}m</p>
            </div>
            <AlertTriangle className="w-8 h-8 text-yellow-600" />
          </div>
          <div className="flex items-center mt-2">
            <TrendingDown className="w-4 h-4 text-green-500 mr-1" />
            <span className="text-sm text-green-600">-5.7%</span>
            <span className="text-sm text-gray-500 ml-2">vs last period</span>
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* Threat Trends */}
        <div className="chart-card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Threat Trends</h3>
          {analyticsData.threatTrends.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={analyticsData.threatTrends}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Area type="monotone" dataKey="threats" stackId="1" stroke="#ef4444" fill="#fecaca" />
                <Area type="monotone" dataKey="resolved" stackId="1" stroke="#10b981" fill="#a7f3d0" />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-500">
              <div className="text-center">
                <Activity className="w-12 h-12 mx-auto mb-2 text-gray-400" />
                <p>No threat trend data available</p>
              </div>
            </div>
          )}
        </div>

        {/* Top Threats */}
        <div className="chart-card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Top Threat Types</h3>
          {analyticsData.topThreats.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={analyticsData.topThreats}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-500">
              <div className="text-center">
                <Shield className="w-12 h-12 mx-auto mb-2 text-gray-400" />
                <p>No threat data available</p>
              </div>
            </div>
          )}
        </div>

        {/* Response Time */}
        <div className="chart-card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Response Time Trend</h3>
          {analyticsData.responseTime.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={analyticsData.responseTime}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Line type="monotone" dataKey="avgTime" stroke="#3b82f6" strokeWidth={2} />
                <Line type="monotone" dataKey="target" stroke="#ef4444" strokeDasharray="5 5" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-500">
              <div className="text-center">
                <Clock className="w-12 h-12 mx-auto mb-2 text-gray-400" />
                <p>No response time data available</p>
              </div>
            </div>
          )}
        </div>

        {/* Case Status Distribution */}
        <div className="chart-card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Case Status Distribution</h3>
          {analyticsData.caseStatus.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={analyticsData.caseStatus}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percentage }) => `${name} ${percentage}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {analyticsData.caseStatus.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-500">
              <div className="text-center">
                <FileText className="w-12 h-12 mx-auto mb-2 text-gray-400" />
                <p>No case status data available</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* User Activity */}
      <div className="chart-card mb-8">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">User Activity</h3>
        {analyticsData.userActivity.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={analyticsData.userActivity}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="activeUsers" stroke="#3b82f6" strokeWidth={2} />
              <Line type="monotone" dataKey="logins" stroke="#10b981" strokeWidth={2} />
              <Line type="monotone" dataKey="actions" stroke="#f59e0b" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex items-center justify-center h-64 text-gray-500">
            <div className="text-center">
              <Users className="w-12 h-12 mx-auto mb-2 text-gray-400" />
              <p>No user activity data available</p>
            </div>
          </div>
        )}
      </div>

      {/* Compliance Score */}
      <div className="compliance-card">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-gray-900">Compliance Score</h3>
            <p className="text-gray-600">Overall security compliance rating</p>
          </div>
          <div className="text-right">
            <div className="text-3xl font-bold text-green-600">{analyticsData.complianceScore}%</div>
            <div className="text-sm text-gray-500">Excellent</div>
          </div>
        </div>
        <div className="mt-4">
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div 
              className="bg-green-600 h-2 rounded-full transition-all duration-500"
              style={{ width: `${analyticsData.complianceScore}%` }}
            ></div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Analytics;
