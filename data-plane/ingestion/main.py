"""
Event Ingestion Service - Handles security event ingestion and processing
"""
from fastapi import FastAPI, HTTPException, Depends, status
from kafka import KafkaProducer, KafkaConsumer
import structlog
from typing import List, Optional, Dict, Any
from datetime import datetime
import json
import asyncio
from clickhouse_driver import Client as ClickHouseClient

from shared.config import settings
from shared.models import SecurityEvent, EventType, SeverityLevel
from threat_detection import ThreatDetectionEngine, ThreatAnalysis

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
    title="SOCs Agent Event Ingestion Service",
    description="Security event ingestion and stream processing",
    version="1.0.0"
)

# Kafka producer for processed events (lazy initialization)
producer = None

def get_kafka_producer():
    """Get or create Kafka producer"""
    global producer
    if producer is None:
        producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            key_serializer=lambda k: k.encode('utf-8') if k else None
        )
    return producer

# ClickHouse client (lazy initialization)
clickhouse_client = None

def get_clickhouse_client():
    """Get or create ClickHouse client"""
    global clickhouse_client
    if clickhouse_client is None:
        clickhouse_client = ClickHouseClient(host='clickhouse', port=8123)
    return clickhouse_client


class EventProcessor:
    """Event processing and enrichment service"""
    
    def __init__(self):
        self.running = False
        self.consumer = None
        self.threat_detector = ThreatDetectionEngine()
    
    async def start(self):
        """Start the event processor"""
        self.running = True
        self.consumer = KafkaConsumer(
            settings.kafka_security_events_topic,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            group_id='event-processor'
        )
        
        logger.info("Event processor started")
        
        # Start processing events in background
        asyncio.create_task(self.process_events())
    
    async def stop(self):
        """Stop the event processor"""
        self.running = False
        if self.consumer:
            self.consumer.close()
        logger.info("Event processor stopped")
    
    async def process_events(self):
        """Process events from Kafka"""
        while self.running:
            try:
                # Poll for messages
                message_batch = self.consumer.poll(timeout_ms=1000)
                
                for topic_partition, messages in message_batch.items():
                    for message in messages:
                        await self.process_event(message.value)
                        
            except Exception as e:
                logger.error("Error processing events", error=str(e))
                await asyncio.sleep(1)
    
    async def process_event(self, event_data: Dict[str, Any]):
        """Process a single event"""
        try:
            # Create SecurityEvent model
            event = SecurityEvent(**event_data)
            
            # Enrich event
            enriched_event = await self.enrich_event(event)
            
            # Store in ClickHouse
            await self.store_event(enriched_event)
            
            # Send to orchestration engine
            await self.send_to_orchestration(enriched_event)
            
            logger.info("Event processed", event_id=str(event.id), event_type=event.event_type)
            
        except Exception as e:
            logger.error("Error processing event", error=str(e), event_data=event_data)
    
    async def enrich_event(self, event: SecurityEvent) -> SecurityEvent:
        """Enrich event with additional data and threat analysis"""
        try:
            # Add enrichment logic here
            enriched_data = event.raw_data.copy()
            
            # Add processing timestamp
            enriched_data["processed_at"] = datetime.utcnow().isoformat()
            
            # Perform threat analysis
            threat_analysis = await self.threat_detector.analyze_event(event.dict())
            
            # Add threat analysis to enriched data
            enriched_data["threat_analysis"] = {
                "threat_type": threat_analysis.threat_type.value,
                "severity": threat_analysis.severity.value,
                "confidence": threat_analysis.confidence,
                "risk_score": threat_analysis.risk_score,
                "false_positive_probability": threat_analysis.false_positive_probability,
                "indicators": [
                    {
                        "type": ind.type,
                        "value": ind.value,
                        "confidence": ind.confidence,
                        "source": ind.source,
                        "description": ind.description
                    } for ind in threat_analysis.indicators
                ],
                "recommendations": threat_analysis.recommendations
            }
            
            # Add enrichment metadata
            enriched_data["enrichment"] = {
                "source_reliability": "high",
                "confidence_score": threat_analysis.confidence,
                "enriched_at": datetime.utcnow().isoformat(),
                "threat_detected": threat_analysis.threat_type != "unknown"
            }
            
            # Update event severity based on threat analysis
            new_severity = self._map_threat_severity_to_event_severity(threat_analysis.severity)
            
            # Create enriched event
            enriched_event = SecurityEvent(
                id=event.id,
                timestamp=event.timestamp,
                source=event.source,
                event_type=event.event_type,
                severity=new_severity,
                title=event.title,
                description=event.description,
                raw_data=enriched_data,
                hostname=event.hostname,
                ip_address=event.ip_address,
                user_id=event.user_id,
                tags=event.tags + [f"threat_{threat_analysis.threat_type.value}"],
                tenant_id=event.tenant_id
            )
            
            # Log threat detection
            if threat_analysis.threat_type != "unknown":
                logger.warning(
                    "Threat detected",
                    event_id=str(event.id),
                    threat_type=threat_analysis.threat_type.value,
                    severity=threat_analysis.severity.value,
                    confidence=threat_analysis.confidence,
                    risk_score=threat_analysis.risk_score
                )
            
            return enriched_event
            
        except Exception as e:
            logger.error("Error enriching event", error=str(e), event_id=str(event.id))
            return event
    
    def _map_threat_severity_to_event_severity(self, threat_severity) -> SeverityLevel:
        """Map threat severity to event severity"""
        mapping = {
            "low": SeverityLevel.LOW,
            "medium": SeverityLevel.MEDIUM,
            "high": SeverityLevel.HIGH,
            "critical": SeverityLevel.CRITICAL
        }
        return mapping.get(threat_severity.value, SeverityLevel.MEDIUM)
    
    async def store_event(self, event: SecurityEvent):
        """Store event in ClickHouse"""
        try:
            # Prepare data for ClickHouse
            data = {
                "id": str(event.id),
                "timestamp": event.timestamp,
                "source": event.source,
                "event_type": event.event_type,
                "severity": event.severity,
                "title": event.title,
                "description": event.description,
                "hostname": event.hostname or "",
                "ip_address": event.ip_address or "",
                "user_id": event.user_id or "",
                "tags": json.dumps(event.tags),
                "raw_data": json.dumps(event.raw_data),
                "tenant_id": event.tenant_id,
                "processed_at": datetime.utcnow()
            }
            
            # Insert into ClickHouse
            get_clickhouse_client().execute(
                "INSERT INTO security_events VALUES",
                [data]
            )
            
            logger.debug("Event stored in ClickHouse", event_id=str(event.id))
            
        except Exception as e:
            logger.error("Error storing event in ClickHouse", error=str(e), event_id=str(event.id))
    
    async def send_to_orchestration(self, event: SecurityEvent):
        """Send event to orchestration engine"""
        try:
            # Send to orchestration topic
            get_kafka_producer().send(
                "orchestration-events",
                key=str(event.id),
                value=event.dict()
            )
            get_kafka_producer().flush()
            
            logger.debug("Event sent to orchestration", event_id=str(event.id))
            
        except Exception as e:
            logger.error("Error sending event to orchestration", error=str(e), event_id=str(event.id))


# Initialize event processor
event_processor = EventProcessor()


# @app.on_event("startup")
# async def startup_event():
#     """Start the event processor on startup"""
#     try:
#         await event_processor.start()
#     except Exception as e:
#         logger.error(f"Failed to start event processor: {e}")
#         # Don't fail the entire service if event processor can't start


@app.on_event("shutdown")
async def shutdown_event():
    """Stop the event processor on shutdown"""
    await event_processor.stop()


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "SOCs Agent Event Ingestion Service",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "processor_running": event_processor.running if event_processor else False
    }


@app.post("/events", response_model=SecurityEvent)
async def create_security_event(event_data: Dict[str, Any]):
    """Create a new security event"""
    try:
        # Validate and create event
        event = SecurityEvent(**event_data)
        
        # Send to Kafka for processing
        get_kafka_producer().send(
            settings.kafka_security_events_topic,
            key=str(event.id),
            value=event.dict()
        )
        get_kafka_producer().flush()
        
        logger.info("Event created and queued", event_id=str(event.id), event_type=event.event_type)
        return event
        
    except Exception as e:
        logger.error("Error creating security event", error=str(e))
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
    tenant_id: Optional[str] = None
):
    """Get security events with filtering"""
    try:
        # For now, return empty list until ClickHouse is properly configured
        return []
        # Build query
        query = "SELECT * FROM security_events WHERE 1=1"
        params = []
        
        if tenant_id:
            query += " AND tenant_id = %s"
            params.append(tenant_id)
        if severity:
            query += " AND severity = %s"
            params.append(severity)
        if event_type:
            query += " AND event_type = %s"
            params.append(event_type)
        
        query += " ORDER BY timestamp DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        # Execute query
        result = get_clickhouse_client().execute(query, params)
        
        # Convert to SecurityEvent models
        events = []
        for row in result:
            event_data = {
                "id": row[0],
                "timestamp": row[1],
                "source": row[2],
                "event_type": row[3],
                "severity": row[4],
                "title": row[5],
                "description": row[6],
                "hostname": row[7],
                "ip_address": row[8],
                "user_id": row[9],
                "tags": json.loads(row[10]) if row[10] else [],
                "raw_data": json.loads(row[11]) if row[11] else {},
                "tenant_id": row[12]
            }
            events.append(SecurityEvent(**event_data))
        
        logger.info("Events retrieved", count=len(events), tenant_id=tenant_id)
        return events
        
    except Exception as e:
        logger.error("Error getting security events", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get security events"
        )


@app.get("/events/{event_id}", response_model=SecurityEvent)
async def get_security_event(event_id: str):
    """Get a specific security event by ID"""
    try:
        query = "SELECT * FROM security_events WHERE id = %s"
        result = get_clickhouse_client().execute(query, [event_id])
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found"
            )
        
        row = result[0]
        event_data = {
            "id": row[0],
            "timestamp": row[1],
            "source": row[2],
            "event_type": row[3],
            "severity": row[4],
            "title": row[5],
            "description": row[6],
            "hostname": row[7],
            "ip_address": row[8],
            "user_id": row[9],
            "tags": json.loads(row[10]) if row[10] else [],
            "raw_data": json.loads(row[11]) if row[11] else {},
            "tenant_id": row[12]
        }
        
        return SecurityEvent(**event_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting security event", error=str(e), event_id=event_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get security event"
        )


@app.get("/stats")
async def get_stats(tenant_id: Optional[str] = None):
    """Get event statistics"""
    try:
        # Total events
        total_query = "SELECT COUNT(*) FROM security_events"
        total_params = []
        if tenant_id:
            total_query += " WHERE tenant_id = %s"
            total_params.append(tenant_id)
        
        total_events = get_clickhouse_client().execute(total_query, total_params)[0][0]
        
        # Events by severity
        severity_query = """
        SELECT severity, COUNT(*) 
        FROM security_events 
        WHERE 1=1
        """
        severity_params = []
        if tenant_id:
            severity_query += " AND tenant_id = %s"
            severity_params.append(tenant_id)
        severity_query += " GROUP BY severity"
        
        severity_stats = {}
        for row in get_clickhouse_client().execute(severity_query, severity_params):
            severity_stats[row[0]] = row[1]
        
        # Events by type
        type_query = """
        SELECT event_type, COUNT(*) 
        FROM security_events 
        WHERE 1=1
        """
        type_params = []
        if tenant_id:
            type_query += " AND tenant_id = %s"
            type_params.append(tenant_id)
        type_query += " GROUP BY event_type"
        
        type_stats = {}
        for row in get_clickhouse_client().execute(type_query, type_params):
            type_stats[row[0]] = row[1]
        
        return {
            "total_events": total_events,
            "severity_breakdown": severity_stats,
            "type_breakdown": type_stats,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Error getting stats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get statistics"
        )


@app.post("/analyze")
async def analyze_event_for_threats(event_data: Dict[str, Any]):
    """Analyze an event for threats without storing it"""
    try:
        # Create SecurityEvent model
        event = SecurityEvent(**event_data)
        
        # Perform threat analysis
        threat_analysis = await event_processor.threat_detector.analyze_event(event.dict())
        
        # Return analysis results
        return {
            "event_id": str(event.id),
            "threat_analysis": {
                "threat_type": threat_analysis.threat_type.value,
                "severity": threat_analysis.severity.value,
                "confidence": threat_analysis.confidence,
                "risk_score": threat_analysis.risk_score,
                "false_positive_probability": threat_analysis.false_positive_probability,
                "indicators": [
                    {
                        "type": ind.type,
                        "value": ind.value,
                        "confidence": ind.confidence,
                        "source": ind.source,
                        "description": ind.description
                    } for ind in threat_analysis.indicators
                ],
                "recommendations": threat_analysis.recommendations
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Error analyzing event for threats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze event for threats"
        )


@app.get("/threats")
async def get_threat_events(
    limit: int = 100,
    offset: int = 0,
    threat_type: Optional[str] = None,
    severity: Optional[str] = None,
    tenant_id: Optional[str] = None
):
    """Get events that have been identified as threats"""
    try:
        # Build query to find events with threat analysis
        query = """
        SELECT * FROM security_events 
        WHERE JSON_EXTRACT(raw_data, '$.threat_analysis.threat_type') != 'unknown'
        """
        params = []
        
        if tenant_id:
            query += " AND tenant_id = %s"
            params.append(tenant_id)
        
        if threat_type:
            query += " AND JSON_EXTRACT(raw_data, '$.threat_analysis.threat_type') = %s"
            params.append(threat_type)
        
        if severity:
            query += " AND JSON_EXTRACT(raw_data, '$.threat_analysis.severity') = %s"
            params.append(severity)
        
        query += " ORDER BY timestamp DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        # Execute query
        result = get_clickhouse_client().execute(query, params)
        
        # Convert to SecurityEvent models
        events = []
        for row in result:
            event_data = {
                "id": row[0],
                "timestamp": row[1],
                "source": row[2],
                "event_type": row[3],
                "severity": row[4],
                "title": row[5],
                "description": row[6],
                "hostname": row[7],
                "ip_address": row[8],
                "user_id": row[9],
                "tags": json.loads(row[10]) if row[10] else [],
                "raw_data": json.loads(row[11]) if row[11] else {},
                "tenant_id": row[12]
            }
            events.append(SecurityEvent(**event_data))
        
        logger.info("Threat events retrieved", count=len(events), tenant_id=tenant_id)
        return events
        
    except Exception as e:
        logger.error("Error getting threat events", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get threat events"
        )


@app.get("/threats/stats")
async def get_threat_stats(tenant_id: Optional[str] = None):
    """Get threat detection statistics"""
    try:
        # Total threats detected
        total_query = """
        SELECT COUNT(*) FROM security_events 
        WHERE JSON_EXTRACT(raw_data, '$.threat_analysis.threat_type') != 'unknown'
        """
        total_params = []
        if tenant_id:
            total_query += " AND tenant_id = %s"
            total_params.append(tenant_id)
        
        total_threats = get_clickhouse_client().execute(total_query, total_params)[0][0]
        
        # Threats by type
        type_query = """
        SELECT 
            JSON_EXTRACT(raw_data, '$.threat_analysis.threat_type') as threat_type,
            COUNT(*) 
        FROM security_events 
        WHERE JSON_EXTRACT(raw_data, '$.threat_analysis.threat_type') != 'unknown'
        """
        type_params = []
        if tenant_id:
            type_query += " AND tenant_id = %s"
            type_params.append(tenant_id)
        type_query += " GROUP BY threat_type"
        
        threat_type_stats = {}
        for row in get_clickhouse_client().execute(type_query, type_params):
            threat_type_stats[row[0].strip('"')] = row[1]
        
        # Threats by severity
        severity_query = """
        SELECT 
            JSON_EXTRACT(raw_data, '$.threat_analysis.severity') as severity,
            COUNT(*) 
        FROM security_events 
        WHERE JSON_EXTRACT(raw_data, '$.threat_analysis.threat_type') != 'unknown'
        """
        severity_params = []
        if tenant_id:
            severity_query += " AND tenant_id = %s"
            severity_params.append(tenant_id)
        severity_query += " GROUP BY severity"
        
        threat_severity_stats = {}
        for row in get_clickhouse_client().execute(severity_query, severity_params):
            threat_severity_stats[row[0].strip('"')] = row[1]
        
        # Average risk score
        risk_query = """
        SELECT AVG(JSON_EXTRACT(raw_data, '$.threat_analysis.risk_score'))
        FROM security_events 
        WHERE JSON_EXTRACT(raw_data, '$.threat_analysis.threat_type') != 'unknown'
        """
        risk_params = []
        if tenant_id:
            risk_query += " AND tenant_id = %s"
            risk_params.append(tenant_id)
        
        avg_risk_score = get_clickhouse_client().execute(risk_query, risk_params)[0][0] or 0.0
        
        return {
            "total_threats": total_threats,
            "threat_type_breakdown": threat_type_stats,
            "threat_severity_breakdown": threat_severity_stats,
            "average_risk_score": round(avg_risk_score, 3),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Error getting threat stats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get threat statistics"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=8005,
        reload=True,
        log_level=settings.log_level.lower()
    )
