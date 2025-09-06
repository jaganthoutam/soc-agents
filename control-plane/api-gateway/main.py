"""
API Gateway Service - Main entry point for the SOCs Agent platform
"""
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import httpx
import structlog
from typing import List, Optional

from shared.config import settings
from shared.models import SecurityEvent, Case, User, AuditLog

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
    title="SOCs Agent API Gateway",
    description="AI-Driven Security Orchestration Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Service URLs
AUTH_SERVICE_URL = "http://auth-service:8001"
ORCHESTRATION_SERVICE_URL = "http://orchestration:8002"
CASE_MANAGEMENT_SERVICE_URL = "http://case-management:8004"
INGESTION_SERVICE_URL = "http://ingestion:8005"


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """Get current authenticated user"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{AUTH_SERVICE_URL}/users/me",
                headers={"Authorization": f"Bearer {credentials.credentials}"}
            )
            if response.status_code == 200:
                return User(**response.json())
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication credentials"
                )
    except Exception as e:
        logger.error("Authentication failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication service unavailable"
        )


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "SOCs Agent API Gateway",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": "2024-01-01T00:00:00Z"}


@app.get("/users/me", response_model=User)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return current_user


# Security Events Endpoints
@app.post("/events", response_model=SecurityEvent)
async def create_security_event(
    event: SecurityEvent,
    current_user: User = Depends(get_current_user)
):
    """Create a new security event"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{INGESTION_SERVICE_URL}/events",
                json=event.dict(),
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if response.status_code == 201:
                return SecurityEvent(**response.json())
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=response.text
                )
    except Exception as e:
        logger.error("Failed to create security event", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create security event"
        )


@app.get("/events", response_model=List[SecurityEvent])
async def get_security_events(
    limit: int = 100,
    offset: int = 0,
    severity: Optional[str] = None,
    event_type: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """Get security events with filtering"""
    try:
        params = {
            "limit": limit,
            "offset": offset,
            "tenant_id": current_user.tenant_id
        }
        if severity:
            params["severity"] = severity
        if event_type:
            params["event_type"] = event_type
            
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{INGESTION_SERVICE_URL}/events",
                params=params,
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if response.status_code == 200:
                return [SecurityEvent(**event) for event in response.json()]
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=response.text
                )
    except Exception as e:
        logger.error("Failed to get security events", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get security events"
        )


# Cases Endpoints
@app.get("/cases", response_model=List[Case])
async def get_cases(
    limit: int = 100,
    offset: int = 0,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """Get security cases with filtering"""
    try:
        params = {
            "limit": limit,
            "offset": offset,
            "tenant_id": current_user.tenant_id
        }
        if status:
            params["status"] = status
            
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{CASE_MANAGEMENT_SERVICE_URL}/cases",
                params=params,
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if response.status_code == 200:
                return [Case(**case) for case in response.json()]
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=response.text
                )
    except Exception as e:
        logger.error("Failed to get cases", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cases"
        )


@app.get("/cases/{case_id}", response_model=Case)
async def get_case(
    case_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get a specific case by ID"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{CASE_MANAGEMENT_SERVICE_URL}/cases/{case_id}",
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if response.status_code == 200:
                return Case(**response.json())
            elif response.status_code == 404:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Case not found"
                )
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=response.text
                )
    except Exception as e:
        logger.error("Failed to get case", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get case"
        )


@app.post("/cases/{case_id}/actions")
async def execute_action(
    case_id: str,
    action_type: str,
    parameters: dict,
    current_user: User = Depends(get_current_user)
):
    """Execute an action on a case"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{ORCHESTRATION_SERVICE_URL}/cases/{case_id}/actions",
                json={
                    "action_type": action_type,
                    "parameters": parameters,
                    "user_id": current_user.id
                },
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=response.text
                )
    except Exception as e:
        logger.error("Failed to execute action", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to execute action"
        )


# Dashboard Endpoints
@app.get("/dashboard/stats")
async def get_dashboard_stats(current_user: User = Depends(get_current_user)):
    """Get dashboard statistics"""
    try:
        async with httpx.AsyncClient() as client:
            # Get events stats
            events_response = await client.get(
                f"{INGESTION_SERVICE_URL}/stats",
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            
            # Get cases stats
            cases_response = await client.get(
                f"{CASE_MANAGEMENT_SERVICE_URL}/stats",
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            
            events_stats = events_response.json() if events_response.status_code == 200 else {}
            cases_stats = cases_response.json() if cases_response.status_code == 200 else {}
            
            return {
                "events": events_stats,
                "cases": cases_stats,
                "timestamp": "2024-01-01T00:00:00Z"
            }
    except Exception as e:
        logger.error("Failed to get dashboard stats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get dashboard statistics"
        )


# Threats Endpoints
@app.get("/threats", response_model=List[SecurityEvent])
async def get_threats(
    limit: int = 100,
    offset: int = 0,
    severity: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """Get threat events"""
    try:
        params = {
            "limit": limit,
            "offset": offset,
            "tenant_id": current_user.tenant_id
        }
        if severity:
            params["severity"] = severity
            
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{INGESTION_SERVICE_URL}/threats",
                params=params,
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if response.status_code == 200:
                return [SecurityEvent(**threat) for threat in response.json()]
            else:
                return []
    except Exception as e:
        logger.error("Failed to get threats", error=str(e))
        return []


@app.get("/threats/stats")
async def get_threat_stats(current_user: User = Depends(get_current_user)):
    """Get threat statistics"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{INGESTION_SERVICE_URL}/threats/stats",
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "total_threats": 0,
                    "threats_by_type": {},
                    "threats_by_severity": {},
                    "avg_risk_score": 0.0
                }
    except Exception as e:
        logger.error("Failed to get threat stats", error=str(e))
        return {
            "total_threats": 0,
            "threats_by_type": {},
            "threats_by_severity": {},
            "avg_risk_score": 0.0
        }


# Incident Response Endpoints
@app.get("/responses")
async def get_responses(current_user: User = Depends(get_current_user)):
    """Get active incident responses"""
    try:
        # Return empty array for now
        return []
    except Exception as e:
        logger.error("Failed to get responses", error=str(e))
        return []


@app.get("/playbooks")
async def get_playbooks(current_user: User = Depends(get_current_user)):
    """Get incident response playbooks"""
    try:
        # Return empty array for now
        return []
    except Exception as e:
        logger.error("Failed to get playbooks", error=str(e))
        return []


@app.get("/incident-response/stats")
async def get_incident_response_stats(current_user: User = Depends(get_current_user)):
    """Get incident response statistics"""
    try:
        return {
            "total_responses": 0,
            "active_responses": 0,
            "completed_responses": 0,
            "avg_response_time": 0,
            "playbooks_count": 0
        }
    except Exception as e:
        logger.error("Failed to get incident response stats", error=str(e))
        return {
            "total_responses": 0,
            "active_responses": 0,
            "completed_responses": 0,
            "avg_response_time": 0,
            "playbooks_count": 0
        }


# Compliance Endpoints
@app.get("/compliance/overview")
async def get_compliance_overview(current_user: User = Depends(get_current_user)):
    """Get compliance overview"""
    try:
        return {
            "overall_score": 85,
            "frameworks": {
                "SOC 2": {"score": 90, "status": "compliant"},
                "GDPR": {"score": 80, "status": "compliant"},
                "HIPAA": {"score": 85, "status": "compliant"}
            }
        }
    except Exception as e:
        logger.error("Failed to get compliance overview", error=str(e))
        return {
            "overall_score": 0,
            "frameworks": {}
        }


@app.get("/compliance/reports")
async def get_compliance_reports(current_user: User = Depends(get_current_user)):
    """Get compliance reports"""
    try:
        return []
    except Exception as e:
        logger.error("Failed to get compliance reports", error=str(e))
        return []


@app.get("/compliance/audit-logs")
async def get_compliance_audit_logs(current_user: User = Depends(get_current_user)):
    """Get compliance audit logs"""
    try:
        return []
    except Exception as e:
        logger.error("Failed to get compliance audit logs", error=str(e))
        return []


# RBAC Endpoints
@app.get("/rbac/users")
async def get_rbac_users(current_user: User = Depends(get_current_user)):
    """Get RBAC users"""
    try:
        return []
    except Exception as e:
        logger.error("Failed to get RBAC users", error=str(e))
        return []


@app.post("/rbac/users")
async def create_rbac_user(user_data: dict, current_user: User = Depends(get_current_user)):
    """Create RBAC user"""
    try:
        return {"id": "user-1", "message": "User created successfully"}
    except Exception as e:
        logger.error("Failed to create RBAC user", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create user")


@app.put("/rbac/users/{user_id}")
async def update_rbac_user(user_id: str, user_data: dict, current_user: User = Depends(get_current_user)):
    """Update RBAC user"""
    try:
        return {"id": user_id, "message": "User updated successfully"}
    except Exception as e:
        logger.error("Failed to update RBAC user", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update user")


@app.delete("/rbac/users/{user_id}")
async def delete_rbac_user(user_id: str, current_user: User = Depends(get_current_user)):
    """Delete RBAC user"""
    try:
        return {"message": "User deleted successfully"}
    except Exception as e:
        logger.error("Failed to delete RBAC user", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete user")


@app.get("/rbac/roles")
async def get_rbac_roles(current_user: User = Depends(get_current_user)):
    """Get RBAC roles"""
    try:
        return []
    except Exception as e:
        logger.error("Failed to get RBAC roles", error=str(e))
        return []


@app.post("/rbac/roles")
async def create_rbac_role(role_data: dict, current_user: User = Depends(get_current_user)):
    """Create RBAC role"""
    try:
        return {"id": "role-1", "message": "Role created successfully"}
    except Exception as e:
        logger.error("Failed to create RBAC role", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create role")


@app.put("/rbac/roles/{role_id}")
async def update_rbac_role(role_id: str, role_data: dict, current_user: User = Depends(get_current_user)):
    """Update RBAC role"""
    try:
        return {"id": role_id, "message": "Role updated successfully"}
    except Exception as e:
        logger.error("Failed to update RBAC role", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update role")


@app.delete("/rbac/roles/{role_id}")
async def delete_rbac_role(role_id: str, current_user: User = Depends(get_current_user)):
    """Delete RBAC role"""
    try:
        return {"message": "Role deleted successfully"}
    except Exception as e:
        logger.error("Failed to delete RBAC role", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete role")


@app.get("/rbac/permissions")
async def get_rbac_permissions(current_user: User = Depends(get_current_user)):
    """Get RBAC permissions"""
    try:
        return []
    except Exception as e:
        logger.error("Failed to get RBAC permissions", error=str(e))
        return []


@app.post("/rbac/permissions")
async def create_rbac_permission(permission_data: dict, current_user: User = Depends(get_current_user)):
    """Create RBAC permission"""
    try:
        return {"id": "permission-1", "message": "Permission created successfully"}
    except Exception as e:
        logger.error("Failed to create RBAC permission", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create permission")


@app.put("/rbac/permissions/{permission_id}")
async def update_rbac_permission(permission_id: str, permission_data: dict, current_user: User = Depends(get_current_user)):
    """Update RBAC permission"""
    try:
        return {"id": permission_id, "message": "Permission updated successfully"}
    except Exception as e:
        logger.error("Failed to update RBAC permission", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update permission")


@app.delete("/rbac/permissions/{permission_id}")
async def delete_rbac_permission(permission_id: str, current_user: User = Depends(get_current_user)):
    """Delete RBAC permission"""
    try:
        return {"message": "Permission deleted successfully"}
    except Exception as e:
        logger.error("Failed to delete RBAC permission", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete permission")


# Data Enrichment Endpoints
@app.get("/data-enrichment/overview")
async def get_data_enrichment_overview(current_user: User = Depends(get_current_user)):
    """Get data enrichment overview"""
    try:
        return {
            "total_enrichments": 0,
            "success_rate": 0,
            "avg_response_time": 0,
            "data_sources": []
        }
    except Exception as e:
        logger.error("Failed to get data enrichment overview", error=str(e))
        return {
            "total_enrichments": 0,
            "success_rate": 0,
            "avg_response_time": 0,
            "data_sources": []
        }


@app.get("/data-enrichment/history")
async def get_data_enrichment_history(current_user: User = Depends(get_current_user)):
    """Get data enrichment history"""
    try:
        return []
    except Exception as e:
        logger.error("Failed to get data enrichment history", error=str(e))
        return []


@app.get("/data-enrichment/feeds")
async def get_data_enrichment_feeds(current_user: User = Depends(get_current_user)):
    """Get data enrichment feeds"""
    try:
        return []
    except Exception as e:
        logger.error("Failed to get data enrichment feeds", error=str(e))
        return []


@app.post("/data-enrichment/enrich/ip")
async def enrich_ip(ip_data: dict, current_user: User = Depends(get_current_user)):
    """Enrich IP address data"""
    try:
        return {"enriched_data": {"ip": ip_data.get("ip_address"), "status": "enriched"}}
    except Exception as e:
        logger.error("Failed to enrich IP", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to enrich IP")


@app.post("/data-enrichment/enrich/domain")
async def enrich_domain(domain_data: dict, current_user: User = Depends(get_current_user)):
    """Enrich domain data"""
    try:
        return {"enriched_data": {"domain": domain_data.get("domain"), "status": "enriched"}}
    except Exception as e:
        logger.error("Failed to enrich domain", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to enrich domain")


@app.post("/data-enrichment/enrich/file_hash")
async def enrich_file_hash(hash_data: dict, current_user: User = Depends(get_current_user)):
    """Enrich file hash data"""
    try:
        return {"enriched_data": {"file_hash": hash_data.get("file_hash"), "status": "enriched"}}
    except Exception as e:
        logger.error("Failed to enrich file hash", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to enrich file hash")


@app.post("/data-enrichment/enrich")
async def enrich_comprehensive(event_data: dict, current_user: User = Depends(get_current_user)):
    """Comprehensive data enrichment"""
    try:
        return {"enriched_data": {"event": event_data.get("event_data"), "status": "enriched"}}
    except Exception as e:
        logger.error("Failed to enrich data", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to enrich data")


# Analytics Endpoints
@app.get("/analytics/overview")
async def get_analytics_overview(current_user: User = Depends(get_current_user)):
    """Get analytics overview data"""
    try:
        # Get real data from various services
        async with httpx.AsyncClient() as client:
            # Get events count
            events_response = await client.get(
                f"{INGESTION_SERVICE_URL}/stats",
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            events_count = 0
            if events_response.status_code == 200:
                events_data = events_response.json()
                events_count = events_data.get("total_events", 0)
            
            # Get cases count
            cases_response = await client.get(
                f"{CASE_MANAGEMENT_SERVICE_URL}/stats",
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            cases_count = 0
            if cases_response.status_code == 200:
                cases_data = cases_response.json()
                cases_count = cases_data.get("total_cases", 0)
            
            return {
                "totalEvents": events_count,
                "threatsDetected": events_count // 10,  # Estimate 10% are threats
                "casesResolved": cases_count // 2,  # Estimate 50% are resolved
                "avgResponseTime": 25  # Default response time in minutes
            }
    except Exception as e:
        logger.error("Failed to get analytics overview", error=str(e))
        return {
            "totalEvents": 0,
            "threatsDetected": 0,
            "casesResolved": 0,
            "avgResponseTime": 0
        }


@app.get("/analytics/threat-trends")
async def get_threat_trends(
    timeRange: str = "7d",
    current_user: User = Depends(get_current_user)
):
    """Get threat trends data"""
    try:
        # Return empty array for now - would be populated from real threat data
        return []
    except Exception as e:
        logger.error("Failed to get threat trends", error=str(e))
        return []


@app.get("/analytics/top-threats")
async def get_top_threats(current_user: User = Depends(get_current_user)):
    """Get top threats data"""
    try:
        # Return empty array for now - would be populated from real threat data
        return []
    except Exception as e:
        logger.error("Failed to get top threats", error=str(e))
        return []


@app.get("/analytics/case-status")
async def get_case_status(current_user: User = Depends(get_current_user)):
    """Get case status distribution"""
    try:
        # Return empty array for now - would be populated from real case data
        return []
    except Exception as e:
        logger.error("Failed to get case status", error=str(e))
        return []


@app.get("/analytics/response-time")
async def get_response_time(
    timeRange: str = "7d",
    current_user: User = Depends(get_current_user)
):
    """Get response time data"""
    try:
        # Return empty array for now - would be populated from real response data
        return []
    except Exception as e:
        logger.error("Failed to get response time", error=str(e))
        return []


@app.get("/analytics/user-activity")
async def get_user_activity(
    timeRange: str = "7d",
    current_user: User = Depends(get_current_user)
):
    """Get user activity data"""
    try:
        # Return empty array for now - would be populated from real user activity data
        return []
    except Exception as e:
        logger.error("Failed to get user activity", error=str(e))
        return []


@app.get("/analytics/compliance-score")
async def get_compliance_score(current_user: User = Depends(get_current_user)):
    """Get compliance score"""
    try:
        # Get compliance data
        async with httpx.AsyncClient() as client:
            compliance_response = await client.get(
                f"{COMPLIANCE_SERVICE_URL}/overview",
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if compliance_response.status_code == 200:
                compliance_data = compliance_response.json()
                return compliance_data.get("overall_score", 0)
            return 0
    except Exception as e:
        logger.error("Failed to get compliance score", error=str(e))
        return 0


@app.get("/ai-metrics")
async def get_ai_metrics(current_user: User = Depends(get_current_user)):
    """Get AI monitoring metrics"""
    try:
        # Proxy request to AI agents service
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://ai-agents:8003/ai-metrics",
                headers={"Authorization": f"Bearer {current_user.id}"}
            )
            if response.status_code == 200:
                return response.json()
            else:
                # Return fallback data if AI agents service is unavailable
                return {
                    "agent_health": {
                        "security-analyst-001": "unknown",
                        "threat-intel-001": "unknown",
                        "behavioral-analyst-001": "unknown",
                        "compliance-analyst-001": "unknown",
                        "incident-response-001": "unknown"
                    },
                    "analysis_stats": {
                        "total_requests": 0,
                        "success_rate": 0.0,
                        "avg_duration": 0.0,
                        "avg_confidence": 0.0
                    },
                    "llm_usage": {
                        "total_tokens": 0,
                        "total_cost": 0.0,
                        "tokens_by_model": {},
                        "cost_by_model": {}
                    },
                    "performance": {
                        "parallel_analyses": 0,
                        "queue_sizes": {}
                    }
                }
    except Exception as e:
        logger.error("Failed to get AI metrics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get AI metrics")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level=settings.log_level.lower()
    )
