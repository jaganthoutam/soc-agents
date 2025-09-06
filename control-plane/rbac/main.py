"""
Role-Based Access Control (RBAC) Service
Manages user roles, permissions, and access control
"""

from fastapi import FastAPI, HTTPException, Depends, Request
from pydantic import BaseModel
from typing import List, Dict, Any, Optional, Set
from datetime import datetime
import logging
import uuid
from enum import Enum
from shared.models import User, Role, Permission
from shared.config import get_settings

app = FastAPI(title="RBAC Service", version="1.0.0")
settings = get_settings()
logger = logging.getLogger(__name__)

class PermissionType(str, Enum):
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    EXECUTE = "execute"
    ADMIN = "admin"

class ResourceType(str, Enum):
    CASES = "cases"
    EVENTS = "events"
    USERS = "users"
    ROLES = "roles"
    COMPLIANCE = "compliance"
    ANALYTICS = "analytics"
    CONFIGURATION = "configuration"

class RBACService:
    def __init__(self):
        self.users = {}
        self.roles = {}
        self.permissions = {}
        self.user_roles = {}  # user_id -> set of role_ids
        self.role_permissions = {}  # role_id -> set of permission_ids
        
        # Initialize default roles and permissions
        self._initialize_default_permissions()
        self._initialize_default_roles()
    
    def _initialize_default_permissions(self):
        """Initialize default permissions"""
        default_permissions = [
            # Cases
            Permission(id="cases:read", name="Read Cases", resource=ResourceType.CASES, action=PermissionType.READ),
            Permission(id="cases:write", name="Write Cases", resource=ResourceType.CASES, action=PermissionType.WRITE),
            Permission(id="cases:delete", name="Delete Cases", resource=ResourceType.CASES, action=PermissionType.DELETE),
            
            # Events
            Permission(id="events:read", name="Read Events", resource=ResourceType.EVENTS, action=PermissionType.READ),
            Permission(id="events:write", name="Write Events", resource=ResourceType.EVENTS, action=PermissionType.WRITE),
            
            # Users
            Permission(id="users:read", name="Read Users", resource=ResourceType.USERS, action=PermissionType.READ),
            Permission(id="users:write", name="Write Users", resource=ResourceType.USERS, action=PermissionType.WRITE),
            Permission(id="users:delete", name="Delete Users", resource=ResourceType.USERS, action=PermissionType.DELETE),
            
            # Roles
            Permission(id="roles:read", name="Read Roles", resource=ResourceType.ROLES, action=PermissionType.READ),
            Permission(id="roles:write", name="Write Roles", resource=ResourceType.ROLES, action=PermissionType.WRITE),
            Permission(id="roles:delete", name="Delete Roles", resource=ResourceType.ROLES, action=PermissionType.DELETE),
            
            # Compliance
            Permission(id="compliance:read", name="Read Compliance", resource=ResourceType.COMPLIANCE, action=PermissionType.READ),
            Permission(id="compliance:write", name="Write Compliance", resource=ResourceType.COMPLIANCE, action=PermissionType.WRITE),
            Permission(id="compliance:admin", name="Admin Compliance", resource=ResourceType.COMPLIANCE, action=PermissionType.ADMIN),
            
            # Analytics
            Permission(id="analytics:read", name="Read Analytics", resource=ResourceType.ANALYTICS, action=PermissionType.READ),
            Permission(id="analytics:write", name="Write Analytics", resource=ResourceType.ANALYTICS, action=PermissionType.WRITE),
            
            # Configuration
            Permission(id="config:read", name="Read Configuration", resource=ResourceType.CONFIGURATION, action=PermissionType.READ),
            Permission(id="config:write", name="Write Configuration", resource=ResourceType.CONFIGURATION, action=PermissionType.WRITE),
            Permission(id="config:admin", name="Admin Configuration", resource=ResourceType.CONFIGURATION, action=PermissionType.ADMIN),
        ]
        
        for perm in default_permissions:
            self.permissions[perm.id] = perm
    
    def _initialize_default_roles(self):
        """Initialize default roles"""
        default_roles = [
            Role(
                id="admin",
                name="Administrator",
                description="Full system access",
                permissions=["config:admin", "users:write", "users:delete", "roles:write", "roles:delete"]
            ),
            Role(
                id="security_analyst",
                name="Security Analyst",
                description="Security operations and analysis",
                permissions=["cases:read", "cases:write", "events:read", "events:write", "analytics:read", "compliance:read"]
            ),
            Role(
                id="incident_responder",
                name="Incident Responder",
                description="Incident response and case management",
                permissions=["cases:read", "cases:write", "events:read", "analytics:read"]
            ),
            Role(
                id="compliance_officer",
                name="Compliance Officer",
                description="Compliance monitoring and reporting",
                permissions=["compliance:read", "compliance:write", "compliance:admin", "analytics:read"]
            ),
            Role(
                id="viewer",
                name="Viewer",
                description="Read-only access",
                permissions=["cases:read", "events:read", "analytics:read"]
            ),
            Role(
                id="auditor",
                name="Auditor",
                description="Audit and compliance review",
                permissions=["compliance:read", "analytics:read", "users:read", "roles:read"]
            )
        ]
        
        for role in default_roles:
            self.roles[role.id] = role
            self.role_permissions[role.id] = set(role.permissions)
    
    async def create_user(self, user_data: Dict[str, Any]) -> User:
        """Create a new user"""
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            username=user_data["username"],
            email=user_data["email"],
            full_name=user_data.get("full_name", ""),
            is_active=user_data.get("is_active", True),
            created_at=datetime.now()
        )
        
        self.users[user_id] = user
        self.user_roles[user_id] = set()
        
        # Assign default role if specified
        default_role = user_data.get("default_role", "viewer")
        if default_role in self.roles:
            await self.assign_role_to_user(user_id, default_role)
        
        logger.info(f"Created user: {user.username} with ID: {user_id}")
        return user
    
    async def assign_role_to_user(self, user_id: str, role_id: str) -> bool:
        """Assign a role to a user"""
        if user_id not in self.users:
            raise HTTPException(status_code=404, detail="User not found")
        if role_id not in self.roles:
            raise HTTPException(status_code=404, detail="Role not found")
        
        self.user_roles[user_id].add(role_id)
        logger.info(f"Assigned role {role_id} to user {user_id}")
        return True
    
    async def remove_role_from_user(self, user_id: str, role_id: str) -> bool:
        """Remove a role from a user"""
        if user_id not in self.users:
            raise HTTPException(status_code=404, detail="User not found")
        
        self.user_roles[user_id].discard(role_id)
        logger.info(f"Removed role {role_id} from user {user_id}")
        return True
    
    async def get_user_permissions(self, user_id: str) -> Set[str]:
        """Get all permissions for a user"""
        if user_id not in self.users:
            return set()
        
        permissions = set()
        for role_id in self.user_roles.get(user_id, set()):
            role_perms = self.role_permissions.get(role_id, set())
            permissions.update(role_perms)
        
        return permissions
    
    async def check_permission(
        self,
        user_id: str,
        resource: ResourceType,
        action: PermissionType
    ) -> bool:
        """Check if user has permission for resource and action"""
        user_permissions = await self.get_user_permissions(user_id)
        required_permission = f"{resource.value}:{action.value}"
        
        # Check for exact permission
        if required_permission in user_permissions:
            return True
        
        # Check for admin permission on the resource
        admin_permission = f"{resource.value}:admin"
        if admin_permission in user_permissions:
            return True
        
        # Check for global admin permission
        if "config:admin" in user_permissions:
            return True
        
        return False
    
    async def create_role(self, role_data: Dict[str, Any]) -> Role:
        """Create a new role"""
        role_id = str(uuid.uuid4())
        role = Role(
            id=role_id,
            name=role_data["name"],
            description=role_data.get("description", ""),
            permissions=role_data.get("permissions", [])
        )
        
        self.roles[role_id] = role
        self.role_permissions[role_id] = set(role.permissions)
        
        logger.info(f"Created role: {role.name} with ID: {role_id}")
        return role
    
    async def update_role(self, role_id: str, role_data: Dict[str, Any]) -> Role:
        """Update an existing role"""
        if role_id not in self.roles:
            raise HTTPException(status_code=404, detail="Role not found")
        
        role = self.roles[role_id]
        role.name = role_data.get("name", role.name)
        role.description = role_data.get("description", role.description)
        
        if "permissions" in role_data:
            role.permissions = role_data["permissions"]
            self.role_permissions[role_id] = set(role.permissions)
        
        logger.info(f"Updated role: {role.name}")
        return role
    
    async def delete_role(self, role_id: str) -> bool:
        """Delete a role"""
        if role_id not in self.roles:
            raise HTTPException(status_code=404, detail="Role not found")
        
        # Check if role is assigned to any users
        users_with_role = [uid for uid, roles in self.user_roles.items() if role_id in roles]
        if users_with_role:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot delete role. It is assigned to {len(users_with_role)} users"
            )
        
        del self.roles[role_id]
        del self.role_permissions[role_id]
        
        logger.info(f"Deleted role: {role_id}")
        return True
    
    async def get_users_with_role(self, role_id: str) -> List[User]:
        """Get all users with a specific role"""
        if role_id not in self.roles:
            raise HTTPException(status_code=404, detail="Role not found")
        
        user_ids = [uid for uid, roles in self.user_roles.items() if role_id in roles]
        return [self.users[uid] for uid in user_ids if uid in self.users]

# Global service instance
rbac_service = RBACService()

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "rbac"}

@app.post("/users")
async def create_user(user_data: Dict[str, Any]):
    """Create a new user"""
    try:
        user = await rbac_service.create_user(user_data)
        return {"user": user, "status": "created"}
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/users/{user_id}")
async def get_user(user_id: str):
    """Get user by ID"""
    try:
        if user_id not in rbac_service.users:
            raise HTTPException(status_code=404, detail="User not found")
        
        user = rbac_service.users[user_id]
        user_roles = list(rbac_service.user_roles.get(user_id, set()))
        permissions = list(await rbac_service.get_user_permissions(user_id))
        
        return {
            "user": user,
            "roles": user_roles,
            "permissions": permissions
        }
    except Exception as e:
        logger.error(f"Error getting user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/users/{user_id}/roles/{role_id}")
async def assign_role(user_id: str, role_id: str):
    """Assign role to user"""
    try:
        success = await rbac_service.assign_role_to_user(user_id, role_id)
        return {"status": "assigned" if success else "failed"}
    except Exception as e:
        logger.error(f"Error assigning role: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/users/{user_id}/roles/{role_id}")
async def remove_role(user_id: str, role_id: str):
    """Remove role from user"""
    try:
        success = await rbac_service.remove_role_from_user(user_id, role_id)
        return {"status": "removed" if success else "failed"}
    except Exception as e:
        logger.error(f"Error removing role: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/users/{user_id}/permissions")
async def get_user_permissions(user_id: str):
    """Get user permissions"""
    try:
        permissions = await rbac_service.get_user_permissions(user_id)
        return {"permissions": list(permissions)}
    except Exception as e:
        logger.error(f"Error getting user permissions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/permissions/check")
async def check_permission(
    user_id: str,
    resource: ResourceType,
    action: PermissionType
):
    """Check if user has permission"""
    try:
        has_permission = await rbac_service.check_permission(user_id, resource, action)
        return {
            "user_id": user_id,
            "resource": resource.value,
            "action": action.value,
            "has_permission": has_permission
        }
    except Exception as e:
        logger.error(f"Error checking permission: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/roles")
async def create_role(role_data: Dict[str, Any]):
    """Create a new role"""
    try:
        role = await rbac_service.create_role(role_data)
        return {"role": role, "status": "created"}
    except Exception as e:
        logger.error(f"Error creating role: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/roles")
async def get_roles():
    """Get all roles"""
    try:
        roles = list(rbac_service.roles.values())
        return {"roles": roles, "count": len(roles)}
    except Exception as e:
        logger.error(f"Error getting roles: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/roles/{role_id}")
async def get_role(role_id: str):
    """Get role by ID"""
    try:
        if role_id not in rbac_service.roles:
            raise HTTPException(status_code=404, detail="Role not found")
        
        role = rbac_service.roles[role_id]
        permissions = list(rbac_service.role_permissions.get(role_id, set()))
        users = await rbac_service.get_users_with_role(role_id)
        
        return {
            "role": role,
            "permissions": permissions,
            "users": users
        }
    except Exception as e:
        logger.error(f"Error getting role: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/roles/{role_id}")
async def update_role(role_id: str, role_data: Dict[str, Any]):
    """Update role"""
    try:
        role = await rbac_service.update_role(role_id, role_data)
        return {"role": role, "status": "updated"}
    except Exception as e:
        logger.error(f"Error updating role: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/roles/{role_id}")
async def delete_role(role_id: str):
    """Delete role"""
    try:
        success = await rbac_service.delete_role(role_id)
        return {"status": "deleted" if success else "failed"}
    except Exception as e:
        logger.error(f"Error deleting role: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/permissions")
async def get_permissions():
    """Get all permissions"""
    try:
        permissions = list(rbac_service.permissions.values())
        return {"permissions": permissions, "count": len(permissions)}
    except Exception as e:
        logger.error(f"Error getting permissions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
