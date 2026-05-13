import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import logging

from config import config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GoogleDriveService:
    """Service class for Google Drive operations"""
    
    def __init__(self):
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Drive API using service account"""
        try:
            # Load credentials from service account file
            credentials = service_account.Credentials.from_service_account_file(
                str(config.SERVICE_ACCOUNT_FILE),
                scopes=['https://www.googleapis.com/auth/drive.readonly']
            )
            
            # Build the Drive service
            self.service = build('drive', 'v3', credentials=credentials)
            logger.info("✅ Google Drive authentication successful")
            
        except FileNotFoundError:
            logger.error(f"❌ Service account file not found: {config.SERVICE_ACCOUNT_FILE}")
            raise
        except Exception as e:
            logger.error(f"❌ Authentication failed: {str(e)}")
            raise
    
    def build_query(self, 
                    name_contains: Optional[str] = None,
                    mime_type: Optional[str] = None,
                    full_text: Optional[str] = None,
                    modified_after: Optional[str] = None,
                    modified_before: Optional[str] = None,
                    folder_id: Optional[str] = None,
                    trashed: bool = False) -> str:
        """Build a Google Drive query string"""
        
        query_parts = []
        
        # Add trashed filter
        query_parts.append(f"trashed = {'true' if trashed else 'false'}")
        
        # Add name contains filter
        if name_contains:
            # Split into words for better search
            words = name_contains.split()
            for word in words:
                query_parts.append(f"name contains '{word}'")
        
        # Add mime type filter
        if mime_type:
            query_parts.append(f"mimeType = '{mime_type}'")
        
        # Add full text search
        if full_text:
            query_parts.append(f"fullText contains '{full_text}'")
        
        # Add date filters
        if modified_after:
            query_parts.append(f"modifiedTime > '{modified_after}'")
        
        if modified_before:
            query_parts.append(f"modifiedTime < '{modified_before}'")
        
        # Add folder filter
        if folder_id:
            query_parts.append(f"'{folder_id}' in parents")
        elif config.DRIVE_FOLDER_ID:
            query_parts.append(f"'{config.DRIVE_FOLDER_ID}' in parents")
        
        return " and ".join(query_parts)
    
    def search_files(self, 
                     query: Optional[str] = None,
                     page_size: int = 10,
                     order_by: str = "modifiedTime desc",
                     fields: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search for files in Google Drive"""
        
        try:
            if not fields:
                fields = "files(id,name,mimeType,webViewLink,webContentLink,thumbnailLink,size,createdTime,modifiedTime,description)"
            
            # Log the query
            logger.info(f"🔍 Searching with query: {query}")
            
            # Execute search
            results = self.service.files().list(
                q=query if query else "trashed = false",
                pageSize=page_size,
                orderBy=order_by,
                fields=fields,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute()
            
            files = results.get('files', [])
            logger.info(f"📁 Found {len(files)} files")
            
            return files
            
        except HttpError as error:
            logger.error(f"❌ Drive API error: {error}")
            return []
        except Exception as e:
            logger.error(f"❌ Search error: {str(e)}")
            return []
    
    def get_file_details(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific file"""
        try:
            file = self.service.files().get(
                fileId=file_id,
                fields="id,name,mimeType,webViewLink,webContentLink,thumbnailLink,size,createdTime,modifiedTime,description,parents"
            ).execute()
            return file
        except Exception as e:
            logger.error(f"❌ Error getting file details: {str(e)}")
            return None
    
    def format_file_size(self, size_bytes: str) -> str:
        """Convert file size from bytes to human-readable format"""
        if not size_bytes:
            return "Unknown"
        
        try:
            size = int(size_bytes)
            for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
                if size < 1024.0:
                    return f"{size:.2f} {unit}"
                size /= 1024.0
            return f"{size:.2f} PB"
        except (ValueError, TypeError):
            return "Unknown"
    
    def format_files_response(self, files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format file information for response"""
        formatted_files = []
        
        for file in files:
            formatted_file = {
                "id": file.get('id'),
                "name": file.get('name'),
                "mimeType": file.get('mimeType'),
                "webViewLink": file.get('webViewLink', f"https://drive.google.com/file/d/{file.get('id')}/view"),
                "webContentLink": file.get('webContentLink'),
                "thumbnailLink": file.get('thumbnailLink'),
                "size": self.format_file_size(file.get('size')),
                "createdTime": file.get('createdTime'),
                "modifiedTime": file.get('modifiedTime'),
                "description": file.get('description', '')
            }
            formatted_files.append(formatted_file)
        
        return formatted_files
    
    def parse_date_expression(self, date_text: str) -> str:
        """Convert natural language date expressions to ISO format"""
        now = datetime.now()
        date_text = date_text.lower().strip()
        
        # Today
        if 'today' in date_text or 'aaj' in date_text:
            return now.strftime('%Y-%m-%dT00:00:00')
        
        # Yesterday
        if 'yesterday' in date_text or 'kal' in date_text:
            yesterday = now - timedelta(days=1)
            return yesterday.strftime('%Y-%m-%dT00:00:00')
        
        # This week
        if 'this week' in date_text or 'is week' in date_text:
            start_of_week = now - timedelta(days=now.weekday())
            return start_of_week.strftime('%Y-%m-%dT00:00:00')
        
        # Last week
        if 'last week' in date_text or 'pichhle hafte' in date_text:
            start_of_last_week = now - timedelta(weeks=1, days=now.weekday())
            return start_of_last_week.strftime('%Y-%m-%dT00:00:00')
        
        # This month
        if 'this month' in date_text or 'is mahine' in date_text:
            return now.strftime('%Y-%m-01T00:00:00')
        
        # Last month
        if 'last month' in date_text or 'pichhle mahine' in date_text:
            last_month = now.replace(day=1) - timedelta(days=1)
            return last_month.strftime('%Y-%m-01T00:00:00')
        
        # X days ago
        for i in range(1, 31):
            if f"{i} days ago" in date_text or f"{i} din" in date_text:
                days_ago = now - timedelta(days=i)
                return days_ago.strftime('%Y-%m-%dT00:00:00')
        
        # X weeks ago
        for i in range(1, 5):
            if f"{i} weeks ago" in date_text or f"{i} hafte" in date_text:
                weeks_ago = now - timedelta(weeks=i)
                return weeks_ago.strftime('%Y-%m-%dT00:00:00')
        
        # X months ago
        for i in range(1, 13):
            if f"{i} months ago" in date_text or f"{i} mahine" in date_text:
                months_ago = now - timedelta(days=i * 30)
                return months_ago.strftime('%Y-%m-%dT00:00:00')
        
        return None

# Create a singleton instance
drive_service = GoogleDriveService()