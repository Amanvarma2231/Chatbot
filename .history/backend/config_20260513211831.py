import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

class Config:
    # Project paths
    BASE_DIR = Path(__file__).resolve().parent.parent
    SERVICE_ACCOUNT_FILE = BASE_DIR / os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")
    
    # Google Drive
    DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
    
    # LLM Configuration
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    
    # Application
    APP_NAME = os.getenv("APP_NAME", "TailorTalk")
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    MAX_RESULTS = int(os.getenv("MAX_RESULTS", "10"))
    CACHE_ENABLED = os.getenv("CACHE_ENABLED", "True").lower() == "true"
    
    # MIME Types mapping
    MIME_TYPES = {
        "pdf": "application/pdf",
        "document": "application/vnd.google-apps.document",
        "spreadsheet": "application/vnd.google-apps.spreadsheet",
        "sheet": "application/vnd.google-apps.spreadsheet",
        "presentation": "application/vnd.google-apps.presentation",
        "image": "image/jpeg",
        "folder": "application/vnd.google-apps.folder",
        "video": "video/mp4",
        "audio": "audio/mpeg",
        "text": "text/plain",
        "csv": "text/csv",
        "json": "application/json",
    }
    
    # Common file extensions mapping
    FILE_EXTENSIONS = {
        "pdf": ".pdf",
        "word": ".docx",
        "excel": ".xlsx",
        "powerpoint": ".pptx",
        "image": ".jpg",
        "text": ".txt",
        "csv": ".csv",
        "json": ".json",
    }

config = Config()