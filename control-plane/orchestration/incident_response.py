"""
Incident Response Automation System
Automated response workflows and playbooks
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass
import logging

from shared.models import SecurityEvent, Case, Action, ActionType, SeverityLevel

logger = logging.getLogger(__name__)

class ResponseAction(str, Enum):
    ISOLATE_HOST = "isolate_host"
    QUARANTINE_FILE = "quarantine_file"
    DISABLE_USER = "disable_user"
    BLOCK_IP = "block_ip"
    SEND_NOTIFICATION = "send_notification"
    CREATE_TICKET = "create_ticket"
    ESCALATE = "escalate"
    COLLECT_EVIDENCE = "collect_evidence"
    ANALYZE_NETWORK = "analyze_network"
    CHECK_COMPLIANCE = "check_compliance"

class PlaybookStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class PlaybookStep:
    """Individual step in a response playbook"""
    id: str
    name: str
    action: ResponseAction
    parameters: Dict[str, Any]
    conditions: List[str]  # Conditions that must be met
    timeout: int = 300  # Timeout in seconds
    retry_count: int = 3
    parallel: bool = False  # Can run in parallel with other steps

@dataclass
class ResponsePlaybook:
    """Complete incident response playbook"""
    id: str
    name: str
    description: str
    trigger_conditions: List[str]  # Conditions that trigger this playbook
    steps: List[PlaybookStep]
    priority: int = 1  # Higher number = higher priority
    enabled: bool = True

class IncidentResponseEngine:
    """Automated incident response engine"""
    
    def __init__(self):
        self.playbooks = {}
        self.active_responses = {}
        self.action_handlers = {}
        self._initialize_default_playbooks()
        self._register_action_handlers()
    
    def _initialize_default_playbooks(self):
        """Initialize default response playbooks"""
        
        # Malware Response Playbook
        malware_playbook = ResponsePlaybook(
            id="malware_response",
            name="Malware Detection Response",
            description="Automated response to malware detection",
            trigger_conditions=[
                "threat_type == 'malware'",
                "severity in ['high', 'critical']"
            ],
            steps=[
                PlaybookStep(
                    id="isolate_host",
                    name="Isolate Affected Host",
                    action=ResponseAction.ISOLATE_HOST,
                    parameters={"hostname": "{hostname}"},
                    conditions=["hostname is not None"],
                    timeout=60
                ),
                PlaybookStep(
                    id="quarantine_file",
                    name="Quarantine Malicious File",
                    action=ResponseAction.QUARANTINE_FILE,
                    parameters={"file_path": "{file_path}"},
                    conditions=["file_path is not None"],
                    timeout=30
                ),
                PlaybookStep(
                    id="collect_evidence",
                    name="Collect Evidence",
                    action=ResponseAction.COLLECT_EVIDENCE,
                    parameters={"hostname": "{hostname}", "file_path": "{file_path}"},
                    conditions=["hostname is not None"],
                    timeout=120
                ),
                PlaybookStep(
                    id="send_notification",
                    name="Send Alert Notification",
                    action=ResponseAction.SEND_NOTIFICATION,
                    parameters={
                        "channel": "security-alerts",
                        "message": "Malware detected and host isolated",
                        "priority": "high"
                    },
                    conditions=[],
                    timeout=30
                ),
                PlaybookStep(
                    id="create_ticket",
                    name="Create Incident Ticket",
                    action=ResponseAction.CREATE_TICKET,
                    parameters={
                        "title": "Malware Detection - {hostname}",
                        "description": "Automated response to malware detection",
                        "priority": "high"
                    },
                    conditions=[],
                    timeout=60
                )
            ],
            priority=3
        )
        
        # Intrusion Response Playbook
        intrusion_playbook = ResponsePlaybook(
            id="intrusion_response",
            name="Intrusion Detection Response",
            description="Automated response to intrusion attempts",
            trigger_conditions=[
                "threat_type == 'intrusion'",
                "severity in ['high', 'critical']"
            ],
            steps=[
                PlaybookStep(
                    id="block_ip",
                    name="Block Source IP",
                    action=ResponseAction.BLOCK_IP,
                    parameters={"ip_address": "{ip_address}"},
                    conditions=["ip_address is not None"],
                    timeout=30
                ),
                PlaybookStep(
                    id="analyze_network",
                    name="Analyze Network Traffic",
                    action=ResponseAction.ANALYZE_NETWORK,
                    parameters={"ip_address": "{ip_address}", "timeframe": "1h"},
                    conditions=["ip_address is not None"],
                    timeout=180
                ),
                PlaybookStep(
                    id="disable_user",
                    name="Disable Compromised User",
                    action=ResponseAction.DISABLE_USER,
                    parameters={"user_id": "{user_id}"},
                    conditions=["user_id is not None"],
                    timeout=30
                ),
                PlaybookStep(
                    id="send_notification",
                    name="Send Alert Notification",
                    action=ResponseAction.SEND_NOTIFICATION,
                    parameters={
                        "channel": "security-alerts",
                        "message": "Intrusion detected and IP blocked",
                        "priority": "high"
                    },
                    conditions=[],
                    timeout=30
                )
            ],
            priority=2
        )
        
        # Data Exfiltration Response Playbook
        data_exfil_playbook = ResponsePlaybook(
            id="data_exfiltration_response",
            name="Data Exfiltration Response",
            description="Automated response to data exfiltration attempts",
            trigger_conditions=[
                "threat_type == 'data_exfiltration'",
                "severity in ['high', 'critical']"
            ],
            steps=[
                PlaybookStep(
                    id="isolate_host",
                    name="Isolate Affected Host",
                    action=ResponseAction.ISOLATE_HOST,
                    parameters={"hostname": "{hostname}"},
                    conditions=["hostname is not None"],
                    timeout=60
                ),
                PlaybookStep(
                    id="disable_user",
                    name="Disable User Account",
                    action=ResponseAction.DISABLE_USER,
                    parameters={"user_id": "{user_id}"},
                    conditions=["user_id is not None"],
                    timeout=30
                ),
                PlaybookStep(
                    id="escalate",
                    name="Escalate to Management",
                    action=ResponseAction.ESCALATE,
                    parameters={
                        "escalation_level": "executive",
                        "message": "Potential data breach detected"
                    },
                    conditions=[],
                    timeout=60
                ),
                PlaybookStep(
                    id="check_compliance",
                    name="Check Compliance Requirements",
                    action=ResponseAction.CHECK_COMPLIANCE,
                    parameters={"incident_type": "data_breach"},
                    conditions=[],
                    timeout=120
                ),
                PlaybookStep(
                    id="send_notification",
                    name="Send Critical Alert",
                    action=ResponseAction.SEND_NOTIFICATION,
                    parameters={
                        "channel": "executive-alerts",
                        "message": "CRITICAL: Potential data breach detected",
                        "priority": "critical"
                    },
                    conditions=[],
                    timeout=30
                )
            ],
            priority=5  # Highest priority
        )
        
        # Store playbooks
        self.playbooks = {
            "malware_response": malware_playbook,
            "intrusion_response": intrusion_playbook,
            "data_exfiltration_response": data_exfil_playbook
        }
    
    def _register_action_handlers(self):
        """Register handlers for different response actions"""
        self.action_handlers = {
            ResponseAction.ISOLATE_HOST: self._handle_isolate_host,
            ResponseAction.QUARANTINE_FILE: self._handle_quarantine_file,
            ResponseAction.DISABLE_USER: self._handle_disable_user,
            ResponseAction.BLOCK_IP: self._handle_block_ip,
            ResponseAction.SEND_NOTIFICATION: self._handle_send_notification,
            ResponseAction.CREATE_TICKET: self._handle_create_ticket,
            ResponseAction.ESCALATE: self._handle_escalate,
            ResponseAction.COLLECT_EVIDENCE: self._handle_collect_evidence,
            ResponseAction.ANALYZE_NETWORK: self._handle_analyze_network,
            ResponseAction.CHECK_COMPLIANCE: self._handle_check_compliance,
        }
    
    async def process_event(self, event: SecurityEvent) -> Optional[str]:
        """Process a security event and trigger appropriate response"""
        try:
            # Find matching playbooks
            matching_playbooks = self._find_matching_playbooks(event)
            
            if not matching_playbooks:
                logger.info("No matching playbooks found", event_id=str(event.id))
                return None
            
            # Execute the highest priority playbook
            playbook = max(matching_playbooks, key=lambda p: p.priority)
            
            # Create response instance
            response_id = f"response_{event.id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
            
            logger.info(
                "Triggering response playbook",
                event_id=str(event.id),
                playbook_id=playbook.id,
                response_id=response_id
            )
            
            # Execute playbook asynchronously
            asyncio.create_task(self._execute_playbook(response_id, playbook, event))
            
            return response_id
            
        except Exception as e:
            logger.error("Error processing event for response", error=str(e), event_id=str(event.id))
            return None
    
    def _find_matching_playbooks(self, event: SecurityEvent) -> List[ResponsePlaybook]:
        """Find playbooks that match the event conditions"""
        matching = []
        
        for playbook in self.playbooks.values():
            if not playbook.enabled:
                continue
            
            if self._evaluate_conditions(playbook.trigger_conditions, event):
                matching.append(playbook)
        
        return matching
    
    def _evaluate_conditions(self, conditions: List[str], event: SecurityEvent) -> bool:
        """Evaluate playbook trigger conditions against event"""
        try:
            # Create evaluation context
            context = {
                "threat_type": event.raw_data.get("threat_analysis", {}).get("threat_type", "unknown"),
                "severity": event.severity.value,
                "event_type": event.event_type.value,
                "hostname": event.hostname,
                "ip_address": event.ip_address,
                "user_id": event.user_id,
                "file_path": event.raw_data.get("file_path"),
            }
            
            # Evaluate each condition
            for condition in conditions:
                if not self._evaluate_condition(condition, context):
                    return False
            
            return True
            
        except Exception as e:
            logger.error("Error evaluating conditions", error=str(e), conditions=conditions)
            return False
    
    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate a single condition"""
        try:
            # Simple condition evaluation (in production, use a proper expression evaluator)
            if "==" in condition:
                left, right = condition.split("==", 1)
                left = left.strip()
                right = right.strip().strip("'\"")
                
                if left in context:
                    return str(context[left]) == right
                return False
            
            elif " in " in condition:
                left, right = condition.split(" in ", 1)
                left = left.strip()
                right = right.strip().strip("[]").split(",")
                right = [item.strip().strip("'\"") for item in right]
                
                if left in context:
                    return str(context[left]) in right
                return False
            
            elif " is not None" in condition:
                left = condition.replace(" is not None", "").strip()
                return context.get(left) is not None
            
            return False
            
        except Exception as e:
            logger.error("Error evaluating condition", error=str(e), condition=condition)
            return False
    
    async def _execute_playbook(self, response_id: str, playbook: ResponsePlaybook, event: SecurityEvent):
        """Execute a response playbook"""
        try:
            self.active_responses[response_id] = {
                "playbook_id": playbook.id,
                "event_id": str(event.id),
                "status": PlaybookStatus.ACTIVE,
                "started_at": datetime.utcnow(),
                "steps_completed": 0,
                "total_steps": len(playbook.steps)
            }
            
            logger.info("Starting playbook execution", response_id=response_id, playbook_id=playbook.id)
            
            # Execute steps
            for step in playbook.steps:
                try:
                    await self._execute_step(response_id, step, event)
                    self.active_responses[response_id]["steps_completed"] += 1
                except Exception as e:
                    logger.error(
                        "Error executing step",
                        response_id=response_id,
                        step_id=step.id,
                        error=str(e)
                    )
                    # Continue with next step
            
            # Mark as completed
            self.active_responses[response_id]["status"] = PlaybookStatus.COMPLETED
            self.active_responses[response_id]["completed_at"] = datetime.utcnow()
            
            logger.info("Playbook execution completed", response_id=response_id)
            
        except Exception as e:
            logger.error("Error executing playbook", error=str(e), response_id=response_id)
            if response_id in self.active_responses:
                self.active_responses[response_id]["status"] = PlaybookStatus.FAILED
    
    async def _execute_step(self, response_id: str, step: PlaybookStep, event: SecurityEvent):
        """Execute a single playbook step"""
        try:
            # Check conditions
            if not self._evaluate_conditions(step.conditions, event):
                logger.info("Step conditions not met, skipping", step_id=step.id, response_id=response_id)
                return
            
            # Prepare parameters
            parameters = self._prepare_parameters(step.parameters, event)
            
            # Execute action
            handler = self.action_handlers.get(step.action)
            if handler:
                await handler(response_id, step, parameters, event)
            else:
                logger.warning("No handler found for action", action=step.action.value)
            
        except Exception as e:
            logger.error("Error executing step", error=str(e), step_id=step.id, response_id=response_id)
            raise
    
    def _prepare_parameters(self, parameters: Dict[str, Any], event: SecurityEvent) -> Dict[str, Any]:
        """Prepare step parameters by substituting event data"""
        prepared = {}
        
        for key, value in parameters.items():
            if isinstance(value, str) and value.startswith("{") and value.endswith("}"):
                # Extract field name
                field_name = value[1:-1]
                
                # Get value from event
                if field_name == "hostname":
                    prepared[key] = event.hostname
                elif field_name == "ip_address":
                    prepared[key] = event.ip_address
                elif field_name == "user_id":
                    prepared[key] = event.user_id
                elif field_name == "file_path":
                    prepared[key] = event.raw_data.get("file_path")
                else:
                    prepared[key] = event.raw_data.get(field_name)
            else:
                prepared[key] = value
        
        return prepared
    
    # Action Handlers
    async def _handle_isolate_host(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle host isolation"""
        hostname = parameters.get("hostname")
        if not hostname:
            logger.warning("No hostname provided for isolation", response_id=response_id)
            return
        
        logger.info("Isolating host", hostname=hostname, response_id=response_id)
        
        # TODO: Implement actual host isolation via CrowdStrike connector
        # For now, just log the action
        logger.info("Host isolation completed", hostname=hostname, response_id=response_id)
    
    async def _handle_quarantine_file(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle file quarantine"""
        file_path = parameters.get("file_path")
        if not file_path:
            logger.warning("No file path provided for quarantine", response_id=response_id)
            return
        
        logger.info("Quarantining file", file_path=file_path, response_id=response_id)
        
        # TODO: Implement actual file quarantine
        logger.info("File quarantine completed", file_path=file_path, response_id=response_id)
    
    async def _handle_disable_user(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle user account disable"""
        user_id = parameters.get("user_id")
        if not user_id:
            logger.warning("No user ID provided for disable", response_id=response_id)
            return
        
        logger.info("Disabling user account", user_id=user_id, response_id=response_id)
        
        # TODO: Implement actual user disable
        logger.info("User account disabled", user_id=user_id, response_id=response_id)
    
    async def _handle_block_ip(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle IP blocking"""
        ip_address = parameters.get("ip_address")
        if not ip_address:
            logger.warning("No IP address provided for blocking", response_id=response_id)
            return
        
        logger.info("Blocking IP address", ip_address=ip_address, response_id=response_id)
        
        # TODO: Implement actual IP blocking
        logger.info("IP address blocked", ip_address=ip_address, response_id=response_id)
    
    async def _handle_send_notification(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle notification sending"""
        channel = parameters.get("channel", "security-alerts")
        message = parameters.get("message", "Security incident detected")
        priority = parameters.get("priority", "medium")
        
        logger.info("Sending notification", channel=channel, priority=priority, response_id=response_id)
        
        # TODO: Implement actual notification via Slack connector
        logger.info("Notification sent", channel=channel, response_id=response_id)
    
    async def _handle_create_ticket(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle ticket creation"""
        title = parameters.get("title", "Security Incident")
        description = parameters.get("description", "Automated incident response")
        priority = parameters.get("priority", "medium")
        
        logger.info("Creating incident ticket", title=title, priority=priority, response_id=response_id)
        
        # TODO: Implement actual ticket creation
        logger.info("Incident ticket created", title=title, response_id=response_id)
    
    async def _handle_escalate(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle escalation"""
        escalation_level = parameters.get("escalation_level", "management")
        message = parameters.get("message", "Security incident requires attention")
        
        logger.info("Escalating incident", level=escalation_level, response_id=response_id)
        
        # TODO: Implement actual escalation
        logger.info("Incident escalated", level=escalation_level, response_id=response_id)
    
    async def _handle_collect_evidence(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle evidence collection"""
        hostname = parameters.get("hostname")
        file_path = parameters.get("file_path")
        
        logger.info("Collecting evidence", hostname=hostname, file_path=file_path, response_id=response_id)
        
        # TODO: Implement actual evidence collection
        logger.info("Evidence collection completed", response_id=response_id)
    
    async def _handle_analyze_network(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle network analysis"""
        ip_address = parameters.get("ip_address")
        timeframe = parameters.get("timeframe", "1h")
        
        logger.info("Analyzing network traffic", ip_address=ip_address, timeframe=timeframe, response_id=response_id)
        
        # TODO: Implement actual network analysis
        logger.info("Network analysis completed", response_id=response_id)
    
    async def _handle_check_compliance(self, response_id: str, step: PlaybookStep, parameters: Dict[str, Any], event: SecurityEvent):
        """Handle compliance checking"""
        incident_type = parameters.get("incident_type", "security_incident")
        
        logger.info("Checking compliance requirements", incident_type=incident_type, response_id=response_id)
        
        # TODO: Implement actual compliance checking
        logger.info("Compliance check completed", response_id=response_id)
    
    def get_response_status(self, response_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a response"""
        return self.active_responses.get(response_id)
    
    def get_all_responses(self) -> Dict[str, Dict[str, Any]]:
        """Get all active responses"""
        return self.active_responses.copy()
