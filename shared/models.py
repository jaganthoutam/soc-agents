"""
Shared data models for the SOCs Agent platform
"""
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from uuid import UUID, uuid4
from pydantic import BaseModel, Field


class SeverityLevel(str, Enum):
    """Security event severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EventType(str, Enum):
    """Types of security events"""
    MALWARE = "malware"
    INTRUSION = "intrusion"
    DATA_BREACH = "data_breach"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    POLICY_VIOLATION = "policy_violation"
    UNAUTHORIZED_ACCESS = "unauthorized_access"


class CaseStatus(str, Enum):
    """Case management status"""
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    CLOSED = "closed"
    ESCALATED = "escalated"


class ActionType(str, Enum):
    """Types of automated actions"""
    ISOLATE_HOST = "isolate_host"
    QUARANTINE_FILE = "quarantine_file"
    DISABLE_USER = "disable_user"
    BLOCK_IP = "block_ip"
    SEND_NOTIFICATION = "send_notification"
    CREATE_TICKET = "create_ticket"
    ESCALATE = "escalate"


class SecurityEvent(BaseModel):
    """Base security event model"""
    id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    source: str
    event_type: EventType
    severity: SeverityLevel
    title: str
    description: str
    raw_data: Dict[str, Any]
    hostname: Optional[str] = None
    ip_address: Optional[str] = None
    user_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    tenant_id: str


class Case(BaseModel):
    """Security case/incident model"""
    id: UUID = Field(default_factory=uuid4)
    title: str
    description: str
    status: CaseStatus = CaseStatus.OPEN
    severity: SeverityLevel
    events: List[SecurityEvent] = Field(default_factory=list)
    assigned_to: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    notes: List[str] = Field(default_factory=list)
    actions_taken: List[Dict[str, Any]] = Field(default_factory=list)
    tenant_id: str


class Action(BaseModel):
    """Automated action model"""
    id: UUID = Field(default_factory=uuid4)
    case_id: UUID
    action_type: ActionType
    parameters: Dict[str, Any]
    status: str = "pending"  # pending, executing, completed, failed
    created_at: datetime = Field(default_factory=datetime.utcnow)
    executed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    approved_by: Optional[str] = None


class AgentResponse(BaseModel):
    """AI Agent response model"""
    agent_id: str
    case_id: UUID
    analysis: str
    recommended_actions: List[ActionType]
    confidence_score: float = Field(ge=0.0, le=1.0)
    reasoning: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PolicyDecision(BaseModel):
    """Policy engine decision model"""
    policy_id: str
    decision: bool  # allow or deny
    reason: str
    conditions_met: List[str]
    created_at: datetime = Field(default_factory=datetime.utcnow)


class User(BaseModel):
    """User model for authentication"""
    id: UUID = Field(default_factory=uuid4)
    username: str
    email: str
    full_name: str
    roles: List[str] = Field(default_factory=list)
    tenant_id: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None


class Tenant(BaseModel):
    """Multi-tenant organization model"""
    id: str
    name: str
    domain: str
    settings: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True


class ConnectorConfig(BaseModel):
    """External connector configuration"""
    connector_id: str
    name: str
    type: str  # edr, siem, ticketing, etc.
    config: Dict[str, Any]
    is_enabled: bool = True
    last_health_check: Optional[datetime] = None
    tenant_id: str


class AuditLog(BaseModel):
    """Audit logging model"""
    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: Optional[str] = None
    action: str
    resource: str
    resource_id: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ComplianceEvent(BaseModel):
    """Compliance event model"""
    id: str = Field(default_factory=lambda: str(uuid4()))
    framework: str  # gdpr, hipaa, soc2, ai_act
    event_type: str
    severity: SeverityLevel
    description: str
    details: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    resolved: bool = False


class ThreatIntelligence(BaseModel):
    """Threat intelligence model"""
    id: str = Field(default_factory=lambda: str(uuid4()))
    indicator: str
    source: str
    threat_level: str  # low, medium, high, critical
    confidence: float = Field(ge=0.0, le=1.0)
    details: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class Notification(BaseModel):
    """Notification model"""
    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    title: str
    message: str
    notification_type: str  # alert, info, warning, error
    channel: str  # email, slack, webhook
    sent: bool = False
    sent_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Role(BaseModel):
    """Role model for RBAC"""
    id: str
    name: str
    description: str
    permissions: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Permission(BaseModel):
    """Permission model for RBAC"""
    id: str
    name: str
    resource: str
    action: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
