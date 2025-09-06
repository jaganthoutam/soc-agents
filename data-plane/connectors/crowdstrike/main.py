"""
CrowdStrike EDR Connector Service
Integrates with CrowdStrike Falcon API for threat detection and response
"""

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import httpx
import asyncio
from datetime import datetime, timedelta
import logging
from shared.models import SecurityEvent, ThreatIntelligence
from shared.config import get_settings

app = FastAPI(title="CrowdStrike EDR Connector", version="1.0.0")
settings = get_settings()
logger = logging.getLogger(__name__)

class CrowdStrikeConfig(BaseModel):
    client_id: str
    client_secret: str
    base_url: str = "https://api.crowdstrike.com"
    region: str = "us-1"

class CrowdStrikeConnector:
    def __init__(self, config: CrowdStrikeConfig):
        self.config = config
        self.access_token = None
        self.token_expires = None
        
    async def get_access_token(self) -> str:
        """Get OAuth2 access token for CrowdStrike API"""
        if self.access_token and self.token_expires and datetime.now() < self.token_expires:
            return self.access_token
            
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.config.base_url}/oauth2/token",
                data={
                    "client_id": self.config.client_id,
                    "client_secret": self.config.client_secret,
                    "grant_type": "client_credentials"
                }
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=401, detail="Failed to authenticate with CrowdStrike")
                
            token_data = response.json()
            self.access_token = token_data["access_token"]
            self.token_expires = datetime.now() + timedelta(seconds=token_data["expires_in"] - 60)
            
        return self.access_token
    
    async def get_detections(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Fetch security detections from CrowdStrike"""
        token = await self.get_access_token()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.config.base_url}/detects/queries/detects/v1",
                headers={"Authorization": f"Bearer {token}"},
                params={"limit": limit, "offset": offset}
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="Failed to fetch detections")
                
            return response.json().get("resources", [])
    
    async def get_detection_details(self, detection_ids: List[str]) -> List[Dict[str, Any]]:
        """Get detailed information about specific detections"""
        token = await self.get_access_token()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.config.base_url}/detects/entities/detects/v2",
                headers={"Authorization": f"Bearer {token}"},
                params={"ids": ",".join(detection_ids)}
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="Failed to fetch detection details")
                
            return response.json().get("resources", [])
    
    async def get_hosts(self, host_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get host information from CrowdStrike"""
        token = await self.get_access_token()
        
        params = {}
        if host_ids:
            params["ids"] = ",".join(host_ids)
            
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.config.base_url}/devices/entities/devices/v2",
                headers={"Authorization": f"Bearer {token}"},
                params=params
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="Failed to fetch hosts")
                
            return response.json().get("resources", [])
    
    async def take_action(self, action: str, device_ids: List[str], **kwargs) -> Dict[str, Any]:
        """Take action on devices (isolate, unisolate, etc.)"""
        token = await self.get_access_token()
        
        action_map = {
            "isolate": "contain",
            "unisolate": "lift_containment",
            "restart": "restart",
            "shutdown": "shutdown"
        }
        
        if action not in action_map:
            raise HTTPException(status_code=400, detail=f"Unsupported action: {action}")
            
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.config.base_url}/devices/entities/actions/v2",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "action_name": action_map[action],
                    "ids": device_ids,
                    **kwargs
                }
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=f"Failed to execute {action}")
                
            return response.json()
    
    async def search_indicators(self, query: str) -> List[Dict[str, Any]]:
        """Search for threat indicators"""
        token = await self.get_access_token()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.config.base_url}/iocs/queries/indicators/v1",
                headers={"Authorization": f"Bearer {token}"},
                params={"q": query}
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="Failed to search indicators")
                
            return response.json().get("resources", [])

# Global connector instance
connector = None

@app.on_event("startup")
async def startup_event():
    global connector
    connector = CrowdStrikeConnector(
        CrowdStrikeConfig(
            client_id=settings.CROWDSTRIKE_CLIENT_ID,
            client_secret=settings.CROWDSTRIKE_CLIENT_SECRET,
            base_url=settings.CROWDSTRIKE_BASE_URL,
            region=settings.CROWDSTRIKE_REGION
        )
    )

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "crowdstrike-connector"}

@app.get("/detections")
async def get_detections(limit: int = 100, offset: int = 0):
    """Fetch security detections"""
    try:
        detections = await connector.get_detections(limit, offset)
        return {"detections": detections, "count": len(detections)}
    except Exception as e:
        logger.error(f"Error fetching detections: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/detections/{detection_id}")
async def get_detection_detail(detection_id: str):
    """Get detailed information about a specific detection"""
    try:
        details = await connector.get_detection_details([detection_id])
        if not details:
            raise HTTPException(status_code=404, detail="Detection not found")
        return {"detection": details[0]}
    except Exception as e:
        logger.error(f"Error fetching detection details: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/hosts")
async def get_hosts(host_ids: Optional[str] = None):
    """Get host information"""
    try:
        ids = host_ids.split(",") if host_ids else None
        hosts = await connector.get_hosts(ids)
        return {"hosts": hosts, "count": len(hosts)}
    except Exception as e:
        logger.error(f"Error fetching hosts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/actions/{action}")
async def take_action(action: str, device_ids: List[str]):
    """Take action on devices"""
    try:
        result = await connector.take_action(action, device_ids)
        return {"result": result, "action": action, "devices": device_ids}
    except Exception as e:
        logger.error(f"Error executing action {action}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/indicators/search")
async def search_indicators(query: str):
    """Search for threat indicators"""
    try:
        indicators = await connector.search_indicators(query)
        return {"indicators": indicators, "query": query, "count": len(indicators)}
    except Exception as e:
        logger.error(f"Error searching indicators: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/events/sync")
async def sync_events():
    """Sync recent security events to the platform"""
    try:
        # Fetch recent detections
        detections = await connector.get_detections(limit=1000)
        
        # Convert to platform events
        events = []
        for detection in detections:
            event = SecurityEvent(
                source="crowdstrike",
                event_type="threat_detection",
                severity=detection.get("severity", "medium"),
                timestamp=datetime.fromisoformat(detection.get("first_behavior", {}).get("timestamp", "")),
                details=detection,
                raw_data=detection
            )
            events.append(event)
        
        # TODO: Send events to Kafka for processing
        logger.info(f"Synced {len(events)} events from CrowdStrike")
        return {"synced_events": len(events), "status": "success"}
        
    except Exception as e:
        logger.error(f"Error syncing events: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8006)
