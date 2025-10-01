"""
Streamlit Frontend for FAQ Assistant.

Multi-page app with:
- User Q&A interface
- Admin panel for FAQ management
"""

import streamlit as st
import requests
from typing import Optional
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Page config
st.set_page_config(
    page_title="FAQ Assistant",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .confidence-high {
        color: #10b981;
        font-weight: bold;
    }
    .confidence-medium {
        color: #f59e0b;
        font-weight: bold;
    }
    .confidence-low {
        color: #ef4444;
        font-weight: bold;
    }
    .faq-match {
        background-color: #f3f4f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
        border-left: 4px solid #667eea;
    }
    .stButton>button {
        width: 100%;
    }
    </style>
""", unsafe_allow_html=True)


def check_backend_health() -> bool:
    """Check if backend is healthy."""
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


# Sidebar navigation
with st.sidebar:
    st.title("🧭 Navigation")
    
    page = st.radio(
        "Select Page",
        ["💬 Ask Questions", "⚙️ Admin Panel"],
        label_visibility="collapsed"
    )
    
    st.divider()
    
    # Backend status
    st.subheader("🔌 Backend Status")
    if check_backend_health():
        st.success("✅ Connected")
    else:
        st.error("❌ Disconnected")
        st.info("Start the backend with:\n```bash\ncd backend\npoetry run poe dev\n```")
    
    st.divider()
    
    st.caption("FAQ Assistant v0.1.0")


# Route to appropriate page
if page == "💬 Ask Questions":
    # Import and run user page
    from pages import user_page
    user_page.render()
elif page == "⚙️ Admin Panel":
    # Import and run admin page
    from pages import admin_page
    admin_page.render()