"""
Case Management Service - Manages security cases and incidents
"""
from fastapi import FastAPI, HTTPException, Depends, status, Query
from sqlalchemy import create_engine, Column, String, DateTime, Text, JSON, Boolean, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import structlog
from typing import List, Optional, Dict, Any
from datetime import datetime
import json

from shared.config import settings
from shared.models import Case, SecurityEvent, CaseStatus, SeverityLevel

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
    title="SOCs Agent Case Management Service",
    description="Security case and incident management",
    version="1.0.0"
)

# Database setup
engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class CaseModel(Base):
    """Case database model"""
    __tablename__ = "cases"
    
    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    status = Column(String, default="open")
    severity = Column(String, nullable=False)
    events = Column(JSON, default=list)
    assigned_to = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime)
    notes = Column(JSON, default=list)
    actions_taken = Column(JSON, default=list)
    tenant_id = Column(String, nullable=False)


class EventModel(Base):
    """Event database model"""
    __tablename__ = "events"
    
    id = Column(String, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    source = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text)
    raw_data = Column(JSON)
    hostname = Column(String)
    ip_address = Column(String)
    user_id = Column(String)
    tags = Column(JSON, default=list)
    tenant_id = Column(String, nullable=False)


# Create tables
Base.metadata.create_all(bind=engine)


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "SOCs Agent Case Management Service",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.post("/cases", response_model=Case)
async def create_case(case_data: Dict[str, Any], db: Session = Depends(get_db)):
    """Create a new security case"""
    try:
        # Create case model
        case_model = CaseModel(
            id=str(case_data.get("id", "case-" + str(datetime.utcnow().timestamp()))),
            title=case_data["title"],
            description=case_data["description"],
            severity=case_data["severity"],
            events=case_data.get("events", []),
            tenant_id=case_data["tenant_id"]
        )
        
        db.add(case_model)
        db.commit()
        db.refresh(case_model)
        
        # Convert to Pydantic model
        case = Case(
            id=case_model.id,
            title=case_model.title,
            description=case_model.description,
            status=CaseStatus(case_model.status),
            severity=SeverityLevel(case_model.severity),
            events=[SecurityEvent(**event) for event in case_model.events],
            assigned_to=case_model.assigned_to,
            created_at=case_model.created_at,
            updated_at=case_model.updated_at,
            resolved_at=case_model.resolved_at,
            notes=case_model.notes,
            actions_taken=case_model.actions_taken,
            tenant_id=case_model.tenant_id
        )
        
        logger.info("Case created", case_id=case.id, title=case.title)
        return case
        
    except Exception as e:
        logger.error("Error creating case", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create case"
        )


@app.get("/cases", response_model=List[Case])
async def get_cases(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    status: Optional[str] = None,
    severity: Optional[str] = None,
    tenant_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get security cases with filtering"""
    try:
        query = db.query(CaseModel)
        
        if tenant_id:
            query = query.filter(CaseModel.tenant_id == tenant_id)
        if status:
            query = query.filter(CaseModel.status == status)
        if severity:
            query = query.filter(CaseModel.severity == severity)
        
        # Order by created_at descending
        query = query.order_by(CaseModel.created_at.desc())
        
        # Apply pagination
        cases = query.offset(offset).limit(limit).all()
        
        # Convert to Pydantic models
        result = []
        for case_model in cases:
            case = Case(
                id=case_model.id,
                title=case_model.title,
                description=case_model.description,
                status=CaseStatus(case_model.status),
                severity=SeverityLevel(case_model.severity),
                events=[SecurityEvent(**event) for event in case_model.events],
                assigned_to=case_model.assigned_to,
                created_at=case_model.created_at,
                updated_at=case_model.updated_at,
                resolved_at=case_model.resolved_at,
                notes=case_model.notes,
                actions_taken=case_model.actions_taken,
                tenant_id=case_model.tenant_id
            )
            result.append(case)
        
        logger.info("Cases retrieved", count=len(result), tenant_id=tenant_id)
        return result
        
    except Exception as e:
        logger.error("Error getting cases", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cases"
        )


@app.get("/cases/{case_id}", response_model=Case)
async def get_case(case_id: str, db: Session = Depends(get_db)):
    """Get a specific case by ID"""
    try:
        case_model = db.query(CaseModel).filter(CaseModel.id == case_id).first()
        
        if not case_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Case not found"
            )
        
        case = Case(
            id=case_model.id,
            title=case_model.title,
            description=case_model.description,
            status=CaseStatus(case_model.status),
            severity=SeverityLevel(case_model.severity),
            events=[SecurityEvent(**event) for event in case_model.events],
            assigned_to=case_model.assigned_to,
            created_at=case_model.created_at,
            updated_at=case_model.updated_at,
            resolved_at=case_model.resolved_at,
            notes=case_model.notes,
            actions_taken=case_model.actions_taken,
            tenant_id=case_model.tenant_id
        )
        
        return case
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting case", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get case"
        )


@app.put("/cases/{case_id}", response_model=Case)
async def update_case(
    case_id: str,
    update_data: Dict[str, Any],
    db: Session = Depends(get_db)
):
    """Update a case"""
    try:
        case_model = db.query(CaseModel).filter(CaseModel.id == case_id).first()
        
        if not case_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Case not found"
            )
        
        # Update fields
        for field, value in update_data.items():
            if hasattr(case_model, field):
                setattr(case_model, field, value)
        
        case_model.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(case_model)
        
        # Convert to Pydantic model
        case = Case(
            id=case_model.id,
            title=case_model.title,
            description=case_model.description,
            status=CaseStatus(case_model.status),
            severity=SeverityLevel(case_model.severity),
            events=[SecurityEvent(**event) for event in case_model.events],
            assigned_to=case_model.assigned_to,
            created_at=case_model.created_at,
            updated_at=case_model.updated_at,
            resolved_at=case_model.resolved_at,
            notes=case_model.notes,
            actions_taken=case_model.actions_taken,
            tenant_id=case_model.tenant_id
        )
        
        logger.info("Case updated", case_id=case_id)
        return case
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error updating case", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update case"
        )


@app.post("/cases/{case_id}/events")
async def add_event_to_case(
    case_id: str,
    event_data: Dict[str, Any],
    db: Session = Depends(get_db)
):
    """Add an event to a case"""
    try:
        case_model = db.query(CaseModel).filter(CaseModel.id == case_id).first()
        
        if not case_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Case not found"
            )
        
        # Add event to case
        case_model.events.append(event_data)
        case_model.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info("Event added to case", case_id=case_id, event_id=event_data.get("id"))
        return {"message": "Event added to case successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error adding event to case", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add event to case"
        )


@app.post("/cases/{case_id}/notes")
async def add_note_to_case(
    case_id: str,
    note: str,
    user_id: str,
    db: Session = Depends(get_db)
):
    """Add a note to a case"""
    try:
        case_model = db.query(CaseModel).filter(CaseModel.id == case_id).first()
        
        if not case_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Case not found"
            )
        
        # Add note
        note_entry = {
            "id": str(datetime.utcnow().timestamp()),
            "note": note,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        case_model.notes.append(note_entry)
        case_model.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info("Note added to case", case_id=case_id, user_id=user_id)
        return {"message": "Note added successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error adding note to case", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add note to case"
        )


@app.get("/cases/search")
async def search_cases(
    hostname: Optional[str] = None,
    status: Optional[str] = None,
    tenant_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Search cases by criteria"""
    try:
        query = db.query(CaseModel)
        
        if tenant_id:
            query = query.filter(CaseModel.tenant_id == tenant_id)
        if status:
            query = query.filter(CaseModel.status == status)
        if hostname:
            # Search in events for hostname
            query = query.filter(CaseModel.events.contains([{"hostname": hostname}]))
        
        cases = query.all()
        
        # Convert to dict format for API response
        result = []
        for case_model in cases:
            case_dict = {
                "id": case_model.id,
                "title": case_model.title,
                "description": case_model.description,
                "status": case_model.status,
                "severity": case_model.severity,
                "created_at": case_model.created_at.isoformat(),
                "tenant_id": case_model.tenant_id
            }
            result.append(case_dict)
        
        return result
        
    except Exception as e:
        logger.error("Error searching cases", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search cases"
        )


@app.get("/stats")
async def get_stats(tenant_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Get case statistics"""
    try:
        query = db.query(CaseModel)
        
        if tenant_id:
            query = query.filter(CaseModel.tenant_id == tenant_id)
        
        total_cases = query.count()
        open_cases = query.filter(CaseModel.status == "open").count()
        resolved_cases = query.filter(CaseModel.status == "resolved").count()
        
        # Severity breakdown
        critical_cases = query.filter(CaseModel.severity == "critical").count()
        high_cases = query.filter(CaseModel.severity == "high").count()
        medium_cases = query.filter(CaseModel.severity == "medium").count()
        low_cases = query.filter(CaseModel.severity == "low").count()
        
        return {
            "total_cases": total_cases,
            "open_cases": open_cases,
            "resolved_cases": resolved_cases,
            "severity_breakdown": {
                "critical": critical_cases,
                "high": high_cases,
                "medium": medium_cases,
                "low": low_cases
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Error getting stats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get statistics"
        )


@app.post("/cases/{case_id}/assign")
async def assign_case(
    case_id: str,
    assignee: str,
    db: Session = Depends(get_db)
):
    """Assign a case to a user"""
    try:
        case_model = db.query(CaseModel).filter(CaseModel.id == case_id).first()
        
        if not case_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Case not found"
            )
        
        case_model.assigned_to = assignee
        case_model.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info("Case assigned", case_id=case_id, assignee=assignee)
        return {"message": "Case assigned successfully", "assignee": assignee}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error assigning case", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to assign case"
        )


@app.post("/cases/{case_id}/status")
async def update_case_status(
    case_id: str,
    status: str,
    user_id: str,
    db: Session = Depends(get_db)
):
    """Update case status"""
    try:
        case_model = db.query(CaseModel).filter(CaseModel.id == case_id).first()
        
        if not case_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Case not found"
            )
        
        old_status = case_model.status
        case_model.status = status
        case_model.updated_at = datetime.utcnow()
        
        if status == "resolved":
            case_model.resolved_at = datetime.utcnow()
        
        # Add status change note
        status_note = {
            "id": str(datetime.utcnow().timestamp()),
            "note": f"Status changed from {old_status} to {status}",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "type": "status_change"
        }
        case_model.notes.append(status_note)
        
        db.commit()
        
        logger.info("Case status updated", case_id=case_id, old_status=old_status, new_status=status)
        return {"message": "Case status updated successfully", "status": status}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error updating case status", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update case status"
        )


@app.post("/cases/{case_id}/actions")
async def add_action_to_case(
    case_id: str,
    action_data: Dict[str, Any],
    db: Session = Depends(get_db)
):
    """Add an action taken to a case"""
    try:
        case_model = db.query(CaseModel).filter(CaseModel.id == case_id).first()
        
        if not case_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Case not found"
            )
        
        action_entry = {
            "id": str(datetime.utcnow().timestamp()),
            "action": action_data.get("action"),
            "description": action_data.get("description"),
            "user_id": action_data.get("user_id"),
            "timestamp": datetime.utcnow().isoformat(),
            "status": action_data.get("status", "completed")
        }
        
        case_model.actions_taken.append(action_entry)
        case_model.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info("Action added to case", case_id=case_id, action=action_entry["action"])
        return {"message": "Action added successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error adding action to case", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add action to case"
        )


@app.get("/cases/{case_id}/timeline")
async def get_case_timeline(case_id: str, db: Session = Depends(get_db)):
    """Get case timeline with all events, notes, and actions"""
    try:
        case_model = db.query(CaseModel).filter(CaseModel.id == case_id).first()
        
        if not case_model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Case not found"
            )
        
        timeline = []
        
        # Add case creation
        timeline.append({
            "type": "case_created",
            "timestamp": case_model.created_at.isoformat(),
            "description": f"Case '{case_model.title}' created",
            "user_id": "system"
        })
        
        # Add events
        for event in case_model.events:
            timeline.append({
                "type": "event",
                "timestamp": event.get("timestamp", case_model.created_at.isoformat()),
                "description": f"Security event: {event.get('title', 'Unknown')}",
                "severity": event.get("severity"),
                "source": event.get("source"),
                "event_id": event.get("id")
            })
        
        # Add notes
        for note in case_model.notes:
            timeline.append({
                "type": "note",
                "timestamp": note.get("timestamp", case_model.created_at.isoformat()),
                "description": note.get("note"),
                "user_id": note.get("user_id"),
                "note_type": note.get("type", "general")
            })
        
        # Add actions
        for action in case_model.actions_taken:
            timeline.append({
                "type": "action",
                "timestamp": action.get("timestamp", case_model.created_at.isoformat()),
                "description": f"Action taken: {action.get('action')} - {action.get('description')}",
                "user_id": action.get("user_id"),
                "status": action.get("status")
            })
        
        # Sort by timestamp
        timeline.sort(key=lambda x: x["timestamp"])
        
        return {
            "case_id": case_id,
            "timeline": timeline,
            "total_events": len(case_model.events),
            "total_notes": len(case_model.notes),
            "total_actions": len(case_model.actions_taken)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting case timeline", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get case timeline"
        )


@app.get("/cases/analytics")
async def get_case_analytics(
    tenant_id: Optional[str] = None,
    days: int = 30,
    db: Session = Depends(get_db)
):
    """Get case analytics and metrics"""
    try:
        query = db.query(CaseModel)
        
        if tenant_id:
            query = query.filter(CaseModel.tenant_id == tenant_id)
        
        # Filter by date range
        from datetime import timedelta
        start_date = datetime.utcnow() - timedelta(days=days)
        query = query.filter(CaseModel.created_at >= start_date)
        
        cases = query.all()
        
        # Calculate metrics
        total_cases = len(cases)
        open_cases = len([c for c in cases if c.status == "open"])
        resolved_cases = len([c for c in cases if c.status == "resolved"])
        
        # Average resolution time
        resolved_with_time = [c for c in cases if c.resolved_at and c.created_at]
        if resolved_with_time:
            resolution_times = [(c.resolved_at - c.created_at).total_seconds() / 3600 for c in resolved_with_time]
            avg_resolution_time = sum(resolution_times) / len(resolution_times)
        else:
            avg_resolution_time = 0
        
        # Cases by severity
        severity_counts = {}
        for case in cases:
            severity = case.severity
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        # Cases by status
        status_counts = {}
        for case in cases:
            status = case.status
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Cases created by day
        daily_counts = {}
        for case in cases:
            day = case.created_at.strftime("%Y-%m-%d")
            daily_counts[day] = daily_counts.get(day, 0) + 1
        
        return {
            "period_days": days,
            "total_cases": total_cases,
            "open_cases": open_cases,
            "resolved_cases": resolved_cases,
            "resolution_rate": (resolved_cases / total_cases * 100) if total_cases > 0 else 0,
            "avg_resolution_time_hours": round(avg_resolution_time, 2),
            "severity_breakdown": severity_counts,
            "status_breakdown": status_counts,
            "daily_counts": daily_counts,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Error getting case analytics", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get case analytics"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=8004,
        reload=True,
        log_level=settings.log_level.lower()
    )
