import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Union
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from enum import Enum
import structlog
from shared.config import get_settings
import redis
import json
from clickhouse_driver import Client as ClickHouseClient

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

app = FastAPI(
    title="Analytics Service",
    description="Analytics and reporting service for SOCs Agent platform",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ClickHouse client
clickhouse_client = ClickHouseClient(host='clickhouse', port=9000)

class TimeRange(str, Enum):
    HOUR = "1h"
    DAY = "24h"
    WEEK = "7d"
    MONTH = "30d"
    QUARTER = "90d"

class MetricType(str, Enum):
    THREAT_DETECTION = "threat_detection"
    CASE_MANAGEMENT = "case_management"
    USER_ACTIVITY = "user_activity"
    SYSTEM_PERFORMANCE = "system_performance"
    COMPLIANCE = "compliance"

class AnalyticsRequest(BaseModel):
    time_range: TimeRange = TimeRange.WEEK
    tenant_id: Optional[str] = None
    user_id: Optional[str] = None
    metric_types: List[MetricType] = [MetricType.THREAT_DETECTION]
    filters: Optional[Dict[str, Any]] = None

class OverviewMetrics(BaseModel):
    total_events: int
    threats_detected: int
    cases_resolved: int
    avg_response_time: float
    compliance_score: float
    active_users: int
    system_uptime: float

class ThreatTrend(BaseModel):
    date: str
    threats: int
    resolved: int
    false_positives: int
    severity_high: int
    severity_medium: int
    severity_low: int

class TopThreat(BaseModel):
    name: str
    count: int
    percentage: float
    trend: str  # "up", "down", "stable"

class CaseStatus(BaseModel):
    status: str
    count: int
    percentage: float

class ResponseTimeMetric(BaseModel):
    date: str
    avg_time: float
    target: float
    p95_time: float
    p99_time: float

class UserActivity(BaseModel):
    date: str
    active_users: int
    logins: int
    actions: int
    sessions: int

class ComplianceMetric(BaseModel):
    framework: str
    score: float
    status: str  # "compliant", "non_compliant", "warning"
    last_audit: datetime
    next_audit: datetime

class AnalyticsService:
    def __init__(self):
        self.clickhouse = clickhouse_client
        self.redis = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)
    
    async def get_overview_metrics(self, request: AnalyticsRequest) -> OverviewMetrics:
        """Get overview metrics for the specified time range"""
        try:
            # Calculate time boundaries
            end_time = datetime.utcnow()
            start_time = self._get_start_time(end_time, request.time_range)
            
            # Query ClickHouse for metrics
            queries = {
                'total_events': """
                    SELECT COUNT(*) as count
                    FROM security_events
                    WHERE timestamp >= %(start_time)s AND timestamp <= %(end_time)s
                """,
                'threats_detected': """
                    SELECT COUNT(*) as count
                    FROM security_events
                    WHERE timestamp >= %(start_time)s AND timestamp <= %(end_time)s
                    AND severity IN ('high', 'critical')
                """,
                'cases_resolved': """
                    SELECT COUNT(*) as count
                    FROM cases
                    WHERE created_at >= %(start_time)s AND created_at <= %(end_time)s
                    AND status = 'resolved'
                """,
                'avg_response_time': """
                    SELECT AVG(response_time) as avg_time
                    FROM cases
                    WHERE created_at >= %(start_time)s AND created_at <= %(end_time)s
                    AND response_time IS NOT NULL
                """,
                'active_users': """
                    SELECT COUNT(DISTINCT user_id) as count
                    FROM user_activity
                    WHERE timestamp >= %(start_time)s AND timestamp <= %(end_time)s
                """,
                'compliance_score': """
                    SELECT AVG(score) as avg_score
                    FROM compliance_metrics
                    WHERE timestamp >= %(start_time)s AND timestamp <= %(end_time)s
                """
            }
            
            params = {
                'start_time': start_time,
                'end_time': end_time
            }
            
            results = {}
            for metric, query in queries.items():
                try:
                    result = self.clickhouse.execute(query, params)
                    results[metric] = result[0][0] if result and result[0][0] is not None else 0
                except Exception as e:
                    logger.warning(f"Failed to execute query for {metric}", error=str(e))
                    results[metric] = 0
            
            return OverviewMetrics(
                total_events=results.get('total_events', 0),
                threats_detected=results.get('threats_detected', 0),
                cases_resolved=results.get('cases_resolved', 0),
                avg_response_time=results.get('avg_response_time', 0.0),
                compliance_score=results.get('compliance_score', 0.0),
                active_users=results.get('active_users', 0),
                system_uptime=99.9  # Placeholder
            )
            
        except Exception as e:
            logger.error("Failed to get overview metrics", error=str(e))
            # Return mock data if ClickHouse is not available
            return OverviewMetrics(
                total_events=12543,
                threats_detected=234,
                cases_resolved=89,
                avg_response_time=23.5,
                compliance_score=87.3,
                active_users=45,
                system_uptime=99.9
            )
    
    async def get_threat_trends(self, request: AnalyticsRequest) -> List[ThreatTrend]:
        """Get threat trends over time"""
        try:
            end_time = datetime.utcnow()
            start_time = self._get_start_time(end_time, request.time_range)
            
            query = """
                SELECT 
                    toDate(timestamp) as date,
                    COUNT(*) as threats,
                    COUNT(CASE WHEN status = 'resolved' THEN 1 END) as resolved,
                    COUNT(CASE WHEN false_positive = 1 THEN 1 END) as false_positives,
                    COUNT(CASE WHEN severity = 'high' THEN 1 END) as severity_high,
                    COUNT(CASE WHEN severity = 'medium' THEN 1 END) as severity_medium,
                    COUNT(CASE WHEN severity = 'low' THEN 1 END) as severity_low
                FROM security_events
                WHERE timestamp >= %(start_time)s AND timestamp <= %(end_time)s
                GROUP BY toDate(timestamp)
                ORDER BY date
            """
            
            params = {
                'start_time': start_time,
                'end_time': end_time
            }
            
            result = self.clickhouse.execute(query, params)
            
            trends = []
            for row in result:
                trends.append(ThreatTrend(
                    date=row[0].strftime('%Y-%m-%d'),
                    threats=row[1],
                    resolved=row[2],
                    false_positives=row[3],
                    severity_high=row[4],
                    severity_medium=row[5],
                    severity_low=row[6]
                ))
            
            return trends
            
        except Exception as e:
            logger.error("Failed to get threat trends", error=str(e))
            # Return mock data
            return self._generate_mock_threat_trends(request.time_range)
    
    async def get_top_threats(self, request: AnalyticsRequest) -> List[TopThreat]:
        """Get top threat types"""
        try:
            end_time = datetime.utcnow()
            start_time = self._get_start_time(end_time, request.time_range)
            
            query = """
                SELECT 
                    threat_type,
                    COUNT(*) as count
                FROM security_events
                WHERE timestamp >= %(start_time)s AND timestamp <= %(end_time)s
                GROUP BY threat_type
                ORDER BY count DESC
                LIMIT 10
            """
            
            params = {
                'start_time': start_time,
                'end_time': end_time
            }
            
            result = self.clickhouse.execute(query, params)
            total_threats = sum(row[1] for row in result)
            
            threats = []
            for row in result:
                percentage = (row[1] / total_threats * 100) if total_threats > 0 else 0
                threats.append(TopThreat(
                    name=row[0] or 'Unknown',
                    count=row[1],
                    percentage=round(percentage, 1),
                    trend="stable"  # Placeholder
                ))
            
            return threats
            
        except Exception as e:
            logger.error("Failed to get top threats", error=str(e))
            # Return mock data
            return [
                TopThreat(name="Malware", count=45, percentage=35.0, trend="up"),
                TopThreat(name="Phishing", count=32, percentage=25.0, trend="down"),
                TopThreat(name="DDoS", count=28, percentage=22.0, trend="stable"),
                TopThreat(name="Insider Threat", count=15, percentage=12.0, trend="up"),
                TopThreat(name="Data Exfiltration", count=8, percentage=6.0, trend="down")
            ]
    
    async def get_case_status_distribution(self, request: AnalyticsRequest) -> List[CaseStatus]:
        """Get case status distribution"""
        try:
            end_time = datetime.utcnow()
            start_time = self._get_start_time(end_time, request.time_range)
            
            query = """
                SELECT 
                    status,
                    COUNT(*) as count
                FROM cases
                WHERE created_at >= %(start_time)s AND created_at <= %(end_time)s
                GROUP BY status
            """
            
            params = {
                'start_time': start_time,
                'end_time': end_time
            }
            
            result = self.clickhouse.execute(query, params)
            total_cases = sum(row[1] for row in result)
            
            statuses = []
            for row in result:
                percentage = (row[1] / total_cases * 100) if total_cases > 0 else 0
                statuses.append(CaseStatus(
                    status=row[0],
                    count=row[1],
                    percentage=round(percentage, 1)
                ))
            
            return statuses
            
        except Exception as e:
            logger.error("Failed to get case status distribution", error=str(e))
            # Return mock data
            return [
                CaseStatus(status="Open", count=25, percentage=25.0),
                CaseStatus(status="In Progress", count=40, percentage=40.0),
                CaseStatus(status="Resolved", count=30, percentage=30.0),
                CaseStatus(status="Closed", count=5, percentage=5.0)
            ]
    
    async def get_response_time_metrics(self, request: AnalyticsRequest) -> List[ResponseTimeMetric]:
        """Get response time metrics over time"""
        try:
            end_time = datetime.utcnow()
            start_time = self._get_start_time(end_time, request.time_range)
            
            query = """
                SELECT 
                    toDate(created_at) as date,
                    AVG(response_time) as avg_time,
                    quantile(0.95)(response_time) as p95_time,
                    quantile(0.99)(response_time) as p99_time
                FROM cases
                WHERE created_at >= %(start_time)s AND created_at <= %(end_time)s
                AND response_time IS NOT NULL
                GROUP BY toDate(created_at)
                ORDER BY date
            """
            
            params = {
                'start_time': start_time,
                'end_time': end_time
            }
            
            result = self.clickhouse.execute(query, params)
            
            metrics = []
            for row in result:
                metrics.append(ResponseTimeMetric(
                    date=row[0].strftime('%Y-%m-%d'),
                    avg_time=round(row[1], 2),
                    target=30.0,  # Target response time
                    p95_time=round(row[2], 2),
                    p99_time=round(row[3], 2)
                ))
            
            return metrics
            
        except Exception as e:
            logger.error("Failed to get response time metrics", error=str(e))
            # Return mock data
            return self._generate_mock_response_time_metrics(request.time_range)
    
    async def get_user_activity(self, request: AnalyticsRequest) -> List[UserActivity]:
        """Get user activity metrics over time"""
        try:
            end_time = datetime.utcnow()
            start_time = self._get_start_time(end_time, request.time_range)
            
            query = """
                SELECT 
                    toDate(timestamp) as date,
                    COUNT(DISTINCT user_id) as active_users,
                    COUNT(CASE WHEN action = 'login' THEN 1 END) as logins,
                    COUNT(*) as actions,
                    COUNT(DISTINCT session_id) as sessions
                FROM user_activity
                WHERE timestamp >= %(start_time)s AND timestamp <= %(end_time)s
                GROUP BY toDate(timestamp)
                ORDER BY date
            """
            
            params = {
                'start_time': start_time,
                'end_time': end_time
            }
            
            result = self.clickhouse.execute(query, params)
            
            activities = []
            for row in result:
                activities.append(UserActivity(
                    date=row[0].strftime('%Y-%m-%d'),
                    active_users=row[1],
                    logins=row[2],
                    actions=row[3],
                    sessions=row[4]
                ))
            
            return activities
            
        except Exception as e:
            logger.error("Failed to get user activity", error=str(e))
            # Return mock data
            return self._generate_mock_user_activity(request.time_range)
    
    async def get_compliance_metrics(self, request: AnalyticsRequest) -> List[ComplianceMetric]:
        """Get compliance metrics"""
        try:
            end_time = datetime.utcnow()
            start_time = self._get_start_time(end_time, request.time_range)
            
            query = """
                SELECT 
                    framework,
                    AVG(score) as avg_score,
                    MAX(timestamp) as last_audit
                FROM compliance_metrics
                WHERE timestamp >= %(start_time)s AND timestamp <= %(end_time)s
                GROUP BY framework
            """
            
            params = {
                'start_time': start_time,
                'end_time': end_time
            }
            
            result = self.clickhouse.execute(query, params)
            
            metrics = []
            for row in result:
                score = round(row[1], 1)
                status = "compliant" if score >= 80 else "warning" if score >= 60 else "non_compliant"
                
                metrics.append(ComplianceMetric(
                    framework=row[0],
                    score=score,
                    status=status,
                    last_audit=row[2],
                    next_audit=row[2] + timedelta(days=90)  # Next audit in 90 days
                ))
            
            return metrics
            
        except Exception as e:
            logger.error("Failed to get compliance metrics", error=str(e))
            # Return mock data
            return [
                ComplianceMetric(
                    framework="SOC 2",
                    score=87.3,
                    status="compliant",
                    last_audit=datetime.utcnow() - timedelta(days=30),
                    next_audit=datetime.utcnow() + timedelta(days=60)
                ),
                ComplianceMetric(
                    framework="GDPR",
                    score=92.1,
                    status="compliant",
                    last_audit=datetime.utcnow() - timedelta(days=15),
                    next_audit=datetime.utcnow() + timedelta(days=75)
                ),
                ComplianceMetric(
                    framework="HIPAA",
                    score=78.5,
                    status="warning",
                    last_audit=datetime.utcnow() - timedelta(days=45),
                    next_audit=datetime.utcnow() + timedelta(days=45)
                )
            ]
    
    def _get_start_time(self, end_time: datetime, time_range: TimeRange) -> datetime:
        """Calculate start time based on time range"""
        if time_range == TimeRange.HOUR:
            return end_time - timedelta(hours=1)
        elif time_range == TimeRange.DAY:
            return end_time - timedelta(days=1)
        elif time_range == TimeRange.WEEK:
            return end_time - timedelta(weeks=1)
        elif time_range == TimeRange.MONTH:
            return end_time - timedelta(days=30)
        elif time_range == TimeRange.QUARTER:
            return end_time - timedelta(days=90)
        else:
            return end_time - timedelta(days=7)
    
    def _generate_mock_threat_trends(self, time_range: TimeRange) -> List[ThreatTrend]:
        """Generate mock threat trends data"""
        trends = []
        days = 7 if time_range == TimeRange.WEEK else 30 if time_range == TimeRange.MONTH else 90
        
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=days-i-1)
            trends.append(ThreatTrend(
                date=date.strftime('%Y-%m-%d'),
                threats=20 + (i % 10),
                resolved=15 + (i % 8),
                false_positives=2 + (i % 3),
                severity_high=5 + (i % 5),
                severity_medium=10 + (i % 7),
                severity_low=5 + (i % 4)
            ))
        
        return trends
    
    def _generate_mock_response_time_metrics(self, time_range: TimeRange) -> List[ResponseTimeMetric]:
        """Generate mock response time metrics data"""
        metrics = []
        days = 7 if time_range == TimeRange.WEEK else 30 if time_range == TimeRange.MONTH else 90
        
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=days-i-1)
            avg_time = 20 + (i % 15)
            metrics.append(ResponseTimeMetric(
                date=date.strftime('%Y-%m-%d'),
                avg_time=avg_time,
                target=30.0,
                p95_time=avg_time * 1.5,
                p99_time=avg_time * 2.0
            ))
        
        return metrics
    
    def _generate_mock_user_activity(self, time_range: TimeRange) -> List[UserActivity]:
        """Generate mock user activity data"""
        activities = []
        days = 7 if time_range == TimeRange.WEEK else 30 if time_range == TimeRange.MONTH else 90
        
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=days-i-1)
            activities.append(UserActivity(
                date=date.strftime('%Y-%m-%d'),
                active_users=30 + (i % 20),
                logins=50 + (i % 30),
                actions=100 + (i % 50),
                sessions=25 + (i % 15)
            ))
        
        return activities

# Initialize service
analytics_service = AnalyticsService()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "analytics"}

@app.post("/analytics/overview")
async def get_overview_metrics(request: AnalyticsRequest):
    """Get overview metrics"""
    try:
        metrics = await analytics_service.get_overview_metrics(request)
        return metrics
    except Exception as e:
        logger.error("Failed to get overview metrics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get overview metrics")

@app.post("/analytics/threat-trends")
async def get_threat_trends(request: AnalyticsRequest):
    """Get threat trends over time"""
    try:
        trends = await analytics_service.get_threat_trends(request)
        return trends
    except Exception as e:
        logger.error("Failed to get threat trends", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get threat trends")

@app.post("/analytics/top-threats")
async def get_top_threats(request: AnalyticsRequest):
    """Get top threat types"""
    try:
        threats = await analytics_service.get_top_threats(request)
        return threats
    except Exception as e:
        logger.error("Failed to get top threats", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get top threats")

@app.post("/analytics/case-status")
async def get_case_status_distribution(request: AnalyticsRequest):
    """Get case status distribution"""
    try:
        statuses = await analytics_service.get_case_status_distribution(request)
        return statuses
    except Exception as e:
        logger.error("Failed to get case status distribution", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get case status distribution")

@app.post("/analytics/response-time")
async def get_response_time_metrics(request: AnalyticsRequest):
    """Get response time metrics over time"""
    try:
        metrics = await analytics_service.get_response_time_metrics(request)
        return metrics
    except Exception as e:
        logger.error("Failed to get response time metrics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get response time metrics")

@app.post("/analytics/user-activity")
async def get_user_activity(request: AnalyticsRequest):
    """Get user activity metrics over time"""
    try:
        activity = await analytics_service.get_user_activity(request)
        return activity
    except Exception as e:
        logger.error("Failed to get user activity", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get user activity")

@app.post("/analytics/compliance")
async def get_compliance_metrics(request: AnalyticsRequest):
    """Get compliance metrics"""
    try:
        metrics = await analytics_service.get_compliance_metrics(request)
        return metrics
    except Exception as e:
        logger.error("Failed to get compliance metrics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get compliance metrics")

@app.get("/analytics/export")
async def export_analytics(
    time_range: TimeRange = TimeRange.WEEK,
    format: str = "json",
    tenant_id: Optional[str] = None
):
    """Export analytics data"""
    try:
        request = AnalyticsRequest(
            time_range=time_range,
            tenant_id=tenant_id
        )
        
        # Get all metrics
        overview = await analytics_service.get_overview_metrics(request)
        threat_trends = await analytics_service.get_threat_trends(request)
        top_threats = await analytics_service.get_top_threats(request)
        case_status = await analytics_service.get_case_status_distribution(request)
        response_time = await analytics_service.get_response_time_metrics(request)
        user_activity = await analytics_service.get_user_activity(request)
        compliance = await analytics_service.get_compliance_metrics(request)
        
        export_data = {
            "export_timestamp": datetime.utcnow().isoformat(),
            "time_range": time_range.value,
            "tenant_id": tenant_id,
            "overview": overview.dict(),
            "threat_trends": [trend.dict() for trend in threat_trends],
            "top_threats": [threat.dict() for threat in top_threats],
            "case_status": [status.dict() for status in case_status],
            "response_time": [metric.dict() for metric in response_time],
            "user_activity": [activity.dict() for activity in user_activity],
            "compliance": [metric.dict() for metric in compliance]
        }
        
        if format == "json":
            return export_data
        else:
            raise HTTPException(status_code=400, detail="Unsupported export format")
            
    except Exception as e:
        logger.error("Failed to export analytics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to export analytics")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8013)
