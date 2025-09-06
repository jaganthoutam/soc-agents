"""
VirusTotal Connector Service
Integrates with VirusTotal API for threat intelligence and file analysis
"""

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import httpx
import asyncio
from datetime import datetime
import logging
import hashlib
import base64
from shared.models import ThreatIntelligence, SecurityEvent
from shared.config import get_settings

app = FastAPI(title="VirusTotal Connector", version="1.0.0")
settings = get_settings()
logger = logging.getLogger(__name__)

class VirusTotalConfig(BaseModel):
    api_key: str
    base_url: str = "https://www.virustotal.com/api/v3"

class VirusTotalConnector:
    def __init__(self, config: VirusTotalConfig):
        self.config = config
        self.client = httpx.AsyncClient()
        
    async def get_file_report(self, file_hash: str) -> Dict[str, Any]:
        """Get file analysis report from VirusTotal"""
        response = await self.client.get(
            f"{self.config.base_url}/files/{file_hash}",
            headers={"x-apikey": self.config.api_key}
        )
        
        if response.status_code == 404:
            return {"error": "File not found in VirusTotal database"}
        elif response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to get file report")
            
        return response.json()
    
    async def scan_file(self, file_data: bytes, filename: str = None) -> Dict[str, Any]:
        """Submit a file for scanning"""
        files = {"file": (filename or "unknown", file_data)}
        
        response = await self.client.post(
            f"{self.config.base_url}/files",
            headers={"x-apikey": self.config.api_key},
            files=files
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to submit file for scanning")
            
        return response.json()
    
    async def get_url_report(self, url: str) -> Dict[str, Any]:
        """Get URL analysis report"""
        url_id = base64.urlsafe_b64encode(url.encode()).decode().strip('=')
        
        response = await self.client.get(
            f"{self.config.base_url}/urls/{url_id}",
            headers={"x-apikey": self.config.api_key}
        )
        
        if response.status_code == 404:
            return {"error": "URL not found in VirusTotal database"}
        elif response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to get URL report")
            
        return response.json()
    
    async def scan_url(self, url: str) -> Dict[str, Any]:
        """Submit a URL for scanning"""
        response = await self.client.post(
            f"{self.config.base_url}/urls",
            headers={"x-apikey": self.config.api_key},
            data={"url": url}
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to submit URL for scanning")
            
        return response.json()
    
    async def get_ip_report(self, ip_address: str) -> Dict[str, Any]:
        """Get IP address analysis report"""
        response = await self.client.get(
            f"{self.config.base_url}/ip_addresses/{ip_address}",
            headers={"x-apikey": self.config.api_key}
        )
        
        if response.status_code == 404:
            return {"error": "IP address not found in VirusTotal database"}
        elif response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to get IP report")
            
        return response.json()
    
    async def get_domain_report(self, domain: str) -> Dict[str, Any]:
        """Get domain analysis report"""
        response = await self.client.get(
            f"{self.config.base_url}/domains/{domain}",
            headers={"x-apikey": self.config.api_key}
        )
        
        if response.status_code == 404:
            return {"error": "Domain not found in VirusTotal database"}
        elif response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to get domain report")
            
        return response.json()
    
    async def search_indicators(self, query: str, limit: int = 20) -> Dict[str, Any]:
        """Search for threat indicators"""
        response = await self.client.get(
            f"{self.config.base_url}/intelligence/search",
            headers={"x-apikey": self.config.api_key},
            params={"query": query, "limit": limit}
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to search indicators")
            
        return response.json()
    
    async def get_analysis_status(self, analysis_id: str) -> Dict[str, Any]:
        """Get analysis status"""
        response = await self.client.get(
            f"{self.config.base_url}/analyses/{analysis_id}",
            headers={"x-apikey": self.config.api_key}
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to get analysis status")
            
        return response.json()
    
    def calculate_file_hash(self, file_data: bytes) -> str:
        """Calculate SHA-256 hash of file data"""
        return hashlib.sha256(file_data).hexdigest()
    
    def parse_threat_level(self, stats: Dict[str, Any]) -> str:
        """Parse threat level from VirusTotal stats"""
        malicious = stats.get("malicious", 0)
        suspicious = stats.get("suspicious", 0)
        total = stats.get("total", 0)
        
        if malicious > 0:
            if malicious >= total * 0.5:  # 50% or more engines detect as malicious
                return "high"
            else:
                return "medium"
        elif suspicious > 0:
            return "low"
        else:
            return "clean"
    
    async def enrich_threat_intelligence(self, indicators: List[str]) -> List[ThreatIntelligence]:
        """Enrich threat intelligence data"""
        enriched_data = []
        
        for indicator in indicators:
            try:
                # Determine indicator type
                if "." in indicator and not indicator.startswith("http"):
                    # Likely an IP address or domain
                    if indicator.replace(".", "").isdigit():
                        # IP address
                        report = await self.get_ip_report(indicator)
                    else:
                        # Domain
                        report = await self.get_domain_report(indicator)
                elif indicator.startswith("http"):
                    # URL
                    report = await self.get_url_report(indicator)
                else:
                    # File hash
                    report = await self.get_file_report(indicator)
                
                if "error" not in report:
                    stats = report.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
                    threat_level = self.parse_threat_level(stats)
                    
                    ti = ThreatIntelligence(
                        indicator=indicator,
                        source="virustotal",
                        threat_level=threat_level,
                        confidence=stats.get("malicious", 0) / max(stats.get("total", 1), 1),
                        details=report,
                        timestamp=datetime.now()
                    )
                    enriched_data.append(ti)
                    
            except Exception as e:
                logger.warning(f"Failed to enrich indicator {indicator}: {e}")
                continue
                
        return enriched_data

# Global connector instance
connector = None

@app.on_event("startup")
async def startup_event():
    global connector
    connector = VirusTotalConnector(
        VirusTotalConfig(
            api_key=settings.VIRUSTOTAL_API_KEY,
            base_url=settings.VIRUSTOTAL_BASE_URL
        )
    )

@app.on_event("shutdown")
async def shutdown_event():
    if connector:
        await connector.client.aclose()

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "virustotal-connector"}

@app.get("/files/{file_hash}")
async def get_file_report(file_hash: str):
    """Get file analysis report"""
    try:
        report = await connector.get_file_report(file_hash)
        return {"report": report}
    except Exception as e:
        logger.error(f"Error getting file report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/files/scan")
async def scan_file(file_data: bytes, filename: str = None):
    """Submit file for scanning"""
    try:
        result = await connector.scan_file(file_data, filename)
        return {"result": result}
    except Exception as e:
        logger.error(f"Error scanning file: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/urls/{url:path}")
async def get_url_report(url: str):
    """Get URL analysis report"""
    try:
        report = await connector.get_url_report(url)
        return {"report": report}
    except Exception as e:
        logger.error(f"Error getting URL report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/urls/scan")
async def scan_url(url: str):
    """Submit URL for scanning"""
    try:
        result = await connector.scan_url(url)
        return {"result": result}
    except Exception as e:
        logger.error(f"Error scanning URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ip/{ip_address}")
async def get_ip_report(ip_address: str):
    """Get IP address analysis report"""
    try:
        report = await connector.get_ip_report(ip_address)
        return {"report": report}
    except Exception as e:
        logger.error(f"Error getting IP report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/domains/{domain}")
async def get_domain_report(domain: str):
    """Get domain analysis report"""
    try:
        report = await connector.get_domain_report(domain)
        return {"report": report}
    except Exception as e:
        logger.error(f"Error getting domain report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/search")
async def search_indicators(query: str, limit: int = 20):
    """Search for threat indicators"""
    try:
        results = await connector.search_indicators(query, limit)
        return {"results": results}
    except Exception as e:
        logger.error(f"Error searching indicators: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/enrich")
async def enrich_indicators(indicators: List[str]):
    """Enrich threat intelligence data"""
    try:
        enriched = await connector.enrich_threat_intelligence(indicators)
        return {"enriched_data": enriched, "count": len(enriched)}
    except Exception as e:
        logger.error(f"Error enriching indicators: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/analyses/{analysis_id}")
async def get_analysis_status(analysis_id: str):
    """Get analysis status"""
    try:
        status = await connector.get_analysis_status(analysis_id)
        return {"status": status}
    except Exception as e:
        logger.error(f"Error getting analysis status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8008)
