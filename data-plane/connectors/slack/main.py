"""
Slack Connector Service
Integrates with Slack API for notifications and collaboration
"""

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import httpx
import asyncio
from datetime import datetime
import logging
from shared.models import SecurityEvent, Notification
from shared.config import get_settings

app = FastAPI(title="Slack Connector", version="1.0.0")
settings = get_settings()
logger = logging.getLogger(__name__)

class SlackConfig(BaseModel):
    bot_token: str
    app_token: str
    signing_secret: str
    webhook_url: Optional[str] = None

class SlackConnector:
    def __init__(self, config: SlackConfig):
        self.config = config
        self.client = httpx.AsyncClient()
        
    async def send_message(self, channel: str, text: str, blocks: List[Dict] = None) -> Dict[str, Any]:
        """Send a message to a Slack channel"""
        payload = {
            "channel": channel,
            "text": text
        }
        
        if blocks:
            payload["blocks"] = blocks
            
        response = await self.client.post(
            "https://slack.com/api/chat.postMessage",
            headers={"Authorization": f"Bearer {self.config.bot_token}"},
            json=payload
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to send message")
            
        result = response.json()
        if not result.get("ok"):
            raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
            
        return result
    
    async def send_webhook(self, text: str, blocks: List[Dict] = None) -> Dict[str, Any]:
        """Send a message via webhook"""
        if not self.config.webhook_url:
            raise HTTPException(status_code=400, detail="Webhook URL not configured")
            
        payload = {"text": text}
        if blocks:
            payload["blocks"] = blocks
            
        response = await self.client.post(self.config.webhook_url, json=payload)
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to send webhook")
            
        return {"status": "success"}
    
    async def create_security_alert_block(self, event: SecurityEvent) -> List[Dict[str, Any]]:
        """Create a formatted block for security alerts"""
        severity_colors = {
            "critical": "#ff0000",
            "high": "#ff6600", 
            "medium": "#ffcc00",
            "low": "#00cc00",
            "info": "#0066cc"
        }
        
        color = severity_colors.get(event.severity.lower(), "#666666")
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🚨 Security Alert - {event.severity.upper()}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Source:* {event.source}"
                    },
                    {
                        "type": "mrkdwn", 
                        "text": f"*Type:* {event.event_type}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Severity:* {event.severity}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Time:* {event.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}"
                    }
                ]
            }
        ]
        
        if event.details:
            details_text = f"*Details:*\n```{str(event.details)[:1000]}```"
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": details_text
                }
            })
        
        # Add action buttons
        blocks.extend([
            {
                "type": "divider"
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "View Details"
                        },
                        "url": f"{settings.FRONTEND_URL}/events/{event.id}",
                        "style": "primary"
                    },
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "Create Case"
                        },
                        "url": f"{settings.FRONTEND_URL}/cases/new?event_id={event.id}",
                        "style": "danger"
                    }
                ]
            }
        ])
        
        return blocks
    
    async def create_case_notification_block(self, case: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create a formatted block for case notifications"""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📋 New Security Case - {case.get('title', 'Untitled')}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Case ID:* {case.get('id', 'N/A')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Priority:* {case.get('priority', 'Medium')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Status:* {case.get('status', 'Open')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Assignee:* {case.get('assignee', 'Unassigned')}"
                    }
                ]
            }
        ]
        
        if case.get('description'):
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Description:*\n{case['description'][:500]}"
                }
            })
        
        blocks.extend([
            {
                "type": "divider"
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "View Case"
                        },
                        "url": f"{settings.FRONTEND_URL}/cases/{case.get('id')}",
                        "style": "primary"
                    }
                ]
            }
        ])
        
        return blocks
    
    async def get_channels(self) -> List[Dict[str, Any]]:
        """Get list of channels"""
        response = await self.client.get(
            "https://slack.com/api/conversations.list",
            headers={"Authorization": f"Bearer {self.config.bot_token}"}
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to fetch channels")
            
        result = response.json()
        if not result.get("ok"):
            raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
            
        return result.get("channels", [])
    
    async def get_users(self) -> List[Dict[str, Any]]:
        """Get list of users"""
        response = await self.client.get(
            "https://slack.com/api/users.list",
            headers={"Authorization": f"Bearer {self.config.bot_token}"}
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Failed to fetch users")
            
        result = response.json()
        if not result.get("ok"):
            raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
            
        return result.get("members", [])

# Global connector instance
connector = None

@app.on_event("startup")
async def startup_event():
    global connector
    connector = SlackConnector(
        SlackConfig(
            bot_token=settings.SLACK_BOT_TOKEN,
            app_token=settings.SLACK_APP_TOKEN,
            signing_secret=settings.SLACK_SIGNING_SECRET,
            webhook_url=settings.SLACK_WEBHOOK_URL
        )
    )

@app.on_event("shutdown")
async def shutdown_event():
    if connector:
        await connector.client.aclose()

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "slack-connector"}

@app.post("/notifications/security-alert")
async def send_security_alert(alert: SecurityEvent, channel: str = "#security-alerts"):
    """Send a security alert to Slack"""
    try:
        blocks = await connector.create_security_alert_block(alert)
        result = await connector.send_message(channel, f"Security Alert: {alert.event_type}", blocks)
        return {"status": "sent", "channel": channel, "ts": result.get("ts")}
    except Exception as e:
        logger.error(f"Error sending security alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/notifications/case")
async def send_case_notification(case: Dict[str, Any], channel: str = "#security-cases"):
    """Send a case notification to Slack"""
    try:
        blocks = await connector.create_case_notification_block(case)
        result = await connector.send_message(channel, f"New Security Case: {case.get('title')}", blocks)
        return {"status": "sent", "channel": channel, "ts": result.get("ts")}
    except Exception as e:
        logger.error(f"Error sending case notification: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/notifications/webhook")
async def send_webhook_notification(text: str, blocks: List[Dict] = None):
    """Send a notification via webhook"""
    try:
        result = await connector.send_webhook(text, blocks)
        return {"status": "sent", "method": "webhook"}
    except Exception as e:
        logger.error(f"Error sending webhook notification: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/channels")
async def get_channels():
    """Get list of Slack channels"""
    try:
        channels = await connector.get_channels()
        return {"channels": channels, "count": len(channels)}
    except Exception as e:
        logger.error(f"Error fetching channels: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/users")
async def get_users():
    """Get list of Slack users"""
    try:
        users = await connector.get_users()
        return {"users": users, "count": len(users)}
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/events/sync")
async def sync_events():
    """Sync events and send notifications"""
    try:
        # TODO: Fetch recent events from the platform
        # For now, just return success
        logger.info("Event sync completed")
        return {"status": "success", "synced_events": 0}
    except Exception as e:
        logger.error(f"Error syncing events: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8007)
