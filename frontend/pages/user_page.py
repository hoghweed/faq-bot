"""
User-facing Q&A page.
"""

import streamlit as st
import requests
import os

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


def ask_question(question: str, category: str = None):
    """Send question to backend."""
    try:
        payload = {"question": question}
        if category and category != "All":
            payload["category"] = category.lower()
        
        response = requests.post(
            f"{BACKEND_URL}/ask",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Error: {response.status_code} - {response.text}")
            return None
            
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend. Make sure it's running.")
        return None
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
        return None


def render_confidence_badge(confidence: str):
    """Render confidence badge."""
    if confidence == "high":
        return '<span class="confidence-high">🟢 High Confidence</span>'
    elif confidence == "medium":
        return '<span class="confidence-medium">🟡 Medium Confidence</span>'
    else:
        return '<span class="confidence-low">🔴 Low Confidence</span>'


def render():
    """Render the user Q&A page."""
    
    # Header
    st.markdown('<h1 class="main-header">💬 FAQ Assistant</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p style="text-align: center; color: #6b7280; font-size: 1.2rem;">'
        'Ask me anything about your account, security, billing, or settings!'
        '</p>',
        unsafe_allow_html=True
    )
    
    st.divider()
    
    # Category filter
    col1, col2 = st.columns([3, 1])
    
    with col2:
        category = st.selectbox(
            "Filter by category",
            ["All", "Account", "Security", "Billing", "Settings", "Privacy", "Support", "Mobile"]
        )
    
    # Question input
    with col1:
        question = st.text_input(
            "❓ What's your question?",
            placeholder="e.g., How do I reset my password?",
            help="Type your question and press Enter"
        )
    
    # Example questions
    st.markdown("**💡 Try these examples:**")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔑 Reset password"):
            question = "How do I reset my password?"
    
    with col2:
        if st.button("👤 Change username"):
            question = "How can I update my username?"
    
    with col3:
        if st.button("🔒 Enable 2FA"):
            question = "How do I enable two-factor authentication?"
    
    # Process question
    if question:
        with st.spinner("🤔 Thinking..."):
            result = ask_question(question, category if category != "All" else None)
        
        if result:
            st.divider()
            
            # Display answer
            st.subheader("💡 Answer")
            
            # Confidence badge
            st.markdown(
                render_confidence_badge(result["confidence"]),
                unsafe_allow_html=True
            )
            
            # Answer text
            st.markdown(f"### {result['answer']}")
            
            # Strategy info
            strategy_emoji = {
                "faq_match": "📚",
                "llm_fallback": "🤖",
                "no_match": "❓"
            }
            st.caption(
                f"{strategy_emoji.get(result['strategy'], '❓')} "
                f"Strategy: {result['strategy'].replace('_', ' ').title()}"
            )
            
            # Show matching FAQs
            if result.get("matches"):
                with st.expander("🔍 View Matching FAQs", expanded=False):
                    for i, match in enumerate(result["matches"][:3], 1):
                        st.markdown(f"""
                        <div class="faq-match">
                            <strong>#{i} - {match['question']}</strong><br>
                            <small>Category: {match['category']} | 
                            Similarity: {match['similarity_score']:.2%} | 
                            Confidence: {match['confidence']}</small><br>
                            <p style="margin-top: 0.5rem;">{match['answer']}</p>
                        </div>
                        """, unsafe_allow_html=True)
            
            # Metadata
            with st.expander("📊 Technical Details", expanded=False):
                st.json(result.get("metadata", {}))
            
            # Feedback section
            st.divider()
            st.subheader("📝 Was this helpful?")
            col1, col2, col3 = st.columns([1, 1, 3])
            
            with col1:
                if st.button("👍 Yes"):
                    st.success("Thanks for your feedback!")
            
            with col2:
                if st.button("👎 No"):
                    st.info("We'll work on improving our answers. Contact support@example.com for immediate help.")