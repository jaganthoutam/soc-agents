"""
Data Enrichment Service - Threat intelligence and context enhancement
"""
from fastapi import FastAPI, HTTPException, Depends, status
import httpx
import asyncio
import structlog
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json
import hashlib
import ipaddress
import re

from shared.config import settings
from shared.models import SecurityEvent, ThreatIntelligence, Notification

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
    title="SOCs Agent Data Enrichment Service",
    description="Threat intelligence and context enhancement",
    version="1.0.0"
)

# Service URLs
VIRUSTOTAL_SERVICE_URL = "http://virustotal-connector:8008"
CROWDSTRIKE_SERVICE_URL = "http://crowdstrike-connector:8006"
SLACK_SERVICE_URL = "http://slack-connector:8007"


class ThreatIntelligenceEnricher:
    """Main threat intelligence enrichment service"""
    
    def __init__(self):
        self.ioc_cache = {}
        self.reputation_cache = {}
        self.cache_ttl = 3600  # 1 hour
    
    async def enrich_event(self, event: SecurityEvent) -> Dict[str, Any]:
        """Enrich security event with threat intelligence"""
        try:
            enrichment_data = {
                "iocs": [],
                "reputation_scores": {},
                "threat_actors": [],
                "attack_vectors": [],
                "malware_families": [],
                "geolocation": {},
                "domain_info": {},
                "file_analysis": {},
                "network_analysis": {},
                "confidence_scores": {},
                "enrichment_timestamp": datetime.utcnow().isoformat()
            }
            
            # Extract IOCs from event
            iocs = await self._extract_iocs(event)
            enrichment_data["iocs"] = iocs
            
            # Enrich each IOC
            for ioc in iocs:
                ioc_type = ioc.get("type")
                ioc_value = ioc.get("value")
                
                if ioc_type == "ip_address":
                    await self._enrich_ip_address(ioc_value, enrichment_data)
                elif ioc_type == "domain":
                    await self._enrich_domain(ioc_value, enrichment_data)
                elif ioc_type == "file_hash":
                    await self._enrich_file_hash(ioc_value, enrichment_data)
                elif ioc_type == "url":
                    await self._enrich_url(ioc_value, enrichment_data)
            
            # Perform behavioral analysis
            behavioral_analysis = await self._analyze_behavioral_patterns(event)
            enrichment_data["behavioral_analysis"] = behavioral_analysis
            
            # Perform network analysis
            network_analysis = await self._analyze_network_patterns(event)
            enrichment_data["network_analysis"] = network_analysis
            
            # Calculate overall threat score
            threat_score = await self._calculate_threat_score(enrichment_data)
            enrichment_data["threat_score"] = threat_score
            
            logger.info("Event enriched", event_id=str(event.id), threat_score=threat_score)
            return enrichment_data
            
        except Exception as e:
            logger.error("Error enriching event", error=str(e), event_id=str(event.id))
            return {}
    
    async def _extract_iocs(self, event: SecurityEvent) -> List[Dict[str, Any]]:
        """Extract Indicators of Compromise from event"""
        iocs = []
        
        # Extract IP addresses
        if event.ip_address:
            iocs.append({
                "type": "ip_address",
                "value": event.ip_address,
                "source": "event_data",
                "confidence": 0.9
            })
        
        # Extract from raw data
        raw_data = event.raw_data or {}
        
        # IP addresses in raw data
        if "source_ip" in raw_data:
            iocs.append({
                "type": "ip_address",
                "value": raw_data["source_ip"],
                "source": "raw_data",
                "confidence": 0.8
            })
        
        if "dest_ip" in raw_data:
            iocs.append({
                "type": "ip_address",
                "value": raw_data["dest_ip"],
                "source": "raw_data",
                "confidence": 0.8
            })
        
        # Domains
        if "domain" in raw_data:
            iocs.append({
                "type": "domain",
                "value": raw_data["domain"],
                "source": "raw_data",
                "confidence": 0.8
            })
        
        # URLs
        if "url" in raw_data:
            iocs.append({
                "type": "url",
                "value": raw_data["url"],
                "source": "raw_data",
                "confidence": 0.8
            })
        
        # File hashes
        if "file_hash" in raw_data:
            iocs.append({
                "type": "file_hash",
                "value": raw_data["file_hash"],
                "source": "raw_data",
                "confidence": 0.9
            })
        
        # Extract from description using regex
        description = event.description or ""
        
        # IP address pattern
        ip_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
        ip_matches = re.findall(ip_pattern, description)
        for ip in ip_matches:
            if ip not in [ioc["value"] for ioc in iocs]:
                iocs.append({
                    "type": "ip_address",
                    "value": ip,
                    "source": "description",
                    "confidence": 0.6
                })
        
        # Domain pattern
        domain_pattern = r'\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}\b'
        domain_matches = re.findall(domain_pattern, description)
        for domain in domain_matches:
            if domain not in [ioc["value"] for ioc in iocs]:
                iocs.append({
                    "type": "domain",
                    "value": domain,
                    "source": "description",
                    "confidence": 0.6
                })
        
        return iocs
    
    async def _enrich_ip_address(self, ip: str, enrichment_data: Dict[str, Any]):
        """Enrich IP address with threat intelligence"""
        try:
            # Check cache first
            cache_key = f"ip_{ip}"
            if cache_key in self.reputation_cache:
                cached_data = self.reputation_cache[cache_key]
                if datetime.utcnow().timestamp() - cached_data["timestamp"] < self.cache_ttl:
                    enrichment_data["reputation_scores"][ip] = cached_data["data"]
                    return
            
            # Query VirusTotal for IP reputation
            async with httpx.AsyncClient() as client:
                try:
                    response = await client.get(
                        f"{VIRUSTOTAL_SERVICE_URL}/ip/{ip}",
                        timeout=10.0
                    )
                    if response.status_code == 200:
                        vt_data = response.json()
                        reputation_score = vt_data.get("reputation_score", 0)
                        enrichment_data["reputation_scores"][ip] = {
                            "score": reputation_score,
                            "source": "virustotal",
                            "malicious": reputation_score > 0.5
                        }
                        
                        # Cache the result
                        self.reputation_cache[cache_key] = {
                            "data": enrichment_data["reputation_scores"][ip],
                            "timestamp": datetime.utcnow().timestamp()
                        }
                except Exception as e:
                    logger.warning("VirusTotal IP lookup failed", ip=ip, error=str(e))
            
            # Geolocation lookup
            geolocation = await self._get_ip_geolocation(ip)
            if geolocation:
                enrichment_data["geolocation"][ip] = geolocation
            
            # Check if IP is in known threat actor ranges
            threat_actor = await self._check_threat_actor_ip(ip)
            if threat_actor:
                enrichment_data["threat_actors"].append(threat_actor)
            
        except Exception as e:
            logger.error("Error enriching IP address", ip=ip, error=str(e))
    
    async def _enrich_domain(self, domain: str, enrichment_data: Dict[str, Any]):
        """Enrich domain with threat intelligence"""
        try:
            # Query VirusTotal for domain reputation
            async with httpx.AsyncClient() as client:
                try:
                    response = await client.get(
                        f"{VIRUSTOTAL_SERVICE_URL}/domain/{domain}",
                        timeout=10.0
                    )
                    if response.status_code == 200:
                        vt_data = response.json()
                        reputation_score = vt_data.get("reputation_score", 0)
                        enrichment_data["reputation_scores"][domain] = {
                            "score": reputation_score,
                            "source": "virustotal",
                            "malicious": reputation_score > 0.5
                        }
                except Exception as e:
                    logger.warning("VirusTotal domain lookup failed", domain=domain, error=str(e))
            
            # Domain information
            domain_info = await self._get_domain_info(domain)
            if domain_info:
                enrichment_data["domain_info"][domain] = domain_info
            
        except Exception as e:
            logger.error("Error enriching domain", domain=domain, error=str(e))
    
    async def _enrich_file_hash(self, file_hash: str, enrichment_data: Dict[str, Any]):
        """Enrich file hash with threat intelligence"""
        try:
            # Query VirusTotal for file analysis
            async with httpx.AsyncClient() as client:
                try:
                    response = await client.get(
                        f"{VIRUSTOTAL_SERVICE_URL}/file/{file_hash}",
                        timeout=10.0
                    )
                    if response.status_code == 200:
                        vt_data = response.json()
                        detection_ratio = vt_data.get("detection_ratio", 0)
                        malware_families = vt_data.get("malware_families", [])
                        
                        enrichment_data["file_analysis"][file_hash] = {
                            "detection_ratio": detection_ratio,
                            "malware_families": malware_families,
                            "malicious": detection_ratio > 0.1
                        }
                        
                        if malware_families:
                            enrichment_data["malware_families"].extend(malware_families)
                except Exception as e:
                    logger.warning("VirusTotal file lookup failed", file_hash=file_hash, error=str(e))
            
        except Exception as e:
            logger.error("Error enriching file hash", file_hash=file_hash, error=str(e))
    
    async def _enrich_url(self, url: str, enrichment_data: Dict[str, Any]):
        """Enrich URL with threat intelligence"""
        try:
            # Query VirusTotal for URL analysis
            async with httpx.AsyncClient() as client:
                try:
                    response = await client.get(
                        f"{VIRUSTOTAL_SERVICE_URL}/url/{url}",
                        timeout=10.0
                    )
                    if response.status_code == 200:
                        vt_data = response.json()
                        detection_ratio = vt_data.get("detection_ratio", 0)
                        
                        enrichment_data["reputation_scores"][url] = {
                            "score": detection_ratio,
                            "source": "virustotal",
                            "malicious": detection_ratio > 0.1
                        }
                except Exception as e:
                    logger.warning("VirusTotal URL lookup failed", url=url, error=str(e))
            
        except Exception as e:
            logger.error("Error enriching URL", url=url, error=str(e))
    
    async def _get_ip_geolocation(self, ip: str) -> Optional[Dict[str, Any]]:
        """Get IP geolocation information"""
        try:
            # This would typically use a geolocation service like MaxMind or IPinfo
            # For now, we'll provide a basic implementation
            if ipaddress.ip_address(ip).is_private:
                return {
                    "country": "Private",
                    "region": "Private",
                    "city": "Private",
                    "isp": "Private Network"
                }
            
            # Mock geolocation data
            return {
                "country": "Unknown",
                "region": "Unknown",
                "city": "Unknown",
                "isp": "Unknown"
            }
        except Exception as e:
            logger.error("Error getting IP geolocation", ip=ip, error=str(e))
            return None
    
    async def _get_domain_info(self, domain: str) -> Optional[Dict[str, Any]]:
        """Get domain information"""
        try:
            # This would typically use WHOIS or domain reputation services
            return {
                "registrar": "Unknown",
                "creation_date": "Unknown",
                "expiration_date": "Unknown",
                "nameservers": [],
                "status": "Unknown"
            }
        except Exception as e:
            logger.error("Error getting domain info", domain=domain, error=str(e))
            return None
    
    async def _check_threat_actor_ip(self, ip: str) -> Optional[Dict[str, Any]]:
        """Check if IP belongs to known threat actors"""
        try:
            # This would typically query threat intelligence feeds
            # For now, we'll provide a basic implementation
            known_threat_actors = {
                "192.168.1.100": {"name": "APT1", "country": "China"},
                "10.0.0.50": {"name": "Lazarus", "country": "North Korea"}
            }
            
            return known_threat_actors.get(ip)
        except Exception as e:
            logger.error("Error checking threat actor IP", ip=ip, error=str(e))
            return None
    
    async def _analyze_behavioral_patterns(self, event: SecurityEvent) -> Dict[str, Any]:
        """Analyze behavioral patterns in the event"""
        try:
            patterns = {
                "suspicious_indicators": [],
                "risk_factors": [],
                "anomaly_score": 0.0
            }
            
            # Check for suspicious patterns
            if event.user_id:
                if "admin" in event.user_id.lower() or "root" in event.user_id.lower():
                    patterns["suspicious_indicators"].append("privileged_account_access")
                    patterns["anomaly_score"] += 0.3
            
            # Check for off-hours activity
            event_hour = event.timestamp.hour
            if event_hour < 6 or event_hour > 22:
                patterns["suspicious_indicators"].append("off_hours_activity")
                patterns["anomaly_score"] += 0.2
            
            # Check for unusual file access
            if event.raw_data and "file_path" in event.raw_data:
                file_path = event.raw_data["file_path"]
                sensitive_files = ["password", "secret", "key", "config", "admin"]
                if any(sensitive in file_path.lower() for sensitive in sensitive_files):
                    patterns["suspicious_indicators"].append("sensitive_file_access")
                    patterns["anomaly_score"] += 0.4
            
            # Check for network anomalies
            if event.ip_address:
                if not event.ip_address.startswith(("192.168.", "10.", "172.")):
                    patterns["suspicious_indicators"].append("external_network_access")
                    patterns["anomaly_score"] += 0.2
            
            return patterns
        except Exception as e:
            logger.error("Error analyzing behavioral patterns", error=str(e))
            return {}
    
    async def _analyze_network_patterns(self, event: SecurityEvent) -> Dict[str, Any]:
        """Analyze network patterns in the event"""
        try:
            network_analysis = {
                "traffic_patterns": [],
                "protocol_analysis": {},
                "port_analysis": {},
                "bandwidth_usage": 0
            }
            
            # Analyze network protocols
            if event.raw_data and "protocol" in event.raw_data:
                protocol = event.raw_data["protocol"]
                network_analysis["protocol_analysis"][protocol] = {
                    "frequency": 1,
                    "risk_level": "high" if protocol in ["tor", "bitcoin"] else "medium"
                }
            
            # Analyze ports
            if event.raw_data and "port" in event.raw_data:
                port = event.raw_data["port"]
                network_analysis["port_analysis"][port] = {
                    "frequency": 1,
                    "risk_level": "high" if port in [22, 23, 3389] else "medium"
                }
            
            return network_analysis
        except Exception as e:
            logger.error("Error analyzing network patterns", error=str(e))
            return {}
    
    async def _calculate_threat_score(self, enrichment_data: Dict[str, Any]) -> float:
        """Calculate overall threat score based on enrichment data"""
        try:
            score = 0.0
            factors = 0
            
            # Reputation scores
            for ioc, reputation in enrichment_data.get("reputation_scores", {}).items():
                if reputation.get("malicious"):
                    score += reputation.get("score", 0)
                    factors += 1
            
            # Behavioral analysis
            behavioral = enrichment_data.get("behavioral_analysis", {})
            if behavioral.get("anomaly_score", 0) > 0:
                score += behavioral["anomaly_score"]
                factors += 1
            
            # File analysis
            for file_hash, analysis in enrichment_data.get("file_analysis", {}).items():
                if analysis.get("malicious"):
                    score += analysis.get("detection_ratio", 0)
                    factors += 1
            
            # Threat actors
            if enrichment_data.get("threat_actors"):
                score += 0.8
                factors += 1
            
            # Malware families
            if enrichment_data.get("malware_families"):
                score += 0.6
                factors += 1
            
            return score / factors if factors > 0 else 0.0
        except Exception as e:
            logger.error("Error calculating threat score", error=str(e))
            return 0.0


# Initialize enricher
enricher = ThreatIntelligenceEnricher()


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "SOCs Agent Data Enrichment Service",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "cache_size": len(enricher.ioc_cache) + len(enricher.reputation_cache)
    }


@app.post("/enrich")
async def enrich_event(request: Dict[str, Any]):
    """Enrich a security event with threat intelligence"""
    try:
        event_data = request.get("event")
        if not event_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Event data required"
            )
        
        event = SecurityEvent(**event_data)
        enrichment_result = await enricher.enrich_event(event)
        
        return {
            "event_id": str(event.id),
            "enrichment": enrichment_result,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Error enriching event", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Event enrichment failed"
        )


@app.get("/iocs")
async def get_iocs(limit: int = 100, offset: int = 0):
    """Get cached IOCs"""
    try:
        iocs = list(enricher.ioc_cache.values())
        return {
            "iocs": iocs[offset:offset + limit],
            "total": len(iocs),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error("Error getting IOCs", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get IOCs"
        )


@app.get("/reputation/{ioc}")
async def get_reputation(ioc: str):
    """Get reputation for a specific IOC"""
    try:
        cache_key = f"ioc_{ioc}"
        if cache_key in enricher.reputation_cache:
            return enricher.reputation_cache[cache_key]
        else:
            return {"message": "IOC not found in cache"}
    except Exception as e:
        logger.error("Error getting reputation", ioc=ioc, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get reputation"
        )


@app.get("/stats")
async def get_enrichment_stats():
    """Get enrichment service statistics"""
    try:
        return {
            "ioc_cache_size": len(enricher.ioc_cache),
            "reputation_cache_size": len(enricher.reputation_cache),
            "cache_ttl": enricher.cache_ttl,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error("Error getting enrichment stats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get statistics"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=8011,
        reload=True,
        log_level=settings.log_level.lower()
    )
