"""
Advanced Threat Detection Engine
AI-powered threat analysis and classification
"""

import re
import hashlib
import ipaddress
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import asyncio
import json
from dataclasses import dataclass
from enum import Enum

class ThreatType(str, Enum):
    MALWARE = "malware"
    INTRUSION = "intrusion"
    DATA_EXFILTRATION = "data_exfiltration"
    LATERAL_MOVEMENT = "lateral_movement"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    PERSISTENCE = "persistence"
    COMMAND_AND_CONTROL = "command_and_control"
    RECONNAISSANCE = "reconnaissance"
    BRUTE_FORCE = "brute_force"
    PHISHING = "phishing"
    INSIDER_THREAT = "insider_threat"
    UNKNOWN = "unknown"

class ThreatSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class ThreatIndicator:
    """Threat indicator with confidence score"""
    type: str
    value: str
    confidence: float
    source: str
    description: str

@dataclass
class ThreatAnalysis:
    """Complete threat analysis result"""
    threat_type: ThreatType
    severity: ThreatSeverity
    confidence: float
    indicators: List[ThreatIndicator]
    risk_score: float
    recommendations: List[str]
    false_positive_probability: float

class ThreatDetectionEngine:
    """Advanced threat detection using multiple analysis techniques"""
    
    def __init__(self):
        self.malware_signatures = self._load_malware_signatures()
        self.suspicious_patterns = self._load_suspicious_patterns()
        self.ioc_database = {}
        self.behavioral_baselines = {}
        
    def _load_malware_signatures(self) -> Dict[str, List[str]]:
        """Load malware signatures and patterns"""
        return {
            "file_hashes": [
                # Known malicious file hashes (examples)
                "d41d8cd98f00b204e9800998ecf8427e",  # Example MD5
                "e3b0c44298fc1c149afbf4c8996fb924",  # Example SHA256
            ],
            "file_names": [
                r".*\.exe$",
                r".*\.scr$",
                r".*\.bat$",
                r".*\.cmd$",
                r".*\.com$",
                r".*\.pif$",
                r".*\.vbs$",
                r".*\.js$",
                r".*\.jar$",
            ],
            "registry_keys": [
                r"HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run",
                r"HKEY_CURRENT_USER\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run",
            ],
            "network_patterns": [
                r"https?://[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",
                r"tor2web\.onion",
                r"bitcoin:[13][a-km-zA-HJ-NP-Z1-9]{25,34}",
            ]
        }
    
    def _load_suspicious_patterns(self) -> Dict[str, List[str]]:
        """Load suspicious behavioral patterns"""
        return {
            "powershell_commands": [
                r"Invoke-Expression",
                r"Invoke-WebRequest",
                r"DownloadString",
                r"Base64",
                r"EncodedCommand",
                r"Bypass",
                r"ExecutionPolicy",
            ],
            "cmd_commands": [
                r"wmic.*process.*call.*create",
                r"schtasks.*/create",
                r"at.*[0-9]{2}:[0-9]{2}",
                r"net.*user.*/add",
                r"net.*localgroup.*administrators.*/add",
            ],
            "file_operations": [
                r"copy.*\.exe",
                r"move.*\.exe",
                r"del.*\.log",
                r"attrib.*\+h",
            ],
            "network_operations": [
                r"nslookup.*[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",
                r"ping.*-t",
                r"telnet.*[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",
            ]
        }
    
    async def analyze_event(self, event_data: Dict[str, Any]) -> ThreatAnalysis:
        """Analyze security event for threats"""
        try:
            # Extract indicators
            indicators = await self._extract_indicators(event_data)
            
            # Analyze threat type
            threat_type, threat_confidence = await self._classify_threat_type(event_data, indicators)
            
            # Calculate risk score
            risk_score = await self._calculate_risk_score(event_data, indicators, threat_type)
            
            # Determine severity
            severity = self._determine_severity(risk_score, threat_confidence)
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(threat_type, indicators, risk_score)
            
            # Calculate false positive probability
            false_positive_prob = await self._calculate_false_positive_probability(event_data, threat_type)
            
            return ThreatAnalysis(
                threat_type=threat_type,
                severity=severity,
                confidence=threat_confidence,
                indicators=indicators,
                risk_score=risk_score,
                recommendations=recommendations,
                false_positive_probability=false_positive_prob
            )
            
        except Exception as e:
            # Return unknown threat if analysis fails
            return ThreatAnalysis(
                threat_type=ThreatType.UNKNOWN,
                severity=ThreatSeverity.LOW,
                confidence=0.0,
                indicators=[],
                risk_score=0.0,
                recommendations=["Manual review required"],
                false_positive_probability=0.5
            )
    
    async def _extract_indicators(self, event_data: Dict[str, Any]) -> List[ThreatIndicator]:
        """Extract threat indicators from event data"""
        indicators = []
        
        # Extract from raw data
        raw_data = event_data.get("raw_data", {})
        
        # File-based indicators
        if "file_path" in raw_data:
            file_path = raw_data["file_path"]
            if self._is_suspicious_file(file_path):
                indicators.append(ThreatIndicator(
                    type="suspicious_file",
                    value=file_path,
                    confidence=0.7,
                    source="file_analysis",
                    description=f"Suspicious file path: {file_path}"
                ))
        
        # Hash-based indicators
        if "file_hash" in raw_data:
            file_hash = raw_data["file_hash"]
            if self._is_malicious_hash(file_hash):
                indicators.append(ThreatIndicator(
                    type="malicious_hash",
                    value=file_hash,
                    confidence=0.9,
                    source="hash_database",
                    description=f"Known malicious file hash: {file_hash}"
                ))
        
        # IP-based indicators
        if "ip_address" in raw_data:
            ip_address = raw_data["ip_address"]
            if self._is_suspicious_ip(ip_address):
                indicators.append(ThreatIndicator(
                    type="suspicious_ip",
                    value=ip_address,
                    confidence=0.6,
                    source="ip_reputation",
                    description=f"Suspicious IP address: {ip_address}"
                ))
        
        # Command-based indicators
        if "command" in raw_data:
            command = raw_data["command"]
            suspicious_commands = self._find_suspicious_commands(command)
            for cmd in suspicious_commands:
                indicators.append(ThreatIndicator(
                    type="suspicious_command",
                    value=cmd,
                    confidence=0.8,
                    source="command_analysis",
                    description=f"Suspicious command pattern: {cmd}"
                ))
        
        # URL-based indicators
        if "url" in raw_data:
            url = raw_data["url"]
            if self._is_suspicious_url(url):
                indicators.append(ThreatIndicator(
                    type="suspicious_url",
                    value=url,
                    confidence=0.7,
                    source="url_analysis",
                    description=f"Suspicious URL: {url}"
                ))
        
        return indicators
    
    def _is_suspicious_file(self, file_path: str) -> bool:
        """Check if file path is suspicious"""
        for pattern in self.malware_signatures["file_names"]:
            if re.search(pattern, file_path, re.IGNORECASE):
                return True
        return False
    
    def _is_malicious_hash(self, file_hash: str) -> bool:
        """Check if file hash is known malicious"""
        return file_hash.lower() in [h.lower() for h in self.malware_signatures["file_hashes"]]
    
    def _is_suspicious_ip(self, ip_address: str) -> bool:
        """Check if IP address is suspicious"""
        try:
            ip = ipaddress.ip_address(ip_address)
            
            # Check for private IPs (potential lateral movement)
            if ip.is_private:
                return True
            
            # Check for known malicious IPs (simplified)
            malicious_ips = [
                "127.0.0.1",  # Localhost (context-dependent)
                "0.0.0.0",    # Invalid IP
            ]
            
            return ip_address in malicious_ips
            
        except ValueError:
            return True  # Invalid IP format
    
    def _find_suspicious_commands(self, command: str) -> List[str]:
        """Find suspicious command patterns"""
        suspicious = []
        
        for category, patterns in self.suspicious_patterns.items():
            for pattern in patterns:
                if re.search(pattern, command, re.IGNORECASE):
                    suspicious.append(f"{category}: {pattern}")
        
        return suspicious
    
    def _is_suspicious_url(self, url: str) -> bool:
        """Check if URL is suspicious"""
        for pattern in self.malware_signatures["network_patterns"]:
            if re.search(pattern, url, re.IGNORECASE):
                return True
        return False
    
    async def _classify_threat_type(self, event_data: Dict[str, Any], indicators: List[ThreatIndicator]) -> Tuple[ThreatType, float]:
        """Classify the type of threat"""
        threat_scores = {
            ThreatType.MALWARE: 0.0,
            ThreatType.INTRUSION: 0.0,
            ThreatType.DATA_EXFILTRATION: 0.0,
            ThreatType.LATERAL_MOVEMENT: 0.0,
            ThreatType.PRIVILEGE_ESCALATION: 0.0,
            ThreatType.PERSISTENCE: 0.0,
            ThreatType.COMMAND_AND_CONTROL: 0.0,
            ThreatType.RECONNAISSANCE: 0.0,
            ThreatType.BRUTE_FORCE: 0.0,
            ThreatType.PHISHING: 0.0,
            ThreatType.INSIDER_THREAT: 0.0,
        }
        
        # Score based on indicators
        for indicator in indicators:
            if indicator.type == "malicious_hash":
                threat_scores[ThreatType.MALWARE] += indicator.confidence * 0.8
            elif indicator.type == "suspicious_file":
                threat_scores[ThreatType.MALWARE] += indicator.confidence * 0.6
            elif indicator.type == "suspicious_command":
                if "privilege" in indicator.value.lower():
                    threat_scores[ThreatType.PRIVILEGE_ESCALATION] += indicator.confidence * 0.7
                elif "lateral" in indicator.value.lower():
                    threat_scores[ThreatType.LATERAL_MOVEMENT] += indicator.confidence * 0.7
                else:
                    threat_scores[ThreatType.INTRUSION] += indicator.confidence * 0.6
            elif indicator.type == "suspicious_ip":
                threat_scores[ThreatType.INTRUSION] += indicator.confidence * 0.5
            elif indicator.type == "suspicious_url":
                threat_scores[ThreatType.PHISHING] += indicator.confidence * 0.6
        
        # Score based on event type
        event_type = event_data.get("event_type", "").lower()
        if "malware" in event_type:
            threat_scores[ThreatType.MALWARE] += 0.8
        elif "intrusion" in event_type:
            threat_scores[ThreatType.INTRUSION] += 0.8
        elif "data_breach" in event_type:
            threat_scores[ThreatType.DATA_EXFILTRATION] += 0.8
        elif "unauthorized_access" in event_type:
            threat_scores[ThreatType.INTRUSION] += 0.7
        
        # Find highest scoring threat type
        max_threat = max(threat_scores.items(), key=lambda x: x[1])
        
        if max_threat[1] > 0.5:
            return max_threat[0], max_threat[1]
        else:
            return ThreatType.UNKNOWN, 0.3
    
    async def _calculate_risk_score(self, event_data: Dict[str, Any], indicators: List[ThreatIndicator], threat_type: ThreatType) -> float:
        """Calculate overall risk score (0.0 to 1.0)"""
        base_score = 0.0
        
        # Base score from threat type
        threat_type_scores = {
            ThreatType.MALWARE: 0.8,
            ThreatType.INTRUSION: 0.7,
            ThreatType.DATA_EXFILTRATION: 0.9,
            ThreatType.LATERAL_MOVEMENT: 0.6,
            ThreatType.PRIVILEGE_ESCALATION: 0.8,
            ThreatType.PERSISTENCE: 0.7,
            ThreatType.COMMAND_AND_CONTROL: 0.8,
            ThreatType.RECONNAISSANCE: 0.4,
            ThreatType.BRUTE_FORCE: 0.5,
            ThreatType.PHISHING: 0.6,
            ThreatType.INSIDER_THREAT: 0.9,
            ThreatType.UNKNOWN: 0.3,
        }
        
        base_score = threat_type_scores.get(threat_type, 0.3)
        
        # Adjust based on indicators
        indicator_bonus = sum(indicator.confidence * 0.1 for indicator in indicators)
        
        # Adjust based on severity
        severity = event_data.get("severity", "low").lower()
        severity_multipliers = {
            "low": 0.5,
            "medium": 0.7,
            "high": 0.9,
            "critical": 1.0,
        }
        
        severity_multiplier = severity_multipliers.get(severity, 0.5)
        
        # Calculate final score
        final_score = min(1.0, (base_score + indicator_bonus) * severity_multiplier)
        
        return final_score
    
    def _determine_severity(self, risk_score: float, confidence: float) -> ThreatSeverity:
        """Determine threat severity based on risk score and confidence"""
        combined_score = (risk_score + confidence) / 2
        
        if combined_score >= 0.8:
            return ThreatSeverity.CRITICAL
        elif combined_score >= 0.6:
            return ThreatSeverity.HIGH
        elif combined_score >= 0.4:
            return ThreatSeverity.MEDIUM
        else:
            return ThreatSeverity.LOW
    
    async def _generate_recommendations(self, threat_type: ThreatType, indicators: List[ThreatIndicator], risk_score: float) -> List[str]:
        """Generate security recommendations based on threat analysis"""
        recommendations = []
        
        # General recommendations based on threat type
        if threat_type == ThreatType.MALWARE:
            recommendations.extend([
                "Isolate affected systems immediately",
                "Run full antivirus scan",
                "Check for lateral movement",
                "Review file system changes"
            ])
        elif threat_type == ThreatType.INTRUSION:
            recommendations.extend([
                "Block suspicious IP addresses",
                "Review network logs for lateral movement",
                "Check for privilege escalation attempts",
                "Verify system integrity"
            ])
        elif threat_type == ThreatType.DATA_EXFILTRATION:
            recommendations.extend([
                "Immediately block data exfiltration channels",
                "Review data access logs",
                "Check for compromised accounts",
                "Implement data loss prevention measures"
            ])
        elif threat_type == ThreatType.LATERAL_MOVEMENT:
            recommendations.extend([
                "Segment network to prevent further spread",
                "Review authentication logs",
                "Check for compromised credentials",
                "Implement network monitoring"
            ])
        
        # Recommendations based on indicators
        for indicator in indicators:
            if indicator.type == "malicious_hash":
                recommendations.append(f"Add hash {indicator.value} to blocklist")
            elif indicator.type == "suspicious_ip":
                recommendations.append(f"Block IP address {indicator.value}")
            elif indicator.type == "suspicious_command":
                recommendations.append("Review command execution policies")
        
        # Risk-based recommendations
        if risk_score > 0.8:
            recommendations.append("Escalate to incident response team immediately")
        elif risk_score > 0.6:
            recommendations.append("Increase monitoring and alerting")
        
        return list(set(recommendations))  # Remove duplicates
    
    async def _calculate_false_positive_probability(self, event_data: Dict[str, Any], threat_type: ThreatType) -> float:
        """Calculate probability that this is a false positive"""
        # This is a simplified calculation
        # In a real system, this would use ML models and historical data
        
        base_fp_prob = 0.1  # Base false positive probability
        
        # Adjust based on threat type
        fp_adjustments = {
            ThreatType.MALWARE: -0.05,  # Lower FP for malware
            ThreatType.INTRUSION: 0.0,
            ThreatType.DATA_EXFILTRATION: -0.1,  # Lower FP for data exfiltration
            ThreatType.LATERAL_MOVEMENT: 0.05,   # Higher FP for lateral movement
            ThreatType.PRIVILEGE_ESCALATION: 0.0,
            ThreatType.PERSISTENCE: 0.0,
            ThreatType.COMMAND_AND_CONTROL: -0.05,
            ThreatType.RECONNAISSANCE: 0.1,     # Higher FP for reconnaissance
            ThreatType.BRUTE_FORCE: 0.05,
            ThreatType.PHISHING: 0.0,
            ThreatType.INSIDER_THREAT: -0.1,    # Lower FP for insider threats
            ThreatType.UNKNOWN: 0.3,            # Higher FP for unknown threats
        }
        
        adjustment = fp_adjustments.get(threat_type, 0.0)
        final_fp_prob = max(0.0, min(1.0, base_fp_prob + adjustment))
        
        return final_fp_prob
