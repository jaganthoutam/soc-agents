import React, { useState, useEffect, useCallback } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line, PieChart, Pie, Cell, Area, AreaChart } from 'recharts';
import { Brain, Cpu, DollarSign, TrendingUp, AlertTriangle, CheckCircle, Clock, Zap, Activity, Shield } from 'lucide-react';

const AIMonitoring = () => {
  const [metrics, setMetrics] = useState({
    agent_health: {},
    analysis_stats: {
      total_requests: 0,
      success_rate: 0.0,
      avg_duration: 0.0,
      avg_confidence: 0.0
    },
    llm_usage: {
      total_tokens: 0,
      total_cost: 0.0,
      tokens_by_model: {},
      cost_by_model: {}
    },
    performance: {
      parallel_analyses: 0,
      queue_sizes: {}
    }
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchAIMetrics = useCallback(async () => {
    try {
      const token = localStorage.getItem('token');
      
      // Try API Gateway first, fallback to direct AI agents service
      let response = await fetch('http://localhost:8000/ai-metrics', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      // If API Gateway fails, try direct AI agents service
      if (!response.ok) {
        response = await fetch('http://localhost:8003/ai-metrics');
      }

      if (response.ok) {
        const data = await response.json();
        setMetrics(data);
      } else {
        setError('Failed to load AI metrics');
      }
    } catch (err) {
      setError('Network error');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAIMetrics();
    
    // Auto-refresh every 30 seconds
    const interval = setInterval(fetchAIMetrics, 30000);
    return () => clearInterval(interval);
  }, [fetchAIMetrics]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-md p-4">
        <div className="text-red-700">{error}</div>
      </div>
    );
  }

  const agentHealthData = Object.entries(metrics.agent_health).map(([agent, status]) => ({
    agent: agent.replace('-001', ''),
    status,
    value: status === 'healthy' ? 1 : 0
  }));

  const agentPerformanceData = [
    {
      agent: 'Security Analyst',
      requests: metrics.analysis_stats.total_requests,
      success_rate: metrics.analysis_stats.success_rate * 100,
      avg_duration: metrics.analysis_stats.avg_duration,
      confidence: metrics.analysis_stats.avg_confidence * 100
    }
  ];

  const llmUsageData = Object.entries(metrics.llm_usage.tokens_by_model).map(([model, tokens]) => ({
    model: model.replace('gpt-', 'GPT-'),
    tokens,
    cost: metrics.llm_usage.cost_by_model[model] || 0
  }));

  const getHealthStatusColor = (status) => {
    switch (status) {
      case 'healthy': return 'text-green-600 bg-green-100';
      case 'unhealthy': return 'text-red-600 bg-red-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  const getHealthStatusIcon = (status) => {
    switch (status) {
      case 'healthy': return <CheckCircle className="w-4 h-4" />;
      case 'unhealthy': return <AlertTriangle className="w-4 h-4" />;
      default: return <Clock className="w-4 h-4" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">AI Monitoring Dashboard</h1>
          <p className="text-gray-600">Real-time monitoring of AI agents and LLM performance</p>
        </div>
        <div className="flex items-center space-x-2">
          <div className="flex items-center space-x-1 text-sm text-gray-500">
            <Activity className="w-4 h-4" />
            <span>Auto-refresh: 30s</span>
          </div>
        </div>
      </div>

      {/* Key Metrics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="bg-white shadow rounded-lg p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <Brain className="h-8 w-8 text-blue-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Total Requests</p>
              <p className="text-2xl font-semibold text-gray-900">{metrics.analysis_stats.total_requests}</p>
            </div>
          </div>
        </div>

        <div className="bg-white shadow rounded-lg p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <TrendingUp className="h-8 w-8 text-green-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Success Rate</p>
              <p className="text-2xl font-semibold text-gray-900">{(metrics.analysis_stats.success_rate * 100).toFixed(1)}%</p>
            </div>
          </div>
        </div>

        <div className="bg-white shadow rounded-lg p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <Clock className="h-8 w-8 text-yellow-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Avg Duration</p>
              <p className="text-2xl font-semibold text-gray-900">{metrics.analysis_stats.avg_duration.toFixed(2)}s</p>
            </div>
          </div>
        </div>

        <div className="bg-white shadow rounded-lg p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <DollarSign className="h-8 w-8 text-purple-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Total Cost</p>
              <p className="text-2xl font-semibold text-gray-900">${metrics.llm_usage.total_cost.toFixed(4)}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Agent Health Status */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">Agent Health Status</h3>
        </div>
        <div className="px-6 py-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {agentHealthData.map((agent) => (
              <div key={agent.agent} className="flex items-center justify-between p-4 border rounded-lg">
                <div className="flex items-center space-x-3">
                  <Shield className="h-5 w-5 text-gray-400" />
                  <span className="text-sm font-medium text-gray-900">{agent.agent}</span>
                </div>
                <div className={`flex items-center space-x-1 px-2 py-1 rounded-full text-xs font-medium ${getHealthStatusColor(agent.status)}`}>
                  {getHealthStatusIcon(agent.status)}
                  <span className="capitalize">{agent.status}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Performance Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Agent Performance */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">Agent Performance</h3>
          </div>
          <div className="px-6 py-4">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={agentPerformanceData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="agent" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="success_rate" fill="#10B981" name="Success Rate (%)" />
                <Bar dataKey="confidence" fill="#3B82F6" name="Confidence (%)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* LLM Usage */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">LLM Usage by Model</h3>
          </div>
          <div className="px-6 py-4">
            {llmUsageData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={llmUsageData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ model, tokens }) => `${model}: ${tokens.toLocaleString()}`}
                    outerRadius={80}
                    fill="#8884d8"
                    dataKey="tokens"
                  >
                    {llmUsageData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={`hsl(${index * 60}, 70%, 50%)`} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-64 text-gray-500">
                <div className="text-center">
                  <Brain className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                  <p>No LLM usage data available</p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Cost Analysis */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">Cost Analysis</h3>
        </div>
        <div className="px-6 py-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="text-center">
              <div className="text-3xl font-bold text-gray-900">${metrics.llm_usage.total_cost.toFixed(4)}</div>
              <div className="text-sm text-gray-500">Total Cost</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-bold text-gray-900">{metrics.llm_usage.total_tokens.toLocaleString()}</div>
              <div className="text-sm text-gray-500">Total Tokens</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-bold text-gray-900">
                ${metrics.llm_usage.total_tokens > 0 ? (metrics.llm_usage.total_cost / metrics.llm_usage.total_tokens * 1000).toFixed(4) : '0.0000'}
              </div>
              <div className="text-sm text-gray-500">Cost per 1K Tokens</div>
            </div>
          </div>
        </div>
      </div>

      {/* System Performance */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">System Performance</h3>
        </div>
        <div className="px-6 py-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="flex items-center justify-between p-4 border rounded-lg">
              <div className="flex items-center space-x-3">
                <Zap className="h-5 w-5 text-blue-600" />
                <span className="text-sm font-medium text-gray-900">Parallel Analyses</span>
              </div>
              <div className="text-2xl font-semibold text-gray-900">{metrics.performance.parallel_analyses}</div>
            </div>
            <div className="flex items-center justify-between p-4 border rounded-lg">
              <div className="flex items-center space-x-3">
                <Cpu className="h-5 w-5 text-green-600" />
                <span className="text-sm font-medium text-gray-900">Avg Confidence</span>
              </div>
              <div className="text-2xl font-semibold text-gray-900">{(metrics.analysis_stats.avg_confidence * 100).toFixed(1)}%</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AIMonitoring;
