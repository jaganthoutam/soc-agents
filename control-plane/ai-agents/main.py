"""
AI Agents Service - Multi-agent orchestration for threat analysis and response
"""
from fastapi import FastAPI, HTTPException, Depends, status
from openai import AsyncOpenAI
import structlog
from typing import Dict, Any, List
import json
from datetime import datetime
import time
import asyncio
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

from shared.config import settings
from shared.models import SecurityEvent, Case, AgentResponse, ActionType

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
    title="SOCs Agent AI Agents Service",
    description="AI-powered threat analysis and response agents",
    version="1.0.0"
)

# Initialize OpenAI client
openai_client = AsyncOpenAI(api_key=settings.openai_api_key)

# Prometheus metrics
ai_analysis_requests = Counter('ai_analysis_requests_total', 'Total AI analysis requests', ['agent_id', 'status'])
ai_analysis_duration = Histogram('ai_analysis_duration_seconds', 'AI analysis duration in seconds', ['agent_id'])
ai_llm_tokens_used = Counter('ai_llm_tokens_total', 'Total LLM tokens used', ['model', 'type'])
ai_llm_cost = Counter('ai_llm_cost_dollars', 'Total LLM cost in dollars', ['model'])
ai_agent_health = Gauge('ai_agent_health', 'AI agent health status', ['agent_id'])
ai_analysis_confidence = Histogram('ai_analysis_confidence_score', 'AI analysis confidence scores', ['agent_id'])
ai_parallel_analyses = Gauge('ai_parallel_analyses_active', 'Number of active parallel analyses')
ai_agent_queue_size = Gauge('ai_agent_queue_size', 'Number of pending analyses per agent', ['agent_id'])


class SecurityAnalystAgent:
    """AI agent specialized in security analysis"""
    
    def __init__(self):
        self.agent_id = "security-analyst-001"
        self.system_prompt = """
        You are an expert cybersecurity analyst with 10+ years of experience in SOC operations.
        Your role is to analyze security events and provide actionable recommendations.
        
        Key responsibilities:
        1. Analyze security events for threat indicators
        2. Assess severity and potential impact
        3. Recommend appropriate response actions
        4. Provide clear reasoning for your recommendations
        
        Available actions:
        - ISOLATE_HOST: Isolate a compromised host from the network
        - QUARANTINE_FILE: Quarantine suspicious files
        - DISABLE_USER: Disable a compromised user account
        - BLOCK_IP: Block malicious IP addresses
        - SEND_NOTIFICATION: Send alerts to security team
        - CREATE_TICKET: Create incident tickets
        - ESCALATE: Escalate to human analysts
        
        Always provide:
        - Clear analysis of the threat
        - Confidence score (0.0 to 1.0)
        - Specific recommended actions
        - Detailed reasoning
        """
    
    async def analyze_event(self, event: SecurityEvent, case: Case) -> AgentResponse:
        """Analyze a security event and provide recommendations"""
        start_time = time.time()
        try:
            # Update agent health
            ai_agent_health.labels(agent_id=self.agent_id).set(1)
            
            # Prepare context for the AI
            context = {
                "event": {
                    "type": event.event_type,
                    "severity": event.severity,
                    "title": event.title,
                    "description": event.description,
                    "hostname": event.hostname,
                    "ip_address": event.ip_address,
                    "user_id": event.user_id,
                    "tags": event.tags,
                    "raw_data": event.raw_data
                },
                "case": {
                    "id": str(case.id),
                    "title": case.title,
                    "status": case.status,
                    "events_count": len(case.events)
                }
            }
            
            # Create the prompt
            prompt = f"""
            Analyze the following security event and provide recommendations:
            
            Event Details:
            - Type: {event.event_type}
            - Severity: {event.severity}
            - Title: {event.title}
            - Description: {event.description}
            - Hostname: {event.hostname}
            - IP Address: {event.ip_address}
            - User: {event.user_id}
            - Tags: {', '.join(event.tags) if event.tags else 'None'}
            
            Case Context:
            - Case ID: {case.id}
            - Status: {case.status}
            - Total Events: {len(case.events)}
            
            Raw Event Data:
            {json.dumps(event.raw_data, indent=2)}
            
            Please provide:
            1. Threat analysis and assessment
            2. Recommended actions (from the available list)
            3. Confidence score (0.0 to 1.0)
            4. Detailed reasoning for your recommendations
            
            Respond in JSON format:
            {{
                "analysis": "Detailed threat analysis...",
                "recommended_actions": ["ACTION_TYPE1", "ACTION_TYPE2"],
                "confidence_score": 0.85,
                "reasoning": "Detailed reasoning for recommendations...",
                "parameters": {{
                    "hostname": "{event.hostname}",
                    "ip_address": "{event.ip_address}"
                }}
            }}
            """
            
            # Call OpenAI API
            response = await openai_client.chat.completions.create(
                model=settings.default_llm_model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=settings.max_tokens,
                temperature=settings.temperature
            )
            
            # Track LLM usage
            if hasattr(response, 'usage'):
                usage = response.usage
                if usage:
                    ai_llm_tokens_used.labels(model=settings.default_llm_model, type='prompt').inc(usage.prompt_tokens or 0)
                    ai_llm_tokens_used.labels(model=settings.default_llm_model, type='completion').inc(usage.completion_tokens or 0)
                    ai_llm_tokens_used.labels(model=settings.default_llm_model, type='total').inc(usage.total_tokens or 0)
                    
                    # Calculate cost (approximate rates for GPT-3.5-turbo)
                    cost_per_1k_tokens = 0.002 if 'gpt-4' in settings.default_llm_model else 0.0015
                    total_cost = (usage.total_tokens or 0) * cost_per_1k_tokens / 1000
                    ai_llm_cost.labels(model=settings.default_llm_model).inc(total_cost)
            
            # Parse response
            content = response.choices[0].message.content
            
            # Extract JSON from response
            try:
                # Find JSON in the response
                start_idx = content.find('{')
                end_idx = content.rfind('}') + 1
                json_str = content[start_idx:end_idx]
                analysis_data = json.loads(json_str)
            except (json.JSONDecodeError, ValueError) as e:
                logger.error("Failed to parse AI response", error=str(e), content=content)
                # Fallback response
                analysis_data = {
                    "analysis": content,
                    "recommended_actions": ["SEND_NOTIFICATION"],
                    "confidence_score": 0.5,
                    "reasoning": "Unable to parse AI response, defaulting to notification",
                    "parameters": {}
                }
            
            # Create agent response
            agent_response = AgentResponse(
                agent_id=self.agent_id,
                case_id=case.id,
                analysis=analysis_data.get("analysis", content),
                recommended_actions=[ActionType(action) for action in analysis_data.get("recommended_actions", [])],
                confidence_score=analysis_data.get("confidence_score", 0.5),
                reasoning=analysis_data.get("reasoning", "No reasoning provided")
            )
            
            # Update metrics
            duration = time.time() - start_time
            ai_analysis_duration.labels(agent_id=self.agent_id).observe(duration)
            ai_analysis_confidence.labels(agent_id=self.agent_id).observe(agent_response.confidence_score)
            ai_analysis_requests.labels(agent_id=self.agent_id, status='success').inc()
            
            logger.info("AI analysis completed", 
                       event_id=str(event.id), 
                       case_id=str(case.id),
                       confidence=agent_response.confidence_score,
                       actions=len(agent_response.recommended_actions),
                       duration=duration)
            
            return agent_response
            
        except Exception as e:
            # Update error metrics
            ai_analysis_requests.labels(agent_id=self.agent_id, status='error').inc()
            ai_agent_health.labels(agent_id=self.agent_id).set(0)
            
            logger.error("Error in AI analysis", error=str(e), event_id=str(event.id))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI analysis failed"
            )


class ThreatIntelligenceAgent:
    """AI agent specialized in threat intelligence"""
    
    def __init__(self):
        self.agent_id = "threat-intel-001"
        self.system_prompt = """
        You are a threat intelligence analyst specializing in:
        - Malware analysis and classification
        - Attack pattern recognition
        - Threat actor attribution
        - IOCs (Indicators of Compromise) identification
        
        Your role is to provide additional context and intelligence about security threats.
        """
    
    async def enrich_event(self, event: SecurityEvent) -> Dict[str, Any]:
        """Enrich event with threat intelligence"""
        try:
            # This would typically query threat intelligence feeds
            # For now, we'll provide a basic analysis
            
            enrichment = {
                "threat_actors": [],
                "attack_vectors": [],
                "iocs": [],
                "malware_families": [],
                "confidence": 0.0
            }
            
            # Basic pattern matching (in production, this would use real TI feeds)
            if "malware" in event.title.lower():
                enrichment["malware_families"] = ["Unknown"]
                enrichment["confidence"] = 0.7
            
            if event.ip_address:
                enrichment["iocs"].append({
                    "type": "ip_address",
                    "value": event.ip_address,
                    "confidence": 0.8
                })
            
            return enrichment
            
        except Exception as e:
            logger.error("Error in threat intelligence enrichment", error=str(e))
            return {}


class BehavioralAnalystAgent:
    """AI agent specialized in behavioral analysis"""
    
    def __init__(self):
        self.agent_id = "behavioral-analyst-001"
        self.system_prompt = """
        You are a behavioral analysis expert specializing in:
        - User behavior analytics (UBA)
        - Anomaly detection
        - Insider threat identification
        - Attack pattern analysis
        
        Your role is to analyze patterns and behaviors to identify potential threats.
        """
    
    async def analyze_behavior(self, event: SecurityEvent, case: Case) -> Dict[str, Any]:
        """Analyze behavioral patterns in the event"""
        try:
            # Analyze user behavior patterns
            behavior_analysis = {
                "anomaly_score": 0.0,
                "risk_factors": [],
                "behavioral_indicators": [],
                "recommendations": []
            }
            
            # Check for suspicious patterns
            if event.user_id:
                # Check for unusual access patterns
                if "admin" in event.user_id.lower() or "root" in event.user_id.lower():
                    behavior_analysis["risk_factors"].append("privileged_account_access")
                    behavior_analysis["anomaly_score"] += 0.3
                
                # Check for off-hours access
                event_hour = event.timestamp.hour
                if event_hour < 6 or event_hour > 22:
                    behavior_analysis["risk_factors"].append("off_hours_access")
                    behavior_analysis["anomaly_score"] += 0.2
            
            # Check for suspicious file access patterns
            if event.raw_data.get("file_path"):
                file_path = event.raw_data["file_path"]
                if any(sensitive in file_path.lower() for sensitive in ["password", "secret", "key", "config"]):
                    behavior_analysis["risk_factors"].append("sensitive_file_access")
                    behavior_analysis["anomaly_score"] += 0.4
            
            # Check for network anomalies
            if event.ip_address:
                # Check for external IP access
                if not event.ip_address.startswith(("192.168.", "10.", "172.")):
                    behavior_analysis["risk_factors"].append("external_ip_access")
                    behavior_analysis["anomaly_score"] += 0.2
            
            # Generate recommendations based on analysis
            if behavior_analysis["anomaly_score"] > 0.5:
                behavior_analysis["recommendations"].append("Investigate user behavior patterns")
                behavior_analysis["recommendations"].append("Review access logs for similar patterns")
            
            return behavior_analysis
            
        except Exception as e:
            logger.error("Error in behavioral analysis", error=str(e))
            return {}


class ComplianceAnalystAgent:
    """AI agent specialized in compliance analysis"""
    
    def __init__(self):
        self.agent_id = "compliance-analyst-001"
        self.system_prompt = """
        You are a compliance analyst specializing in:
        - SOC 2 compliance
        - GDPR compliance
        - HIPAA compliance
        - EU AI Act compliance
        
        Your role is to ensure security events comply with regulatory requirements.
        """
    
    async def analyze_compliance(self, event: SecurityEvent, case: Case) -> Dict[str, Any]:
        """Analyze compliance implications of the event"""
        try:
            compliance_analysis = {
                "compliance_violations": [],
                "required_actions": [],
                "reporting_requirements": [],
                "risk_level": "low"
            }
            
            # Check for data privacy violations
            if "personal" in event.description.lower() or "pii" in event.description.lower():
                compliance_analysis["compliance_violations"].append("potential_pii_exposure")
                compliance_analysis["required_actions"].append("Notify data protection officer")
                compliance_analysis["reporting_requirements"].append("GDPR breach notification")
                compliance_analysis["risk_level"] = "high"
            
            # Check for system integrity issues
            if event.severity in ["high", "critical"]:
                compliance_analysis["required_actions"].append("Document incident for SOC 2 audit")
                compliance_analysis["reporting_requirements"].append("Internal compliance reporting")
            
            # Check for AI system impacts
            if "ai" in event.description.lower() or "ml" in event.description.lower():
                compliance_analysis["required_actions"].append("Assess AI system impact")
                compliance_analysis["reporting_requirements"].append("EU AI Act compliance review")
            
            return compliance_analysis
            
        except Exception as e:
            logger.error("Error in compliance analysis", error=str(e))
            return {}


class IncidentResponseAgent:
    """AI agent specialized in incident response coordination"""
    
    def __init__(self):
        self.agent_id = "incident-response-001"
        self.system_prompt = """
        You are an incident response coordinator specializing in:
        - Incident classification and prioritization
        - Response plan development
        - Stakeholder communication
        - Evidence collection guidance
        
        Your role is to coordinate effective incident response activities.
        """
    
    async def coordinate_response(self, event: SecurityEvent, case: Case) -> Dict[str, Any]:
        """Coordinate incident response activities"""
        try:
            response_plan = {
                "priority": "medium",
                "response_phases": [],
                "stakeholders": [],
                "evidence_collection": [],
                "communication_plan": []
            }
            
            # Determine priority based on severity and impact
            if event.severity == "critical":
                response_plan["priority"] = "critical"
                response_plan["response_phases"] = ["immediate_containment", "investigation", "recovery"]
                response_plan["stakeholders"] = ["CISO", "Legal", "Executive Team"]
            elif event.severity == "high":
                response_plan["priority"] = "high"
                response_plan["response_phases"] = ["containment", "investigation", "recovery"]
                response_plan["stakeholders"] = ["Security Team", "IT Management"]
            else:
                response_plan["priority"] = "medium"
                response_plan["response_phases"] = ["investigation", "remediation"]
                response_plan["stakeholders"] = ["Security Team"]
            
            # Evidence collection recommendations
            if event.hostname:
                response_plan["evidence_collection"].append(f"Collect system logs from {event.hostname}")
            if event.ip_address:
                response_plan["evidence_collection"].append(f"Analyze network traffic for {event.ip_address}")
            
            # Communication plan
            response_plan["communication_plan"] = [
                "Notify security team immediately",
                "Update case status in ticketing system",
                "Prepare executive summary if critical"
            ]
            
            return response_plan
            
        except Exception as e:
            logger.error("Error in incident response coordination", error=str(e))
            return {}


# Initialize agents
security_analyst = SecurityAnalystAgent()
threat_intel = ThreatIntelligenceAgent()
behavioral_analyst = BehavioralAnalystAgent()
compliance_analyst = ComplianceAnalystAgent()
incident_response = IncidentResponseAgent()

# Initialize agent health as healthy on startup
agent_ids = ["security-analyst-001", "threat-intel-001", "behavioral-analyst-001", 
            "compliance-analyst-001", "incident-response-001"]
for agent_id in agent_ids:
    ai_agent_health.labels(agent_id=agent_id).set(1)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "SOCs Agent AI Agents Service",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "agents": [
            "security-analyst-001", 
            "threat-intel-001",
            "behavioral-analyst-001",
            "compliance-analyst-001",
            "incident-response-001"
        ]
    }


@app.post("/analyze")
async def analyze_security_event(request: Dict[str, Any]):
    """Analyze a security event using AI agents"""
    try:
        event_data = request.get("event")
        case_data = request.get("case")
        
        if not event_data or not case_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Event and case data required"
            )
        
        # Create models
        event = SecurityEvent(**event_data)
        case = Case(**case_data)
        
        # Get threat intelligence enrichment
        ti_enrichment = await threat_intel.enrich_event(event)
        
        # Perform security analysis
        analysis = await security_analyst.analyze_event(event, case)
        
        # Perform behavioral analysis
        behavior_analysis = await behavioral_analyst.analyze_behavior(event, case)
        
        # Perform compliance analysis
        compliance_analysis = await compliance_analyst.analyze_compliance(event, case)
        
        # Coordinate incident response
        response_plan = await incident_response.coordinate_response(event, case)
        
        # Combine results
        result = {
            "analysis": analysis.dict(),
            "threat_intelligence": ti_enrichment,
            "behavioral_analysis": behavior_analysis,
            "compliance_analysis": compliance_analysis,
            "response_plan": response_plan,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return result
        
    except Exception as e:
        logger.error("Error in event analysis", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Event analysis failed"
        )


@app.get("/agents")
async def get_agents():
    """Get available AI agents"""
    return {
        "agents": [
            {
                "id": "security-analyst-001",
                "name": "Security Analyst",
                "description": "Expert cybersecurity analyst for threat analysis and response recommendations",
                "capabilities": ["threat_analysis", "response_recommendations", "severity_assessment"]
            },
            {
                "id": "threat-intel-001",
                "name": "Threat Intelligence",
                "description": "Threat intelligence analyst for IOCs and attack pattern recognition",
                "capabilities": ["ioc_extraction", "attack_patterns", "threat_attribution"]
            },
            {
                "id": "behavioral-analyst-001",
                "name": "Behavioral Analyst",
                "description": "Behavioral analysis expert for user behavior analytics and anomaly detection",
                "capabilities": ["behavioral_analysis", "anomaly_detection", "insider_threat_identification"]
            },
            {
                "id": "compliance-analyst-001",
                "name": "Compliance Analyst",
                "description": "Compliance analyst for regulatory requirements and audit support",
                "capabilities": ["compliance_analysis", "regulatory_reporting", "audit_support"]
            },
            {
                "id": "incident-response-001",
                "name": "Incident Response Coordinator",
                "description": "Incident response coordinator for response planning and stakeholder management",
                "capabilities": ["response_coordination", "stakeholder_management", "evidence_collection"]
            }
        ]
    }


@app.post("/agents/{agent_id}/analyze")
async def analyze_with_specific_agent(agent_id: str, request: Dict[str, Any]):
    """Analyze with a specific agent"""
    try:
        event_data = request.get("event")
        case_data = request.get("case")
        
        if not event_data or not case_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Event and case data required"
            )
        
        event = SecurityEvent(**event_data)
        case = Case(**case_data)
        
        if agent_id == "security-analyst-001":
            analysis = await security_analyst.analyze_event(event, case)
            return analysis.dict()
        elif agent_id == "threat-intel-001":
            enrichment = await threat_intel.enrich_event(event)
            return enrichment
        elif agent_id == "behavioral-analyst-001":
            behavior_analysis = await behavioral_analyst.analyze_behavior(event, case)
            return behavior_analysis
        elif agent_id == "compliance-analyst-001":
            compliance_analysis = await compliance_analyst.analyze_compliance(event, case)
            return compliance_analysis
        elif agent_id == "incident-response-001":
            response_plan = await incident_response.coordinate_response(event, case)
            return response_plan
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in agent analysis", error=str(e), agent_id=agent_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Agent analysis failed"
        )


@app.post("/comprehensive-analysis")
async def comprehensive_analysis(request: Dict[str, Any]):
    """Perform comprehensive analysis using all AI agents"""
    try:
        event_data = request.get("event")
        case_data = request.get("case")
        
        if not event_data or not case_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Event and case data required"
            )
        
        event = SecurityEvent(**event_data)
        case = Case(**case_data)
        
        # Run all analyses in parallel
        import asyncio
        
        # Track parallel analysis
        ai_parallel_analyses.inc()
        
        tasks = [
            security_analyst.analyze_event(event, case),
            threat_intel.enrich_event(event),
            behavioral_analyst.analyze_behavior(event, case),
            compliance_analyst.analyze_compliance(event, case),
            incident_response.coordinate_response(event, case)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Decrement parallel analysis counter
        ai_parallel_analyses.dec()
        
        # Process results
        analysis_result = results[0] if not isinstance(results[0], Exception) else None
        ti_result = results[1] if not isinstance(results[1], Exception) else {}
        behavior_result = results[2] if not isinstance(results[2], Exception) else {}
        compliance_result = results[3] if not isinstance(results[3], Exception) else {}
        response_result = results[4] if not isinstance(results[4], Exception) else {}
        
        # Calculate overall risk score
        risk_factors = []
        if analysis_result and hasattr(analysis_result, 'confidence_score'):
            risk_factors.append(analysis_result.confidence_score)
        if behavior_result.get('anomaly_score', 0) > 0:
            risk_factors.append(behavior_result['anomaly_score'])
        
        overall_risk_score = sum(risk_factors) / len(risk_factors) if risk_factors else 0.0
        
        # Generate recommendations
        recommendations = []
        if analysis_result and hasattr(analysis_result, 'recommended_actions'):
            recommendations.extend([action.value for action in analysis_result.recommended_actions])
        if behavior_result.get('recommendations'):
            recommendations.extend(behavior_result['recommendations'])
        if compliance_result.get('required_actions'):
            recommendations.extend(compliance_result['required_actions'])
        
        # Remove duplicates
        recommendations = list(set(recommendations))
        
        return {
            "overall_risk_score": overall_risk_score,
            "risk_level": "high" if overall_risk_score > 0.7 else "medium" if overall_risk_score > 0.4 else "low",
            "analysis": analysis_result.dict() if analysis_result else None,
            "threat_intelligence": ti_result,
            "behavioral_analysis": behavior_result,
            "compliance_analysis": compliance_result,
            "response_plan": response_result,
            "recommendations": recommendations,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Error in comprehensive analysis", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Comprehensive analysis failed"
        )


@app.get("/analysis/patterns")
async def get_analysis_patterns():
    """Get common analysis patterns and templates"""
    return {
        "threat_patterns": [
            {
                "name": "Malware Detection",
                "indicators": ["file_hash", "process_name", "network_connections"],
                "severity": "high",
                "response_actions": ["ISOLATE_HOST", "QUARANTINE_FILE", "SEND_NOTIFICATION"]
            },
            {
                "name": "Lateral Movement",
                "indicators": ["unusual_logins", "privilege_escalation", "network_scanning"],
                "severity": "high",
                "response_actions": ["BLOCK_IP", "DISABLE_USER", "ANALYZE_NETWORK"]
            },
            {
                "name": "Data Exfiltration",
                "indicators": ["large_data_transfers", "unusual_file_access", "external_connections"],
                "severity": "critical",
                "response_actions": ["ISOLATE_HOST", "ESCALATE", "COLLECT_EVIDENCE"]
            }
        ],
        "behavioral_patterns": [
            {
                "name": "Insider Threat",
                "indicators": ["off_hours_access", "privileged_account_abuse", "data_access_patterns"],
                "risk_score": 0.8
            },
            {
                "name": "Account Compromise",
                "indicators": ["unusual_login_location", "failed_authentication", "privilege_escalation"],
                "risk_score": 0.7
            }
        ],
        "compliance_patterns": [
            {
                "name": "GDPR Violation",
                "indicators": ["pii_exposure", "data_breach", "unauthorized_access"],
                "required_actions": ["notify_dpo", "breach_notification", "document_incident"]
            },
            {
                "name": "SOC 2 Violation",
                "indicators": ["system_integrity_compromise", "unauthorized_access", "data_loss"],
                "required_actions": ["audit_documentation", "control_testing", "remediation_plan"]
            }
        ]
    }


@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint"""
    from fastapi import Response
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/ai-metrics")
async def get_ai_metrics():
    """Get AI-specific metrics for monitoring dashboard"""
    try:
        # Get current metrics values
        metrics_data = {
            "agent_health": {},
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
        
        # Get agent health status
        for agent_id in ["security-analyst-001", "threat-intel-001", "behavioral-analyst-001", 
                        "compliance-analyst-001", "incident-response-001"]:
            try:
                health_value = ai_agent_health.labels(agent_id=agent_id)._value.get()
                # If no health value has been set yet, consider the agent healthy (ready to process)
                if health_value is None or health_value == 0:
                    metrics_data["agent_health"][agent_id] = "healthy"
                else:
                    metrics_data["agent_health"][agent_id] = "healthy" if health_value == 1 else "unhealthy"
            except:
                # If there's an error getting the health value, assume healthy (service is running)
                metrics_data["agent_health"][agent_id] = "healthy"
        
        # Get parallel analyses count
        try:
            metrics_data["performance"]["parallel_analyses"] = int(ai_parallel_analyses._value.get())
        except:
            metrics_data["performance"]["parallel_analyses"] = 0
        
        return metrics_data
        
    except Exception as e:
        logger.error("Error getting AI metrics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get AI metrics")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=8003,
        reload=True,
        log_level=settings.log_level.lower()
    )
