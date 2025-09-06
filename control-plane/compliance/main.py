"""
Compliance Service
Handles SOC 2, GDPR, HIPAA, EU AI Act compliance and audit logging
"""

from fastapi import FastAPI, HTTPException, Depends, Request, Query
from fastapi.responses import Response
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
import json
import uuid
from enum import Enum
from shared.models import AuditLog, ComplianceEvent
from shared.config import get_settings

app = FastAPI(title="Compliance Service", version="1.0.0")
settings = get_settings()
logger = logging.getLogger(__name__)

class ComplianceFramework(str, Enum):
    SOC2 = "soc2"
    GDPR = "gdpr"
    HIPAA = "hipaa"
    AI_ACT = "ai_act"
    ISO27001 = "iso27001"

class AuditAction(str, Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    ACCESS = "access"
    EXPORT = "export"
    IMPORT = "import"
    APPROVE = "approve"
    REJECT = "reject"

class ComplianceService:
    def __init__(self):
        self.audit_logs = []
        self.compliance_events = []
        
    async def log_audit_event(
        self,
        user_id: str,
        action: AuditAction,
        resource: str,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> AuditLog:
        """Log an audit event"""
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            user_id=user_id,
            action=action.value,
            resource=resource,
            resource_id=resource_id,
            details=details or {},
            ip_address=ip_address,
            user_agent=user_agent,
            timestamp=datetime.now()
        )
        
        self.audit_logs.append(audit_log)
        logger.info(f"Audit event logged: {action.value} on {resource} by {user_id}")
        
        return audit_log
    
    async def check_gdpr_compliance(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Check GDPR compliance requirements"""
        compliance_result = {
            "compliant": True,
            "issues": [],
            "recommendations": []
        }
        
        # Check for personal data
        personal_data_fields = ["email", "name", "phone", "address", "ssn", "passport"]
        has_personal_data = any(field in str(data).lower() for field in personal_data_fields)
        
        if has_personal_data:
            # Check for consent
            if "consent" not in data:
                compliance_result["issues"].append("Missing consent for personal data processing")
                compliance_result["compliant"] = False
            
            # Check for data retention policy
            if "retention_period" not in data:
                compliance_result["recommendations"].append("Define data retention period")
            
            # Check for right to be forgotten
            if "forget_me" not in data:
                compliance_result["recommendations"].append("Implement right to be forgotten")
        
        return compliance_result
    
    async def check_hipaa_compliance(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Check HIPAA compliance requirements"""
        compliance_result = {
            "compliant": True,
            "issues": [],
            "recommendations": []
        }
        
        # Check for PHI (Protected Health Information)
        phi_fields = ["patient_id", "medical_record", "diagnosis", "treatment", "prescription"]
        has_phi = any(field in str(data).lower() for field in phi_fields)
        
        if has_phi:
            # Check for encryption
            if not data.get("encrypted", False):
                compliance_result["issues"].append("PHI data must be encrypted")
                compliance_result["compliant"] = False
            
            # Check for access controls
            if "access_level" not in data:
                compliance_result["issues"].append("Access controls required for PHI")
                compliance_result["compliant"] = False
            
            # Check for audit trail
            if "audit_trail" not in data:
                compliance_result["recommendations"].append("Maintain audit trail for PHI access")
        
        return compliance_result
    
    async def check_soc2_compliance(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Check SOC 2 compliance requirements"""
        compliance_result = {
            "compliant": True,
            "issues": [],
            "recommendations": []
        }
        
        # Check security controls
        security_controls = [
            "access_control",
            "encryption",
            "monitoring",
            "incident_response",
            "data_backup"
        ]
        
        for control in security_controls:
            if control not in data:
                compliance_result["recommendations"].append(f"Implement {control} controls")
        
        # Check availability
        if "uptime" in data and data["uptime"] < 99.9:
            compliance_result["issues"].append("Uptime below SOC 2 requirements (99.9%)")
            compliance_result["compliant"] = False
        
        return compliance_result
    
    async def check_ai_act_compliance(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Check EU AI Act compliance requirements"""
        compliance_result = {
            "compliant": True,
            "issues": [],
            "recommendations": []
        }
        
        # Check for high-risk AI system
        is_high_risk = data.get("ai_risk_level") == "high"
        
        if is_high_risk:
            # Check for risk management system
            if "risk_management" not in data:
                compliance_result["issues"].append("Risk management system required for high-risk AI")
                compliance_result["compliant"] = False
            
            # Check for data governance
            if "data_governance" not in data:
                compliance_result["issues"].append("Data governance required for high-risk AI")
                compliance_result["compliant"] = False
            
            # Check for human oversight
            if "human_oversight" not in data:
                compliance_result["recommendations"].append("Implement human oversight for AI decisions")
        
        return compliance_result
    
    async def generate_compliance_report(
        self,
        framework: ComplianceFramework,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Generate compliance report for a specific framework"""
        # Filter audit logs by date range
        relevant_logs = [
            log for log in self.audit_logs
            if start_date <= log.timestamp <= end_date
        ]
        
        report = {
            "framework": framework.value,
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "total_events": len(relevant_logs),
            "compliance_score": 0,
            "issues": [],
            "recommendations": []
        }
        
        # Calculate compliance score based on framework
        if framework == ComplianceFramework.GDPR:
            # Check for data protection measures
            data_events = [log for log in relevant_logs if "data" in log.resource.lower()]
            if data_events:
                report["compliance_score"] = 85  # Example score
                report["recommendations"].append("Implement data minimization principles")
        
        elif framework == ComplianceFramework.HIPAA:
            # Check for PHI protection
            phi_events = [log for log in relevant_logs if "phi" in log.resource.lower()]
            if phi_events:
                report["compliance_score"] = 90  # Example score
                report["recommendations"].append("Enhance PHI encryption")
        
        elif framework == ComplianceFramework.SOC2:
            # Check for security controls
            security_events = [log for log in relevant_logs if log.action in ["access", "login", "logout"]]
            if security_events:
                report["compliance_score"] = 88  # Example score
                report["recommendations"].append("Strengthen access controls")
        
        return report

# Global service instance
compliance_service = ComplianceService()

@app.middleware("http")
async def audit_middleware(request: Request, call_next):
    """Middleware to automatically log API access"""
    start_time = datetime.now()
    
    # Extract user info from request (would come from JWT in real implementation)
    user_id = request.headers.get("x-user-id", "anonymous")
    ip_address = request.client.host
    user_agent = request.headers.get("user-agent")
    
    # Process request
    response = await call_next(request)
    
    # Log the access
    await compliance_service.log_audit_event(
        user_id=user_id,
        action=AuditAction.ACCESS,
        resource=f"{request.method} {request.url.path}",
        details={
            "status_code": response.status_code,
            "duration_ms": (datetime.now() - start_time).total_seconds() * 1000
        },
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    return response

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "compliance"}

@app.post("/audit/log")
async def log_audit_event(
    user_id: str,
    action: AuditAction,
    resource: str,
    resource_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
):
    """Log an audit event"""
    try:
        audit_log = await compliance_service.log_audit_event(
            user_id=user_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
        return {"audit_log": audit_log, "status": "logged"}
    except Exception as e:
        logger.error(f"Error logging audit event: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/audit/logs")
async def get_audit_logs(
    user_id: Optional[str] = None,
    action: Optional[AuditAction] = None,
    resource: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 100
):
    """Get audit logs with optional filtering"""
    try:
        logs = compliance_service.audit_logs
        
        # Apply filters
        if user_id:
            logs = [log for log in logs if log.user_id == user_id]
        if action:
            logs = [log for log in logs if log.action == action.value]
        if resource:
            logs = [log for log in logs if resource in log.resource]
        if start_date:
            logs = [log for log in logs if log.timestamp >= start_date]
        if end_date:
            logs = [log for log in logs if log.timestamp <= end_date]
        
        # Sort by timestamp (newest first) and limit
        logs.sort(key=lambda x: x.timestamp, reverse=True)
        logs = logs[:limit]
        
        return {"audit_logs": logs, "count": len(logs)}
    except Exception as e:
        logger.error(f"Error fetching audit logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/compliance/check/gdpr")
async def check_gdpr_compliance(data: Dict[str, Any]):
    """Check GDPR compliance for data"""
    try:
        result = await compliance_service.check_gdpr_compliance(data)
        return {"compliance": result}
    except Exception as e:
        logger.error(f"Error checking GDPR compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/compliance/check/hipaa")
async def check_hipaa_compliance(data: Dict[str, Any]):
    """Check HIPAA compliance for data"""
    try:
        result = await compliance_service.check_hipaa_compliance(data)
        return {"compliance": result}
    except Exception as e:
        logger.error(f"Error checking HIPAA compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/compliance/check/soc2")
async def check_soc2_compliance(data: Dict[str, Any]):
    """Check SOC 2 compliance for data"""
    try:
        result = await compliance_service.check_soc2_compliance(data)
        return {"compliance": result}
    except Exception as e:
        logger.error(f"Error checking SOC 2 compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/compliance/check/ai-act")
async def check_ai_act_compliance(data: Dict[str, Any]):
    """Check EU AI Act compliance for data"""
    try:
        result = await compliance_service.check_ai_act_compliance(data)
        return {"compliance": result}
    except Exception as e:
        logger.error(f"Error checking AI Act compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/compliance/report/{framework}")
async def generate_compliance_report(
    framework: ComplianceFramework,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """Generate compliance report"""
    try:
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()
            
        report = await compliance_service.generate_compliance_report(
            framework=framework,
            start_date=start_date,
            end_date=end_date
        )
        return {"report": report}
    except Exception as e:
        logger.error(f"Error generating compliance report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/compliance/status")
async def get_compliance_status():
    """Get overall compliance status"""
    try:
        # Get recent audit logs
        recent_logs = [
            log for log in compliance_service.audit_logs
            if log.timestamp >= datetime.now() - timedelta(days=7)
        ]
        
        status = {
            "overall_compliance": "compliant",
            "frameworks": {
                "gdpr": "compliant",
                "hipaa": "compliant", 
                "soc2": "compliant",
                "ai_act": "compliant"
            },
            "recent_events": len(recent_logs),
            "last_updated": datetime.now().isoformat()
        }
        
        return {"status": status}
    except Exception as e:
        logger.error(f"Error getting compliance status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/reports/generate")
async def generate_compliance_report(
    framework: str = Query(..., description="Compliance framework (gdpr, hipaa, soc2, ai_act)"),
    start_date: str = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: str = Query(..., description="End date (YYYY-MM-DD)"),
    format: str = Query("json", description="Report format (json, pdf, csv)")
):
    """Generate compliance report for specified framework and date range"""
    try:
        from datetime import datetime
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        # Generate report based on framework
        if framework == "gdpr":
            report = await compliance_service.generate_gdpr_report(start_dt, end_dt)
        elif framework == "hipaa":
            report = await compliance_service.generate_hipaa_report(start_dt, end_dt)
        elif framework == "soc2":
            report = await compliance_service.generate_soc2_report(start_dt, end_dt)
        elif framework == "ai_act":
            report = await compliance_service.generate_ai_act_report(start_dt, end_dt)
        else:
            raise HTTPException(status_code=400, detail="Invalid framework")
        
        if format == "pdf":
            # Generate PDF report
            pdf_content = await compliance_service.generate_pdf_report(report, framework)
            return Response(
                content=pdf_content,
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename={framework}_report_{start_date}_to_{end_date}.pdf"}
            )
        elif format == "csv":
            # Generate CSV report
            csv_content = await compliance_service.generate_csv_report(report, framework)
            return Response(
                content=csv_content,
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename={framework}_report_{start_date}_to_{end_date}.csv"}
            )
        else:
            return {"report": report, "framework": framework, "period": f"{start_date} to {end_date}"}
            
    except Exception as e:
        logger.error(f"Error generating compliance report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/reports/audit-trail")
async def get_audit_trail(
    start_date: str = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: str = Query(..., description="End date (YYYY-MM-DD)"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    action: Optional[str] = Query(None, description="Filter by action type")
):
    """Get audit trail for compliance reporting"""
    try:
        from datetime import datetime
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        audit_trail = await compliance_service.get_audit_trail(start_dt, end_dt, user_id, action)
        
        return {
            "audit_trail": audit_trail,
            "period": f"{start_date} to {end_date}",
            "total_events": len(audit_trail),
            "generated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting audit trail: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/reports/data-breach")
async def get_data_breach_report(
    start_date: str = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: str = Query(..., description="End date (YYYY-MM-DD)")
):
    """Get data breach report for GDPR compliance"""
    try:
        from datetime import datetime
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        breach_report = await compliance_service.generate_data_breach_report(start_dt, end_dt)
        
        return {
            "breach_report": breach_report,
            "period": f"{start_date} to {end_date}",
            "generated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating data breach report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/reports/risk-assessment")
async def get_risk_assessment_report():
    """Get current risk assessment for compliance"""
    try:
        risk_assessment = await compliance_service.generate_risk_assessment()
        
        return {
            "risk_assessment": risk_assessment,
            "generated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating risk assessment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/reports/schedule")
async def schedule_compliance_report(
    framework: str,
    frequency: str = Query(..., description="Report frequency (daily, weekly, monthly)"),
    recipients: List[str] = Query(..., description="Email recipients")
):
    """Schedule automated compliance reports"""
    try:
        schedule_id = await compliance_service.schedule_report(framework, frequency, recipients)
        
        return {
            "schedule_id": schedule_id,
            "framework": framework,
            "frequency": frequency,
            "recipients": recipients,
            "status": "scheduled",
            "created_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error scheduling compliance report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/reports/schedules")
async def get_scheduled_reports():
    """Get all scheduled compliance reports"""
    try:
        schedules = await compliance_service.get_scheduled_reports()
        
        return {
            "schedules": schedules,
            "total": len(schedules)
        }
        
    except Exception as e:
        logger.error(f"Error getting scheduled reports: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/reports/schedules/{schedule_id}")
async def cancel_scheduled_report(schedule_id: str):
    """Cancel a scheduled compliance report"""
    try:
        await compliance_service.cancel_scheduled_report(schedule_id)
        
        return {
            "schedule_id": schedule_id,
            "status": "cancelled",
            "cancelled_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error cancelling scheduled report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8009)
