import streamlit as st
import requests
import json
from datetime import datetime

# Page config
st.set_page_config(page_title="Log Analyzer Chatbot", page_icon="🔍", layout="wide")

# TitleA
st.title("🔍 Log Analyzer Chatbot")

# Backend URL
BACKEND_URL = "http://localhost:8443"

# Initialize session state for chat sessions
if "sessions" not in st.session_state:
    st.session_state.sessions = {
        "default": {
            "name": "Default Session",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "messages": []
        }
    }

if "current_session" not in st.session_state:
    st.session_state.current_session = "default"

# Get current session messages
if "messages" not in st.session_state:
    st.session_state.messages = st.session_state.sessions[st.session_state.current_session]["messages"]
else:
    # Sync messages with current session
    st.session_state.sessions[st.session_state.current_session]["messages"] = st.session_state.messages

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "sources" in message:
            with st.expander("📚 Sources"):
                for i, source in enumerate(message["sources"], 1):
                    st.markdown(f"""
                    **Source {i}:** `{source['file_name']}`  
                    Lines {source['start_line']}-{source['end_line']}  
                    Path: `{source['file_path']}`
                    """)

# Chat input
if prompt := st.chat_input("Ask a question about your logs..."):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Display assistant response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                # Call backend API
                response = requests.post(
                    f"{BACKEND_URL}/api/chat",
                    json={"query": prompt},
                    timeout=60
                )
                
                if response.status_code == 200:
                    data = response.json()
                    answer = data["answer"]
                    sources = data["sources"]
                    
                    # Display answer
                    st.markdown(answer)
                    
                    # Display sources
                    if sources:
                        with st.expander("📚 Sources"):
                            for i, source in enumerate(sources, 1):
                                st.markdown(f"""
                                **Source {i}:** `{source['file_name']}`  
                                Lines {source['start_line']}-{source['end_line']}  
                                Path: `{source['file_path']}`
                                """)
                    
                    # Add to chat history
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources
                    })
                else:
                    error_msg = f"Error: {response.status_code} - {response.text}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })
                    
            except requests.exceptions.ConnectionError:
                error_msg = "❌ Cannot connect to backend. Please ensure the backend is running at http://localhost:8000"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })
            except Exception as e:
                error_msg = f"❌ Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })

# Sidebar
with st.sidebar:
    st.header("About")
    st.markdown("""
    This is a RAG-powered log analysis chatbot.
    
    **Features:**
    - Semantic search across your logs
    - Context-aware answers
    - Source citations with line numbers
    
    **Backend:** FastAPI + Chroma + Ollama
    """)
    
    st.markdown("---")
    st.header("Chat Sessions")
    
    # Create new chat button
    if st.button("➕ Create New Chat", use_container_width=True):
        # Generate a unique session ID
        session_id = f"session_{len(st.session_state.sessions)}"
        session_name = f"Chat {len(st.session_state.sessions) + 1}"
        st.session_state.sessions[session_id] = {
            "name": session_name,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "messages": []
        }
        # Save current session messages
        st.session_state.sessions[st.session_state.current_session]["messages"] = st.session_state.messages
        # Switch to new session
        st.session_state.current_session = session_id
        st.session_state.messages = []
        st.rerun()
    
    # History sessions
    st.subheader("History")
    for session_id, session_data in st.session_state.sessions.items():
        col1, col2 = st.columns([4, 1])
        with col1:
            button_label = f"{'🔵 ' if session_id == st.session_state.current_session else '💬 '}{session_data['name']}"
            if st.button(button_label, key=f"switch_{session_id}", use_container_width=True):
                if session_id != st.session_state.current_session:
                    # Save current session messages
                    st.session_state.sessions[st.session_state.current_session]["messages"] = st.session_state.messages
                    # Switch to selected session
                    st.session_state.current_session = session_id
                    st.session_state.messages = st.session_state.sessions[session_id]["messages"]
                    st.rerun()
        with col2:
            # Delete session button (only if not current and not the last one)
            if len(st.session_state.sessions) > 1:
                if st.button("🗑️", key=f"delete_{session_id}"):
                    if session_id == st.session_state.current_session:
                        # Switch to another session before deleting
                        other_session = [sid for sid in st.session_state.sessions.keys() if sid != session_id][0]
                        st.session_state.current_session = other_session
                        st.session_state.messages = st.session_state.sessions[other_session]["messages"]
                    del st.session_state.sessions[session_id]
                    st.rerun()
