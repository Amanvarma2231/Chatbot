from typing import List, Dict, Any, Optional, Type
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from langchain.callbacks.manager import AsyncCallbackManagerForToolRun, CallbackManagerForToolRun
import json
import logging

from drive_service import drive_service

logger = logging.getLogger(__name__)

class DriveSearchInput(BaseModel):
    query: str = Field(description="Google Drive API query string")
    max_results: int = Field(default=10, description="Maximum number of results to return")

class DriveSearchTool(BaseTool):
    """Tool for searching Google Drive files"""
    
    name: str = "search_google_drive"
    description: str = """
    Search for files in Google Drive using a query string.
    Input should be a valid Google Drive API query string.
    Example queries:
    - mimeType='application/pdf' and name contains 'report'
    - modifiedTime > '2024-01-01T00:00:00'
    - fullText contains 'machine learning'
    """
    args_schema: Type[BaseModel] = DriveSearchInput
    
    def _run(
        self, 
        query: str, 
        max_results: int = 10,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> str:
        """Execute the search"""
        try:
            # Search for files
            files = drive_service.search_files(
                query=query,
                page_size=max_results
            )
            
            # Format results
            formatted_files = drive_service.format_files_response(files)
            
            # Create response
            result = {
                "success": True,
                "total_files": len(formatted_files),
                "files": formatted_files,
                "query_used": query
            }
            
            return json.dumps(result, indent=2)
            
        except Exception as e:
            logger.error(f"Search tool error: {str(e)}")
            return json.dumps({
                "success": False,
                "error": str(e),
                "files": []
            })
    
    async def _arun(
        self,
        query: str,
        max_results: int = 10,
        run_manager: Optional[AsyncCallbackManagerForToolRun] = None
    ) -> str:
        """Async execution"""
        return self._run(query, max_results)

class FileDetailsInput(BaseModel):
    file_id: str = Field(description="Google Drive file ID")

class FileDetailsTool(BaseTool):
    """Tool for getting detailed file information"""
    
    name: str = "get_file_details"
    description: str = """
    Get detailed information about a specific file using its ID.
    Input should be a valid Google Drive file ID.
    """
    args_schema: Type[BaseModel] = FileDetailsInput
    
    def _run(
        self, 
        file_id: str,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> str:
        """Get file details"""
        try:
            file = drive_service.get_file_details(file_id)
            if file:
                return json.dumps(file, indent=2)
            else:
                return json.dumps({"error": "File not found"})
                
        except Exception as e:
            logger.error(f"File details tool error: {str(e)}")
            return json.dumps({"error": str(e)})
    
    async def _arun(
        self,
        file_id: str,
        run_manager: Optional[AsyncCallbackManagerForToolRun] = None
    ) -> str:
        """Async execution"""
        return self._run(file_id)

# Initialize tools
drive_search_tool = DriveSearchTool()
file_details_tool = FileDetailsTool()