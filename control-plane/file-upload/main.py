import asyncio
import os
import uuid
import hashlib
import mimetypes
from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from enum import Enum
import structlog
from shared.config import get_settings
import redis
import json
import aiofiles
from pathlib import Path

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
    title="File Upload Service",
    description="File upload and management service for SOCs Agent platform",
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

# File storage configuration
UPLOAD_DIR = Path("/app/uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Maximum file size (100MB)
MAX_FILE_SIZE = 100 * 1024 * 1024

# Allowed file types
ALLOWED_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.txt', '.csv', '.xlsx', '.xls',
    '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff',
    '.zip', '.rar', '.7z', '.tar', '.gz',
    '.log', '.json', '.xml', '.yaml', '.yml'
}

class FileType(str, Enum):
    EVIDENCE = "evidence"
    DOCUMENT = "document"
    LOG = "log"
    REPORT = "report"
    ATTACHMENT = "attachment"

class FileStatus(str, Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"
    QUARANTINED = "quarantined"

class FileMetadata(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: FileType
    mime_type: str
    size: int
    checksum: str
    user_id: str
    tenant_id: Optional[str] = None
    case_id: Optional[str] = None
    status: FileStatus = FileStatus.UPLOADING
    created_at: datetime
    updated_at: datetime
    tags: List[str] = []
    metadata: Dict[str, Any] = {}

class FileUploadResponse(BaseModel):
    file_id: str
    filename: str
    size: int
    status: FileStatus
    upload_url: Optional[str] = None

class FileListResponse(BaseModel):
    files: List[FileMetadata]
    total: int
    page: int
    page_size: int

class FileUploadService:
    def __init__(self):
        self.redis = redis_client
        self.upload_dir = UPLOAD_DIR
        self.file_metadata_key = "file_metadata"
        self.user_files_key = "user_files"
    
    async def upload_file(
        self,
        file: UploadFile,
        user_id: str,
        file_type: FileType,
        tenant_id: Optional[str] = None,
        case_id: Optional[str] = None,
        tags: List[str] = None,
        metadata: Dict[str, Any] = None
    ) -> FileUploadResponse:
        """Upload a file and store metadata"""
        try:
            # Validate file
            if not file.filename:
                raise HTTPException(status_code=400, detail="No filename provided")
            
            # Check file extension
            file_ext = Path(file.filename).suffix.lower()
            if file_ext not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400, 
                    detail=f"File type {file_ext} not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
                )
            
            # Generate unique filename
            file_id = str(uuid.uuid4())
            safe_filename = f"{file_id}{file_ext}"
            file_path = self.upload_dir / safe_filename
            
            # Read file content
            content = await file.read()
            
            # Check file size
            if len(content) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
                )
            
            # Calculate checksum
            checksum = hashlib.sha256(content).hexdigest()
            
            # Check for duplicate files
            existing_file = await self._find_file_by_checksum(checksum)
            if existing_file:
                logger.info("Duplicate file detected", checksum=checksum, existing_file=existing_file['id'])
                return FileUploadResponse(
                    file_id=existing_file['id'],
                    filename=existing_file['filename'],
                    size=existing_file['size'],
                    status=FileStatus.READY
                )
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(content)
            
            # Get MIME type
            mime_type, _ = mimetypes.guess_type(file.filename)
            if not mime_type:
                mime_type = 'application/octet-stream'
            
            # Create file metadata
            now = datetime.utcnow()
            file_metadata = FileMetadata(
                id=file_id,
                filename=safe_filename,
                original_filename=file.filename,
                file_type=file_type,
                mime_type=mime_type,
                size=len(content),
                checksum=checksum,
                user_id=user_id,
                tenant_id=tenant_id,
                case_id=case_id,
                status=FileStatus.READY,
                created_at=now,
                updated_at=now,
                tags=tags or [],
                metadata=metadata or {}
            )
            
            # Store metadata in Redis
            await self._store_file_metadata(file_metadata)
            
            # Add to user files
            await self.redis.lpush(f"{self.user_files_key}:{user_id}", file_id)
            
            logger.info("File uploaded successfully", 
                       file_id=file_id, 
                       filename=file.filename, 
                       size=len(content))
            
            return FileUploadResponse(
                file_id=file_id,
                filename=file.filename,
                size=len(content),
                status=FileStatus.READY
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Failed to upload file", error=str(e))
            raise HTTPException(status_code=500, detail="Failed to upload file")
    
    async def get_file(self, file_id: str, user_id: str) -> FileResponse:
        """Get file by ID"""
        try:
            # Get file metadata
            file_metadata = await self._get_file_metadata(file_id)
            if not file_metadata:
                raise HTTPException(status_code=404, detail="File not found")
            
            # Check permissions
            if file_metadata['user_id'] != user_id:
                raise HTTPException(status_code=403, detail="Access denied")
            
            # Check file status
            if file_metadata['status'] != FileStatus.READY:
                raise HTTPException(status_code=400, detail="File not ready")
            
            # Get file path
            file_path = self.upload_dir / file_metadata['filename']
            if not file_path.exists():
                raise HTTPException(status_code=404, detail="File not found on disk")
            
            # Return file
            return FileResponse(
                path=str(file_path),
                filename=file_metadata['original_filename'],
                media_type=file_metadata['mime_type']
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Failed to get file", error=str(e))
            raise HTTPException(status_code=500, detail="Failed to get file")
    
    async def list_files(
        self,
        user_id: str,
        file_type: Optional[FileType] = None,
        case_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
        page: int = 1,
        page_size: int = 20
    ) -> FileListResponse:
        """List files for a user with filters"""
        try:
            # Get user file IDs
            file_ids = await self.redis.lrange(f"{self.user_files_key}:{user_id}", 0, -1)
            
            files = []
            for file_id in file_ids:
                file_metadata = await self._get_file_metadata(file_id)
                if not file_metadata:
                    continue
                
                # Apply filters
                if file_type and file_metadata['file_type'] != file_type.value:
                    continue
                if case_id and file_metadata.get('case_id') != case_id:
                    continue
                if tags:
                    file_tags = file_metadata.get('tags', [])
                    if not any(tag in file_tags for tag in tags):
                        continue
                
                files.append(FileMetadata(**file_metadata))
            
            # Sort by created_at descending
            files.sort(key=lambda x: x.created_at, reverse=True)
            
            # Pagination
            total = len(files)
            start = (page - 1) * page_size
            end = start + page_size
            files = files[start:end]
            
            return FileListResponse(
                files=files,
                total=total,
                page=page,
                page_size=page_size
            )
            
        except Exception as e:
            logger.error("Failed to list files", error=str(e))
            raise HTTPException(status_code=500, detail="Failed to list files")
    
    async def delete_file(self, file_id: str, user_id: str) -> bool:
        """Delete a file"""
        try:
            # Get file metadata
            file_metadata = await self._get_file_metadata(file_id)
            if not file_metadata:
                raise HTTPException(status_code=404, detail="File not found")
            
            # Check permissions
            if file_metadata['user_id'] != user_id:
                raise HTTPException(status_code=403, detail="Access denied")
            
            # Delete file from disk
            file_path = self.upload_dir / file_metadata['filename']
            if file_path.exists():
                file_path.unlink()
            
            # Remove from Redis
            await self.redis.delete(f"{self.file_metadata_key}:{file_id}")
            await self.redis.lrem(f"{self.user_files_key}:{user_id}", 1, file_id)
            
            logger.info("File deleted", file_id=file_id, user_id=user_id)
            return True
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Failed to delete file", error=str(e))
            raise HTTPException(status_code=500, detail="Failed to delete file")
    
    async def update_file_metadata(
        self,
        file_id: str,
        user_id: str,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> FileMetadata:
        """Update file metadata"""
        try:
            # Get file metadata
            file_metadata = await self._get_file_metadata(file_id)
            if not file_metadata:
                raise HTTPException(status_code=404, detail="File not found")
            
            # Check permissions
            if file_metadata['user_id'] != user_id:
                raise HTTPException(status_code=403, detail="Access denied")
            
            # Update metadata
            if tags is not None:
                file_metadata['tags'] = tags
            if metadata is not None:
                file_metadata['metadata'].update(metadata)
            
            file_metadata['updated_at'] = datetime.utcnow().isoformat()
            
            # Store updated metadata
            await self._store_file_metadata(FileMetadata(**file_metadata))
            
            logger.info("File metadata updated", file_id=file_id, user_id=user_id)
            return FileMetadata(**file_metadata)
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Failed to update file metadata", error=str(e))
            raise HTTPException(status_code=500, detail="Failed to update file metadata")
    
    async def _store_file_metadata(self, file_metadata: FileMetadata):
        """Store file metadata in Redis"""
        metadata_dict = file_metadata.dict()
        metadata_dict['created_at'] = file_metadata.created_at.isoformat()
        metadata_dict['updated_at'] = file_metadata.updated_at.isoformat()
        
        await self.redis.hset(
            f"{self.file_metadata_key}:{file_metadata.id}",
            mapping=metadata_dict
        )
    
    async def _get_file_metadata(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get file metadata from Redis"""
        metadata = await self.redis.hgetall(f"{self.file_metadata_key}:{file_id}")
        if not metadata:
            return None
        
        # Convert string values back to appropriate types
        if metadata.get('created_at'):
            metadata['created_at'] = datetime.fromisoformat(metadata['created_at'])
        if metadata.get('updated_at'):
            metadata['updated_at'] = datetime.fromisoformat(metadata['updated_at'])
        if metadata.get('tags'):
            metadata['tags'] = json.loads(metadata['tags'])
        if metadata.get('metadata'):
            metadata['metadata'] = json.loads(metadata['metadata'])
        
        return metadata
    
    async def _find_file_by_checksum(self, checksum: str) -> Optional[Dict[str, Any]]:
        """Find file by checksum"""
        # This is a simplified implementation
        # In production, you might want to use a more efficient search method
        pattern = f"{self.file_metadata_key}:*"
        keys = await self.redis.keys(pattern)
        
        for key in keys:
            metadata = await self.redis.hgetall(key)
            if metadata.get('checksum') == checksum:
                return metadata
        
        return None

# Initialize service
file_service = FileUploadService()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "file-upload"}

@app.post("/files/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    file_type: FileType = Form(...),
    user_id: str = Form(...),
    tenant_id: Optional[str] = Form(None),
    case_id: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    metadata: Optional[str] = Form(None)
):
    """Upload a file"""
    try:
        # Parse tags and metadata
        tags_list = json.loads(tags) if tags else None
        metadata_dict = json.loads(metadata) if metadata else None
        
        result = await file_service.upload_file(
            file=file,
            user_id=user_id,
            file_type=file_type,
            tenant_id=tenant_id,
            case_id=case_id,
            tags=tags_list,
            metadata=metadata_dict
        )
        
        return result
    except Exception as e:
        logger.error("Failed to upload file", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to upload file")

@app.get("/files/{file_id}")
async def get_file(file_id: str, user_id: str):
    """Get a file by ID"""
    return await file_service.get_file(file_id, user_id)

@app.get("/files", response_model=FileListResponse)
async def list_files(
    user_id: str,
    file_type: Optional[FileType] = None,
    case_id: Optional[str] = None,
    tags: Optional[str] = None,
    page: int = 1,
    page_size: int = 20
):
    """List files for a user"""
    try:
        tags_list = json.loads(tags) if tags else None
        
        result = await file_service.list_files(
            user_id=user_id,
            file_type=file_type,
            case_id=case_id,
            tags=tags_list,
            page=page,
            page_size=page_size
        )
        
        return result
    except Exception as e:
        logger.error("Failed to list files", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to list files")

@app.delete("/files/{file_id}")
async def delete_file(file_id: str, user_id: str):
    """Delete a file"""
    try:
        success = await file_service.delete_file(file_id, user_id)
        return {"success": success}
    except Exception as e:
        logger.error("Failed to delete file", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete file")

@app.put("/files/{file_id}/metadata", response_model=FileMetadata)
async def update_file_metadata(
    file_id: str,
    user_id: str,
    tags: Optional[str] = None,
    metadata: Optional[str] = None
):
    """Update file metadata"""
    try:
        tags_list = json.loads(tags) if tags else None
        metadata_dict = json.loads(metadata) if metadata else None
        
        result = await file_service.update_file_metadata(
            file_id=file_id,
            user_id=user_id,
            tags=tags_list,
            metadata=metadata_dict
        )
        
        return result
    except Exception as e:
        logger.error("Failed to update file metadata", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update file metadata")

@app.get("/files/{file_id}/metadata", response_model=FileMetadata)
async def get_file_metadata(file_id: str, user_id: str):
    """Get file metadata"""
    try:
        metadata = await file_service._get_file_metadata(file_id)
        if not metadata:
            raise HTTPException(status_code=404, detail="File not found")
        
        if metadata['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        return FileMetadata(**metadata)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get file metadata", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get file metadata")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8014)
