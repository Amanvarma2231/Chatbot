from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class FileType(str, Enum):
    PDF = "pdf"
    DOCUMENT = "document"
    SPREADSHEET = "spreadsheet"
    PRESENTATION = "presentation"
    IMAGE = "image"
    FOLDER = "folder"
    VIDEO = "video"
    AUDIO = "audio"
    OTHER = "other"

class ChatRequest(BaseModel):
    message: str = Field(..., description="User's natural language query")
    session_id: Optional[str] = Field(None, description="Session ID for conversation history")
    max_results: Optional[int] = Field(10, description="Maximum number of results")

class DriveFile(BaseModel):
    id: str
    name: str
    mimeType: str
    webViewLink: Optional[str] = None
    webContentLink: Optional[str] = None
    thumbnailLink: Optional[str] = None
    size: Optional[str] = None
    createdTime: Optional[str] = None
    modifiedTime: Optional[str] = None
    description: Optional[str] = None

class SearchResponse(BaseModel):
    success: bool
    message: str
    files: List[DriveFile] = []
    query_used: Optional[str] = None
    total_results: int = 0
    execution_time: Optional[float] = None

class ChatResponse(BaseModel):
    response: str
    files: List[DriveFile] = []
    search_performed: bool = False
    confidence_score: float = 0.0
    suggestions: List[str] = []