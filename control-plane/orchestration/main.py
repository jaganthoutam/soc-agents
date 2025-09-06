"""
Orchestration Engine - Core coordinator for incident response workflows
"""
from fastapi import FastAPI, HTTPException, Depends, status
from kafka import KafkaConsumer, KafkaProducer
import json
import asyncio
import structlog
from typing import Dict, Any, List
import httpx
from datetime import datetime

from shared.config import settings
from shared.models import SecurityEvent, Case, Action, ActionType, CaseStatus
from incident_response import IncidentResponseEngine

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
    title="SOCs Agent Orchestration Engine",
    description="Core orchestration service for incident response",
    version="1.0.0"
)

# Kafka producer for actions
producer = KafkaProducer(
    bootstrap_servers=settings.kafka_bootstrap_servers,
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    key_serializer=lambda k: k.encode('utf-8') if k else None
)

# Service URLs
AI_AGENTS_SERVICE_URL = "http://ai-agents:8003"
CASE_MANAGEMENT_SERVICE_URL = "http://case-management:8004"
POLICY_ENGINE_URL = "http://policy-engine:8006"


class OrchestrationEngine:
    """Main orchestration engine class"""
    
    def __init__(self):
        self.running = False
        self.consumer = None
        self.incident_response = IncidentResponseEngine()
    
    async def start(self):
        """Start the orchestration engine"""
        self.running = True
        self.consumer = KafkaConsumer(
            settings.kafka_security_events_topic,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            group_id='orchestration-engine'
        )
        
        logger.info("Orchestration engine started")
        
        # Start processing events in background
        asyncio.create_task(self.process_events())
    
    async def stop(self):
        """Stop the orchestration engine"""
        self.running = False
        if self.consumer:
            self.consumer.close()
        logger.info("Orchestration engine stopped")
    
    async def process_events(self):
        """Process security events from Kafka"""
        while self.running:
            try:
                # Poll for messages
                message_batch = self.consumer.poll(timeout_ms=1000)
                
                for topic_partition, messages in message_batch.items():
                    for message in messages:
                        await self.handle_security_event(message.value)
                        
            except Exception as e:
                logger.error("Error processing events", error=str(e))
                await asyncio.sleep(1)
    
    async def handle_security_event(self, event_data: Dict[str, Any]):
        """Handle a security event"""
        try:
            event = SecurityEvent(**event_data)
            logger.info("Processing security event", event_id=str(event.id), event_type=event.event_type)
            
            # Check if this event should create a new case or be added to existing case
            case = await self.get_or_create_case(event)
            
            # Trigger automated incident response
            response_id = await self.incident_response.process_event(event)
            if response_id:
                logger.info("Incident response triggered", response_id=response_id, event_id=str(event.id))
            
            # Send to AI agents for analysis
            if settings.enable_ai_agents:
                await self.analyze_with_ai_agents(event, case)
            
            # Check policies before taking action
            if settings.enable_policy_engine:
                await self.check_policies(event, case)
            
        except Exception as e:
            logger.error("Error handling security event", error=str(e), event_data=event_data)
    
    async def get_or_create_case(self, event: SecurityEvent) -> Case:
        """Get existing case or create new one"""
        try:
            # Check if there's an existing open case for the same host
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{CASE_MANAGEMENT_SERVICE_URL}/cases/search",
                    params={
                        "hostname": event.hostname,
                        "status": "open",
                        "tenant_id": event.tenant_id
                    }
                )
                
                if response.status_code == 200:
                    cases = response.json()
                    if cases:
                        return Case(**cases[0])
                
                # Create new case
                case_data = {
                    "title": f"Security Event: {event.title}",
                    "description": event.description,
                    "severity": event.severity,
                    "events": [event.dict()],
                    "tenant_id": event.tenant_id
                }
                
                response = await client.post(
                    f"{CASE_MANAGEMENT_SERVICE_URL}/cases",
                    json=case_data
                )
                
                if response.status_code == 201:
                    return Case(**response.json())
                else:
                    raise Exception(f"Failed to create case: {response.text}")
                    
        except Exception as e:
            logger.error("Error getting or creating case", error=str(e), event_id=str(event.id))
            raise
    
    async def analyze_with_ai_agents(self, event: SecurityEvent, case: Case):
        """Send event to AI agents for analysis"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{AI_AGENTS_SERVICE_URL}/analyze",
                    json={
                        "event": event.dict(),
                        "case": case.dict()
                    }
                )
                
                if response.status_code == 200:
                    analysis = response.json()
                    logger.info("AI analysis completed", event_id=str(event.id), case_id=str(case.id))
                    
                    # Process recommended actions
                    await self.process_ai_recommendations(analysis, case)
                else:
                    logger.error("AI analysis failed", event_id=str(event.id), status_code=response.status_code)
                    
        except Exception as e:
            logger.error("Error in AI analysis", error=str(e), event_id=str(event.id))
    
    async def process_ai_recommendations(self, analysis: Dict[str, Any], case: Case):
        """Process AI agent recommendations"""
        try:
            recommended_actions = analysis.get("recommended_actions", [])
            
            for action_type in recommended_actions:
                # Create action
                action = Action(
                    case_id=case.id,
                    action_type=ActionType(action_type),
                    parameters=analysis.get("parameters", {}),
                    status="pending"
                )
                
                # Send to action queue
                await self.queue_action(action)
                
        except Exception as e:
            logger.error("Error processing AI recommendations", error=str(e), case_id=str(case.id))
    
    async def check_policies(self, event: SecurityEvent, case: Case):
        """Check policies before executing actions"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{POLICY_ENGINE_URL}/evaluate",
                    json={
                        "event": event.dict(),
                        "case": case.dict()
                    }
                )
                
                if response.status_code == 200:
                    policy_result = response.json()
                    if not policy_result.get("allowed", True):
                        logger.warning("Action blocked by policy", 
                                    event_id=str(event.id), 
                                    reason=policy_result.get("reason"))
                        return False
                
                return True
                
        except Exception as e:
            logger.error("Error checking policies", error=str(e), event_id=str(event.id))
            return True  # Allow by default if policy check fails
    
    async def queue_action(self, action: Action):
        """Queue an action for execution"""
        try:
            # Send to actions topic
            producer.send(
                settings.kafka_actions_topic,
                key=str(action.case_id),
                value=action.dict()
            )
            producer.flush()
            
            logger.info("Action queued", action_id=str(action.id), action_type=action.action_type)
            
        except Exception as e:
            logger.error("Error queueing action", error=str(e), action_id=str(action.id))


# Global orchestration engine instance
orchestration_engine = OrchestrationEngine()


@app.on_event("startup")
async def startup_event():
    """Start the orchestration engine on startup"""
    await orchestration_engine.start()


@app.on_event("shutdown")
async def shutdown_event():
    """Stop the orchestration engine on shutdown"""
    await orchestration_engine.stop()


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "SOCs Agent Orchestration Engine",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "engine_running": orchestration_engine.running
    }


@app.post("/cases/{case_id}/actions")
async def execute_action(
    case_id: str,
    action_type: str,
    parameters: Dict[str, Any],
    user_id: str
):
    """Execute an action on a case"""
    try:
        # Create action
        action = Action(
            case_id=case_id,
            action_type=ActionType(action_type),
            parameters=parameters,
            status="pending"
        )
        
        # Queue action
        await orchestration_engine.queue_action(action)
        
        return {
            "action_id": str(action.id),
            "status": "queued",
            "message": "Action queued for execution"
        }
        
    except Exception as e:
        logger.error("Error executing action", error=str(e), case_id=case_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to execute action"
        )


@app.get("/stats")
async def get_stats():
    """Get orchestration engine statistics"""
    return {
        "engine_running": orchestration_engine.running,
        "timestamp": datetime.utcnow().isoformat(),
        "kafka_connected": True  # Simplified for now
    }


@app.get("/responses")
async def get_active_responses():
    """Get all active incident responses"""
    try:
        responses = orchestration_engine.incident_response.get_all_responses()
        return {
            "responses": responses,
            "count": len(responses),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error("Error getting active responses", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get active responses"
        )


@app.get("/responses/{response_id}")
async def get_response_status(response_id: str):
    """Get status of a specific incident response"""
    try:
        response = orchestration_engine.incident_response.get_response_status(response_id)
        if not response:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Response not found"
            )
        
        return {
            "response_id": response_id,
            "status": response,
            "timestamp": datetime.utcnow().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting response status", error=str(e), response_id=response_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get response status"
        )


@app.get("/playbooks")
async def get_playbooks():
    """Get all available response playbooks"""
    try:
        playbooks = []
        for playbook in orchestration_engine.incident_response.playbooks.values():
            playbooks.append({
                "id": playbook.id,
                "name": playbook.name,
                "description": playbook.description,
                "trigger_conditions": playbook.trigger_conditions,
                "priority": playbook.priority,
                "enabled": playbook.enabled,
                "step_count": len(playbook.steps)
            })
        
        return {
            "playbooks": playbooks,
            "count": len(playbooks),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error("Error getting playbooks", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get playbooks"
        )


@app.post("/playbooks/{playbook_id}/trigger")
async def trigger_playbook(playbook_id: str, event_data: Dict[str, Any]):
    """Manually trigger a playbook for an event"""
    try:
        # Create SecurityEvent from provided data
        event = SecurityEvent(**event_data)
        
        # Get the playbook
        playbook = orchestration_engine.incident_response.playbooks.get(playbook_id)
        if not playbook:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Playbook not found"
            )
        
        if not playbook.enabled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Playbook is disabled"
            )
        
        # Execute playbook
        response_id = f"manual_{playbook_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        asyncio.create_task(
            orchestration_engine.incident_response._execute_playbook(response_id, playbook, event)
        )
        
        return {
            "response_id": response_id,
            "playbook_id": playbook_id,
            "status": "triggered",
            "message": "Playbook triggered successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error triggering playbook", error=str(e), playbook_id=playbook_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to trigger playbook"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=8002,
        reload=True,
        log_level=settings.log_level.lower()
    )
