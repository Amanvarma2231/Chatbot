import streamlit as st
import requests
import json
from datetime import datetime
from typing import List, Dict, Any
import time

# Page configuration
st.set_page_config(
    page_title="TailorTalk - AI Drive Search",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .file-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
        transition: transform 0.2s;
    }
    .file-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 15px rgba(0,0,0,0.15);
    }
    .file-icon {
        font-size: 2rem;
        margin-right: 1rem;
    }
    .file-name {
        font-weight: 600;
        color: #1f77b4;
        font-size: 1.1rem;
    }
    .file-meta {
        color: #666;
        font-size: 0.9rem;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    .user-message {
        background: #e3f2fd;
        margin-left: 20%;
    }
    .bot-message {
        background: #f5f5f5;
        margin-right: 20%;
    }
    .stButton button {
        background-color: #1f77b4;
        color: white;
        border-radius: 20px;
        padding: 0.5rem 2rem;
        font-weight: 600;
    }
    .suggestion-chip {
        background: #e8eaf6;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        margin: 0.25rem;
        cursor: pointer;
        display: inline-block;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "search_history" not in st.session_state:
    st.session_state.search_history = []

# API configuration
API_URL = "http://localhost:8000"

# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/clouds/200/search.png", width=100)
    st.title("TailorTalk")
    st.markdown("---")
    
    # Stats
    st.subheader("📊 Search Stats")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Searches", len(st.session_state.search_history))
    with col2:
        st.metric("Files Found", sum(h.get('total_files', 0) for h in st.session_state.search_history))
    
    st.markdown("---")
    
    # Quick actions
    st.subheader("⚡ Quick Actions")
    if st.button("🔄 Clear Chat"):
        st.session_state.messages = []
        st.rerun()
    
    if st.button("📋 Clear History"):
        st.session_state.search_history = []
        st.rerun()
    
    st.markdown("---")
    
    # Recent searches
    st.subheader("🕒 Recent Searches")
    for search in st.session_state.search_history[-5:]:
        st.text(f"🔍 {search.get('query', '')[:50]}...")
    
    st.markdown("---")
    
    # Help section
    with st.expander("💡 Help & Tips"):
        st.markdown("""
        **Try these queries:**
        - "Find PDFs from last month"
        - "Show me AI notes spreadsheet"
        - "Search for images from October"
        - "Financial reports this year"
        - "Resume files"
        - "Meeting notes from last week"
        
        **Tips:**
        - Be specific about file type
        - Mention date ranges
        - Use keywords from file names
        - Try Hinglish queries too!
        """)

# Main content
st.markdown('<div class="main-header">🔍 TailorTalk</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">AI-Powered Google Drive Search Assistant</div>', unsafe_allow_html=True)

# Suggested queries
suggestions = [
    "📄 Find PDFs from last month",
    "📊 Show me spreadsheets about AI",
    "🖼️ Images from October",
    "📝 Resume files",
    "📁 Meeting notes from this week",
    "🔍 Search for financial reports"
]

# Display suggestions as chips
cols = st.columns(3)
for i, suggestion in enumerate(suggestions):
    with cols[i % 3]:
        if st.button(suggestion, key=f"suggestion_{i}", use_container_width=True):
            # Add to chat
            st.session_state.messages.append({"role": "user", "content": suggestion})
            # Process query
            try:
                with st.spinner("🔍 Searching..."):
                    response = requests.post(
                        f"{API_URL}/chat",
                        json={"message": suggestion, "max_results": 10}
                    )
                    if response.status_code == 200:
                        data = response.json()
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": data.get("response", ""),
                            "files": data.get("files", [])
                        })
                        # Add to history
                        st.session_state.search_history.append({
                            "query": suggestion,
                            "total_files": len(data.get("files", [])),
                            "timestamp": datetime.now().isoformat()
                        })
            except Exception as e:
                st.error(f"Connection error: {str(e)}")
            st.rerun()

st.markdown("---")

# Display chat messages
for message in st.session_state.messages:
    if message["role"] == "user":
        st.markdown(f'<div class="chat-message user-message">👤 <strong>You:</strong> {message["content"]}</div>', 
                   unsafe_allow_html=True)
    else:
        with st.container():
            st.markdown(f'<div class="chat-message bot-message">🤖 <strong>TailorTalk:</strong> {message["content"]}</div>', 
                       unsafe_allow_html=True)
            
            # Display files if any
            if "files" in message and message["files"]:
                st.markdown("### 📁 Found Files")
                
                # Display files in a grid
                cols = st.columns(2)
                for i, file in enumerate(message["files"]):
                    with cols[i % 2]:
                        with st.container():
                            st.markdown(f"""
                            <div class="file-card">
                                <div style="display: flex; align-items: center;">
                                    <span class="file-icon">📄</span>
                                    <div>
                                        <div class="file-name">{file.get('name', 'Unknown')}</div>
                                        <div class="file-meta">
                                            📅 {file.get('modifiedTime', 'Unknown').split('T')[0] if file.get('modifiedTime') else 'Unknown'} 
                                            | 📦 {file.get('size', 'Unknown')}
                                        </div>
                                    </div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                if file.get('webViewLink'):
                                    st.markdown(f"[🔗 Open File]({file['webViewLink']})")
                            with col2:
                                if file.get('webContentLink'):
                                    st.markdown(f"[⬇️ Download]({file['webContentLink']})")

# Chat input
if prompt := st.chat_input("Ask me to find files in your Drive..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message immediately
    with st.chat_message("user"):
        st.write(prompt)
    
    # Process and display assistant response
    with st.chat_message("assistant"):
        with st.spinner("🤔 Thinking..."):
            try:
                # Call API
                response = requests.post(
                    f"{API_URL}/chat",
                    json={"message": prompt, "max_results": 10}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Display response
                    st.write(data.get("response", ""))
                    
                    # Display files
                    if data.get("files"):
                        st.markdown("### 📁 Found Files")
                        for file in data["files"]:
                            with st.container():
                                st.markdown(f"""
                                <div class="file-card">
                                    <div style="display: flex; align-items: center;">
                                        <span class="file-icon">📄</span>
                                        <div>
                                            <div class="file-name">{file.get('name', 'Unknown')}</div>
                                            <div class="file-meta">
                                                📅 {file.get('modifiedTime', 'Unknown').split('T')[0] if file.get('modifiedTime') else 'Unknown'} 
                                                | 📦 {file.get('size', 'Unknown')}
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)
                                
                                col1, col2 = st.columns(2)
                                with col1:
                                    if file.get('webViewLink'):
                                        st.markdown(f"[🔗 Open File]({file['webViewLink']})")
                                with col2:
                                    if file.get('webContentLink'):
                                        st.markdown(f"[⬇️ Download]({file['webContentLink']})")
                    
                    # Add to history
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": data.get("response", ""),
                        "files": data.get("files", [])
                    })
                    
                    st.session_state.search_history.append({
                        "query": prompt,
                        "total_files": len(data.get("files", [])),
                        "timestamp": datetime.now().isoformat()
                    })
                    
                else:
                    st.error("Failed to get response from server")
                    
            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to the backend server. Make sure it's running on http://localhost:8000")
            except Exception as e:
                st.error(f"Error: {str(e)}")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style="text-align: center; color: #666; padding: 1rem;">
        <p>TailorTalk - AI-Powered Google Drive Search Assistant</p>
        <p style="font-size: 0.8rem;">Made with ❤️ using FastAPI + LangChain + Streamlit</p>
    </div>
    """,
    unsafe_allow_html=True
)