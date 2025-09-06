"""
Shared configuration settings for the SOCs Agent platform
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    database_url: str = "postgresql://socs_user:socs_password@localhost:5432/socs_platform"
    redis_url: str = "redis://localhost:6379"
    clickhouse_url: str = "clickhouse://localhost:8123/socs_analytics"
    
    # Kafka
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_security_events_topic: str = "security-events"
    kafka_actions_topic: str = "actions"
    kafka_cases_topic: str = "cases"
    
    # AI/ML
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    default_llm_model: str = "gpt-3.5-turbo"
    max_tokens: int = 2000
    temperature: float = 0.1
    
    # Security
    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: list = ["http://localhost:3000", "http://localhost:3001"]
    
    # Monitoring
    prometheus_port: int = 9090
    log_level: str = "INFO"
    
    # Features
    enable_ai_agents: bool = True
    enable_policy_engine: bool = True
    enable_audit_logging: bool = True
    
    # External Integrations
    # CrowdStrike
    CROWDSTRIKE_CLIENT_ID: Optional[str] = None
    CROWDSTRIKE_CLIENT_SECRET: Optional[str] = None
    CROWDSTRIKE_BASE_URL: str = "https://api.crowdstrike.com"
    CROWDSTRIKE_REGION: str = "us-1"
    
    # Slack
    SLACK_BOT_TOKEN: Optional[str] = None
    SLACK_APP_TOKEN: Optional[str] = None
    SLACK_SIGNING_SECRET: Optional[str] = None
    SLACK_WEBHOOK_URL: Optional[str] = None
    
    # VirusTotal
    VIRUSTOTAL_API_KEY: Optional[str] = None
    VIRUSTOTAL_BASE_URL: str = "https://www.virustotal.com/api/v3"
    
    # Frontend
    FRONTEND_URL: str = "http://localhost:3000"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()

def get_settings() -> Settings:
    """Get the global settings instance"""
    return settings
