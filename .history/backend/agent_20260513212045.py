import json
import time
from typing import List, Dict, Any, Optional
from datetime import datetime
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from langchain.schema import SystemMessage, HumanMessage, AIMessage
import logging

from config import config
from tools import drive_search_tool, file_details_tool
from prompts import SYSTEM_PROMPT, CONVERSATION_PROMPT
from drive_service import drive_service

logger = logging.getLogger(__name__)

class DriveAgent:
    """AI Agent for intelligent Google Drive search"""
    
    def __init__(self):
        self.llm = self._initialize_llm()
        self.tools = [drive_search_tool, file_details_tool]
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True
        )
        self.agent_executor = self._create_agent()
    
    def _initialize_llm(self):
        """Initialize the LLM based on available API keys"""
        
        # Try Gemini first (free)
        if config.GOOGLE_API_KEY:
            logger.info("Using Google Gemini")
            return ChatGoogleGenerativeAI(
                model="gemini-pro",
                google_api_key=config.GOOGLE_API_KEY,
                temperature=0.3,
                convert_system_message_to_human=True
            )
        
        # Try Groq
        elif config.GROQ_API_KEY:
            logger.info("Using Groq")
            return ChatGroq(
                model="llama3-8b-8192",
                api_key=config.GROQ_API_KEY,
                temperature=0.3
            )
        
        # Try OpenAI
        elif config.OPENAI_API_KEY:
            logger.info("Using OpenAI")
            return ChatOpenAI(
                model="gpt-4o-mini",
                api_key=config.OPENAI_API_KEY,
                temperature=0.3
            )
        
        else:
            raise ValueError("No LLM API key found. Please set GOOGLE_API_KEY, GROQ_API_KEY, or OPENAI_API_KEY")
    
    def _create_agent(self):
        """Create the LangChain agent"""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        agent = create_openai_tools_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.memory,
            verbose=config.DEBUG,
            handle_parsing_errors=True,
            max_iterations=3
        )
    
    def process_query(self, user_message: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Process a user query and return formatted response"""
        
        start_time = time.time()
        
        try:
            # Check if this is a conversational query (no search needed)
            if self._is_conversational(user_message):
                return self._handle_conversation(user_message)
            
            # Run the agent
            response = self.agent_executor.invoke({
                "input": user_message
            })
            
            # Parse the response
            output = response.get("output", "")
            
            # Try to extract structured data
            result = self._parse_agent_output(output, user_message)
            
            # Add execution time
            execution_time = time.time() - start_time
            result["execution_time"] = execution_time
            
            return result
            
        except Exception as e:
            logger.error(f"Agent error: {str(e)}")
            return {
                "response": "I encountered an error while searching. Please try rephrasing your query.",
                "files": [],
                "search_performed": False,
                "error": str(e),
                "execution_time": time.time() - start_time
            }
    
    def _is_conversational(self, message: str) -> bool:
        """Check if the message is conversational rather than a search request"""
        conversational_indicators = [
            "hello", "hi", "hey", "thanks", "thank you", "bye", "good morning",
            "good afternoon", "good evening", "how are you", "what can you do",
            "help", "who are you", "what is your name"
        ]
        
        message_lower = message.lower().strip()
        return any(indicator in message_lower for indicator in conversational_indicators)
    
    def _handle_conversation(self, message: str) -> Dict[str, Any]:
        """Handle conversational messages"""
        greetings = {
            "hello": "Hello! How can I help you find files in your Google Drive today?",
            "hi": "Hi there! What files are you looking for?",
            "hey": "Hey! Ready to help you search your Drive. What do you need?",
            "thanks": "You're welcome! Let me know if you need anything else.",
            "thank you": "Happy to help! Feel free to ask for more files anytime.",
            "bye": "Goodbye! Have a great day!",
            "good morning": "Good morning! Ready to search your Drive?",
            "good afternoon": "Good afternoon! What can I find for you?",
            "good evening": "Good evening! Need help finding something?",
            "how are you": "I'm doing great! Ready to help you search. What files do you need?",
            "what can you do": "I can help you search Google Drive using natural language! Try asking things like:\n- 'Find PDFs from last month'\n- 'Show me AI notes spreadsheet'\n- 'Search for images from October'",
            "who are you": "I'm TailorTalk, your AI-powered Google Drive search assistant!",
            "help": "I can search your Drive for files. Try:\n- 'Find financial reports PDF'\n- 'Show images from this week'\n- 'AI notes wali sheet kholo'"
        }
        
        message_lower = message.lower().strip()
        response_text = None
        
        for key, value in greetings.items():
            if key in message_lower:
                response_text = value
                break
        
        if not response_text:
            response_text = "I'm here to help you search Google Drive. What files are you looking for?"
        
        return {
            "response": response_text,
            "files": [],
            "search_performed": False,
            "execution_time": 0
        }
    
    def _parse_agent_output(self, output: str, user_query: str) -> Dict[str, Any]:
        """Parse the agent's output and extract files"""
        
        files = []
        response_text = output
        
        try:
            # Try to parse JSON from the output
            if isinstance(output, str):
                # Look for JSON in the output
                start_idx = output.find('{')
                end_idx = output.rfind('}') + 1
                
                if start_idx != -1 and end_idx > start_idx:
                    json_str = output[start_idx:end_idx]
                    data = json.loads(json_str)
                    
                    if "files" in data:
                        files = data["files"]
                        response_text = data.get("explanation", output)
        except:
            pass
        
        # If we have files, format a nice response
        if files:
            response_text = self._format_search_response(files, user_query)
        else:
            response_text = "I couldn't find any files matching your request. Try being more specific or check different keywords."
        
        return {
            "response": response_text,
            "files": files,
            "search_performed": True,
            "total_files": len(files)
        }
    
    def _format_search_response(self, files: List[Dict], query: str) -> str:
        """Format a nice response message"""
        if not files:
            return f"I searched for '{query}' but didn't find any matching files."
        
        response = f"📁 Found {len(files)} file(s):\n\n"
        
        for i, file in enumerate(files, 1):
            name = file.get('name', 'Unknown')
            file_type = self._get_file_type_emoji(file.get('mimeType', ''))
            modified = file.get('modifiedTime', '')
            if modified:
                modified = modified.split('T')[0]
            
            response += f"{i}. {file_type} **{name}**"
            if modified:
                response += f" - {modified}"
            response += "\n"
        
        response += "\nClick on the files below to open them! 👇"
        return response
    
    def _get_file_type_emoji(self, mime_type: str) -> str:
        """Get emoji for file type"""
        if 'pdf' in mime_type:
            return '📄'
        elif 'document' in mime_type:
            return '📝'
        elif 'spreadsheet' in mime_type:
            return '📊'
        elif 'presentation' in mime_type:
            return '📽️'
        elif 'image' in mime_type:
            return '🖼️'
        elif 'video' in mime_type:
            return '🎥'
        elif 'folder' in mime_type:
            return '📁'
        else:
            return '📎'
    
    def clear_memory(self):
        """Clear conversation memory"""
        self.memory.clear()

# Create singleton instance
agent = DriveAgent()