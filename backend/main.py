from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time
import logging
from typing import Optional

from models import ChatRequest, ChatResponse, SearchResponse
from agent import agent
from drive_service import drive_service
from config import config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="TailorTalk API",
    description="AI-powered Google Drive Search Assistant",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "TailorTalk API",
        "version": "1.0.0",
        "status": "active",
        "message": "AI-powered Google Drive Search Assistant"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.time()
    }

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Main chat endpoint for natural language queries
    
    Accepts user messages and returns search results with AI responses
    """
    try:
        logger.info(f"📨 Received query: {request.message}")
        
        # Process the query through AI agent
        result = agent.process_query(
            user_message=request.message,
            session_id=request.session_id
        )
        
        # Prepare response
        response = ChatResponse(
            response=result.get("response", ""),
            files=result.get("files", []),
            search_performed=result.get("search_performed", False),
            confidence_score=0.9,
            suggestions=result.get("suggestions", [])
        )
        
        logger.info(f"✅ Query processed: found {len(response.files)} files")
        return response
        
    except Exception as e:
        logger.error(f"❌ Error processing query: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search", response_model=SearchResponse)
async def search_endpoint(request: ChatRequest):
    """
    Direct search endpoint for quick file searches
    """
    try:
        # Process through agent
        result = agent.process_query(
            user_message=request.message,
            session_id=request.session_id
        )
        
        return SearchResponse(
            success=True,
            message="Search completed successfully",
            files=result.get("files", []),
            total_results=len(result.get("files", [])),
            execution_time=result.get("execution_time")
        )
        
    except Exception as e:
        logger.error(f"❌ Search error: {str(e)}")
        return SearchResponse(
            success=False,
            message=f"Search failed: {str(e)}",
            files=[]
        )

@app.get("/file/{file_id}")
async def get_file_details(file_id: str):
    """Get detailed information about a specific file"""
    try:
        file_details = drive_service.get_file_details(file_id)
        if file_details:
            return {
                "success": True,
                "file": file_details
            }
        else:
            raise HTTPException(status_code=404, detail="File not found")
            
    except Exception as e:
        logger.error(f"❌ Error getting file details: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/clear-session")
async def clear_session(session_id: Optional[str] = None):
    """Clear conversation session"""
    try:
        agent.clear_memory()
        return {
            "success": True,
            "message": "Session cleared successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_stats():
    """Get application statistics"""
    return {
        "drive_connected": drive_service.service is not None,
        "llm_configured": bool(config.GOOGLE_API_KEY or config.OPENAI_API_KEY or config.GROQ_API_KEY),
        "folder_configured": bool(config.DRIVE_FOLDER_ID)
    }

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("🚀 Starting TailorTalk API...")
    logger.info(f"📁 Google Drive: {'✅ Connected' if drive_service.service else '❌ Not Connected'}")
    logger.info(f"🤖 AI Agent: {'✅ Ready' if agent.llm else '❌ Not Ready'}")
    logger.info(f"🎯 Target Folder: {config.DRIVE_FOLDER_ID if config.DRIVE_FOLDER_ID else 'All Files'}")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("👋 Shutting down TailorTalk API...")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=config.DEBUG,
        log_level="info"
    )