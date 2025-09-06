import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from enum import Enum
import structlog
from shared.config import get_settings
from shared.models import Notification, User
import redis
import json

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
    title="Notification Service",
    description="Real-time notification service for SOCs Agent platform",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis connection
redis_client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)

class NotificationType(str, Enum):
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    INFO = "info"
    SECURITY = "security"
    COMPLIANCE = "compliance"

class NotificationPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class NotificationChannel(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    SMS = "sms"
    SLACK = "slack"
    WEBHOOK = "webhook"

class CreateNotificationRequest(BaseModel):
    title: str
    message: str
    type: NotificationType = NotificationType.INFO
    priority: NotificationPriority = NotificationPriority.MEDIUM
    channels: List[NotificationChannel] = [NotificationChannel.IN_APP]
    user_id: Optional[str] = None
    tenant_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    expires_at: Optional[datetime] = None

class NotificationResponse(BaseModel):
    id: str
    title: str
    message: str
    type: NotificationType
    priority: NotificationPriority
    channels: List[NotificationChannel]
    user_id: Optional[str]
    tenant_id: Optional[str]
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    expires_at: Optional[datetime]
    read: bool = False
    read_at: Optional[datetime] = None

class NotificationFilter(BaseModel):
    user_id: Optional[str] = None
    tenant_id: Optional[str] = None
    type: Optional[NotificationType] = None
    priority: Optional[NotificationPriority] = None
    read: Optional[bool] = None
    limit: int = 50
    offset: int = 0

class NotificationService:
    def __init__(self):
        self.redis = redis_client
        self.notification_key = "notifications"
        self.user_notifications_key = "user_notifications"
        self.unread_count_key = "unread_count"
    
    async def create_notification(self, request: CreateNotificationRequest) -> NotificationResponse:
        """Create a new notification"""
        notification_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        notification = NotificationResponse(
            id=notification_id,
            title=request.title,
            message=request.message,
            type=request.type,
            priority=request.priority,
            channels=request.channels,
            user_id=request.user_id,
            tenant_id=request.tenant_id,
            metadata=request.metadata or {},
            created_at=now,
            expires_at=request.expires_at,
            read=False
        )
        
        # Store notification in Redis
        notification_data = notification.dict()
        notification_data['created_at'] = now.isoformat()
        if notification.expires_at:
            notification_data['expires_at'] = notification.expires_at.isoformat()
        else:
            notification_data['expires_at'] = ''
        
        # Convert lists to JSON strings for Redis storage
        notification_data['channels'] = json.dumps(notification_data['channels'])
        notification_data['tags'] = json.dumps(notification_data.get('tags', []))
        notification_data['metadata'] = json.dumps(notification_data.get('metadata', {}))
        
        # Convert None values to empty strings and booleans to strings
        for key, value in notification_data.items():
            if value is None:
                notification_data[key] = ''
            elif isinstance(value, bool):
                notification_data[key] = str(value).lower()
        
        await self.redis.hset(
            f"{self.notification_key}:{notification_id}",
            mapping=notification_data
        )
        
        # Add to user notifications if user_id provided
        if request.user_id:
            await self.redis.lpush(f"{self.user_notifications_key}:{request.user_id}", notification_id)
            await self.redis.incr(f"{self.unread_count_key}:{request.user_id}")
        
        # Add to tenant notifications if tenant_id provided
        if request.tenant_id:
            await self.redis.lpush(f"{self.user_notifications_key}:tenant:{request.tenant_id}", notification_id)
        
        # Send to channels
        await self._send_to_channels(notification)
        
        logger.info("Notification created", notification_id=notification_id, type=request.type)
        return notification
    
    async def get_notifications(self, user_id: str, filters: NotificationFilter) -> List[NotificationResponse]:
        """Get notifications for a user with filters"""
        notifications = []
        
        # Get notification IDs for user
        notification_ids = await self.redis.lrange(
            f"{self.user_notifications_key}:{user_id}",
            filters.offset,
            filters.offset + filters.limit - 1
        )
        
        for notification_id in notification_ids:
            notification_data = await self.redis.hgetall(f"{self.notification_key}:{notification_id}")
            if not notification_data:
                continue
            
            # Apply filters
            if filters.type and notification_data.get('type') != filters.type.value:
                continue
            if filters.priority and notification_data.get('priority') != filters.priority.value:
                continue
            if filters.read is not None:
                is_read = notification_data.get('read', 'False').lower() == 'true'
                if is_read != filters.read:
                    continue
            
            # Check expiration
            if notification_data.get('expires_at'):
                expires_at = datetime.fromisoformat(notification_data['expires_at'])
                if datetime.utcnow() > expires_at:
                    continue
            
            notification = NotificationResponse(
                id=notification_data['id'],
                title=notification_data['title'],
                message=notification_data['message'],
                type=NotificationType(notification_data['type']),
                priority=NotificationPriority(notification_data['priority']),
                channels=json.loads(notification_data['channels']),
                user_id=notification_data.get('user_id'),
                tenant_id=notification_data.get('tenant_id'),
                metadata=json.loads(notification_data.get('metadata', '{}')),
                created_at=datetime.fromisoformat(notification_data['created_at']),
                expires_at=datetime.fromisoformat(notification_data['expires_at']) if notification_data.get('expires_at') else None,
                read=notification_data.get('read', 'False').lower() == 'true',
                read_at=datetime.fromisoformat(notification_data['read_at']) if notification_data.get('read_at') else None
            )
            notifications.append(notification)
        
        return notifications
    
    async def mark_as_read(self, user_id: str, notification_id: str) -> bool:
        """Mark a notification as read"""
        # Check if notification exists and belongs to user
        notification_data = await self.redis.hgetall(f"{self.notification_key}:{notification_id}")
        if not notification_data or notification_data.get('user_id') != user_id:
            return False
        
        # Update notification
        now = datetime.utcnow()
        await self.redis.hset(
            f"{self.notification_key}:{notification_id}",
            mapping={
                'read': 'true',
                'read_at': now.isoformat()
            }
        )
        
        # Decrement unread count
        await self.redis.decr(f"{self.unread_count_key}:{user_id}")
        
        logger.info("Notification marked as read", notification_id=notification_id, user_id=user_id)
        return True
    
    async def mark_all_as_read(self, user_id: str) -> int:
        """Mark all notifications as read for a user"""
        notification_ids = await self.redis.lrange(f"{self.user_notifications_key}:{user_id}", 0, -1)
        count = 0
        
        for notification_id in notification_ids:
            notification_data = await self.redis.hgetall(f"{self.notification_key}:{notification_id}")
            if notification_data and notification_data.get('read', 'False').lower() == 'false':
                now = datetime.utcnow()
                await self.redis.hset(
                    f"{self.notification_key}:{notification_id}",
                    mapping={
                        'read': 'true',
                        'read_at': now.isoformat()
                    }
                )
                count += 1
        
        # Reset unread count
        await self.redis.set(f"{self.unread_count_key}:{user_id}", 0)
        
        logger.info("All notifications marked as read", user_id=user_id, count=count)
        return count
    
    async def get_unread_count(self, user_id: str) -> int:
        """Get unread notification count for a user"""
        count = await self.redis.get(f"{self.unread_count_key}:{user_id}")
        return int(count) if count else 0
    
    async def delete_notification(self, user_id: str, notification_id: str) -> bool:
        """Delete a notification"""
        # Check if notification exists and belongs to user
        notification_data = await self.redis.hgetall(f"{self.notification_key}:{notification_id}")
        if not notification_data or notification_data.get('user_id') != user_id:
            return False
        
        # Delete notification
        await self.redis.delete(f"{self.notification_key}:{notification_id}")
        
        # Remove from user notifications list
        await self.redis.lrem(f"{self.user_notifications_key}:{user_id}", 1, notification_id)
        
        # Decrement unread count if not read
        if notification_data.get('read', 'False').lower() == 'false':
            await self.redis.decr(f"{self.unread_count_key}:{user_id}")
        
        logger.info("Notification deleted", notification_id=notification_id, user_id=user_id)
        return True
    
    async def _send_to_channels(self, notification: NotificationResponse):
        """Send notification to configured channels"""
        for channel in notification.channels:
            try:
                if channel == NotificationChannel.EMAIL:
                    await self._send_email(notification)
                elif channel == NotificationChannel.SMS:
                    await self._send_sms(notification)
                elif channel == NotificationChannel.SLACK:
                    await self._send_slack(notification)
                elif channel == NotificationChannel.WEBHOOK:
                    await self._send_webhook(notification)
            except Exception as e:
                logger.error("Failed to send notification to channel", 
                           channel=channel, error=str(e))
    
    async def _send_email(self, notification: NotificationResponse):
        """Send email notification (placeholder)"""
        # TODO: Implement email sending
        logger.info("Email notification sent", notification_id=notification.id)
    
    async def _send_sms(self, notification: NotificationResponse):
        """Send SMS notification (placeholder)"""
        # TODO: Implement SMS sending
        logger.info("SMS notification sent", notification_id=notification.id)
    
    async def _send_slack(self, notification: NotificationResponse):
        """Send Slack notification (placeholder)"""
        # TODO: Implement Slack sending
        logger.info("Slack notification sent", notification_id=notification.id)
    
    async def _send_webhook(self, notification: NotificationResponse):
        """Send webhook notification (placeholder)"""
        # TODO: Implement webhook sending
        logger.info("Webhook notification sent", notification_id=notification.id)

# Initialize service
notification_service = NotificationService()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "notifications"}

@app.post("/notifications", response_model=NotificationResponse)
async def create_notification(
    request: CreateNotificationRequest,
    background_tasks: BackgroundTasks
):
    """Create a new notification"""
    try:
        notification = await notification_service.create_notification(request)
        return notification
    except Exception as e:
        logger.error("Failed to create notification", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create notification")

@app.get("/notifications", response_model=List[NotificationResponse])
async def get_notifications(
    user_id: str,
    type: Optional[NotificationType] = None,
    priority: Optional[NotificationPriority] = None,
    read: Optional[bool] = None,
    limit: int = 50,
    offset: int = 0
):
    """Get notifications for a user"""
    try:
        filters = NotificationFilter(
            user_id=user_id,
            type=type,
            priority=priority,
            read=read,
            limit=limit,
            offset=offset
        )
        notifications = await notification_service.get_notifications(user_id, filters)
        return notifications
    except Exception as e:
        logger.error("Failed to get notifications", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get notifications")

@app.put("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, user_id: str):
    """Mark a notification as read"""
    try:
        success = await notification_service.mark_as_read(user_id, notification_id)
        if not success:
            raise HTTPException(status_code=404, detail="Notification not found")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to mark notification as read", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to mark notification as read")

@app.put("/notifications/read-all")
async def mark_all_notifications_read(user_id: str):
    """Mark all notifications as read for a user"""
    try:
        count = await notification_service.mark_all_as_read(user_id)
        return {"success": True, "count": count}
    except Exception as e:
        logger.error("Failed to mark all notifications as read", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to mark all notifications as read")

@app.get("/notifications/unread-count")
async def get_unread_count(user_id: str):
    """Get unread notification count for a user"""
    try:
        count = await notification_service.get_unread_count(user_id)
        return {"unread_count": count}
    except Exception as e:
        logger.error("Failed to get unread count", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get unread count")

@app.delete("/notifications/{notification_id}")
async def delete_notification(notification_id: str, user_id: str):
    """Delete a notification"""
    try:
        success = await notification_service.delete_notification(user_id, notification_id)
        if not success:
            raise HTTPException(status_code=404, detail="Notification not found")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete notification", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete notification")

@app.post("/notifications/bulk")
async def create_bulk_notifications(
    requests: List[CreateNotificationRequest],
    background_tasks: BackgroundTasks
):
    """Create multiple notifications"""
    try:
        notifications = []
        for request in requests:
            notification = await notification_service.create_notification(request)
            notifications.append(notification)
        return {"notifications": notifications, "count": len(notifications)}
    except Exception as e:
        logger.error("Failed to create bulk notifications", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create bulk notifications")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8012)
