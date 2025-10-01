"""
Admin panel for FAQ management.
"""

import streamlit as st
import requests
import pandas as pd
import os
from typing import List, Dict

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


def get_all_faqs(active_only: bool = False) -> List[Dict]:
    """Get all FAQs from backend."""
    try:
        response = requests.get(
            f"{BACKEND_URL}/admin/faqs",
            params={"active_only": active_only},
            timeout=10
        )
        if response.status_code == 200:
            return response.json()["faqs"]
        return []
    except Exception as e:
        st.error(f"Error fetching FAQs: {e}")
        return []


def create_faq(question: str, answer: str, category: str, is_active: bool = True):
    """Create a new FAQ."""
    try:
        response = requests.post(
            f"{BACKEND_URL}/admin/faqs",
            json={
                "question": question,
                "answer": answer,
                "category": category,
                "is_active": is_active
            },
            timeout=10
        )
        return response.status_code == 200
    except Exception as e:
        st.error(f"Error creating FAQ: {e}")
        return False


def update_faq(faq_id: str, question: str = None, answer: str = None, 
               category: str = None, is_active: bool = None):
    """Update an existing FAQ."""
    try:
        payload = {}
        if question:
            payload["question"] = question
        if answer:
            payload["answer"] = answer
        if category:
            payload["category"] = category
        if is_active is not None:
            payload["is_active"] = is_active
        
        response = requests.put(
            f"{BACKEND_URL}/admin/faqs/{faq_id}",
            json=payload,
            timeout=10
        )
        return response.status_code == 200
    except Exception as e:
        st.error(f"Error updating FAQ: {e}")
        return False


def delete_faq(faq_id: str, soft_delete: bool = True):
    """Delete an FAQ."""
    try:
        response = requests.delete(
            f"{BACKEND_URL}/admin/faqs/{faq_id}",
            params={"soft_delete": soft_delete},
            timeout=10
        )
        return response.status_code == 200
    except Exception as e:
        st.error(f"Error deleting FAQ: {e}")
        return False


def get_stats():
    """Get FAQ statistics."""
    try:
        response = requests.get(f"{BACKEND_URL}/admin/stats", timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"Error fetching stats: {e}")
        return None


def render():
    """Render the admin panel."""
    
    st.title("⚙️ FAQ Admin Panel")
    st.markdown("Manage your FAQ database")
    
    # Tabs for different admin functions
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "📝 Manage FAQs", "➕ Add FAQ", "📤 Import/Export"])
    
    # ========================================================================
    # TAB 1: Overview & Statistics
    # ========================================================================
    with tab1:
        st.subheader("📊 Statistics")
        
        stats = get_stats()
        
        if stats:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total FAQs", stats["total_faqs"])
            
            with col2:
                st.metric("Active FAQs", stats["active_faqs"])
            
            with col3:
                st.metric("Inactive FAQs", stats["inactive_faqs"])
            
            st.divider()
            
            # Category breakdown
            st.subheader("📂 FAQs by Category")
            
            if stats["categories"]:
                df = pd.DataFrame(stats["categories"])
                st.dataframe(
                    df,
                    column_config={
                        "category": "Category",
                        "count": "Total",
                        "active_count": "Active"
                    },
                    hide_index=True,
                    use_container_width=True
                )
    
    # ========================================================================
    # TAB 2: Manage Existing FAQs
    # ========================================================================
    with tab2:
        st.subheader("📝 Manage FAQs")
        
        # Filters
        col1, col2 = st.columns(2)
        
        with col1:
            show_inactive = st.checkbox("Show inactive FAQs", value=False)
        
        with col2:
            search_term = st.text_input("🔍 Search", placeholder="Search questions...")
        
        # Get FAQs
        faqs = get_all_faqs(active_only=not show_inactive)
        
        # Filter by search term
        if search_term:
            faqs = [
                faq for faq in faqs 
                if search_term.lower() in faq["question"].lower() or 
                   search_term.lower() in faq["answer"].lower()
            ]
        
        st.caption(f"Showing {len(faqs)} FAQs")
        
        # Display FAQs
        for faq in faqs:
            with st.expander(f"{'✅' if faq['is_active'] else '❌'} {faq['question'][:80]}..."):
                # Display current values
                st.markdown(f"**Category:** {faq['category']}")
                st.markdown(f"**Status:** {'Active' if faq['is_active'] else 'Inactive'}")
                st.markdown(f"**Question:** {faq['question']}")
                st.markdown(f"**Answer:** {faq['answer']}")
                
                st.divider()
                
                # Edit form
                with st.form(key=f"edit_{faq['id']}"):
                    new_question = st.text_area("Question", value=faq["question"])
                    new_answer = st.text_area("Answer", value=faq["answer"])
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        new_category = st.selectbox(
                            "Category",
                            ["general", "account", "security", "billing", "settings", "privacy", "support", "mobile"],
                            index=["general", "account", "security", "billing", "settings", "privacy", "support", "mobile"].index(faq["category"])
                        )
                    
                    with col2:
                        new_is_active = st.checkbox("Active", value=faq["is_active"])
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        if st.form_submit_button("💾 Save Changes", use_container_width=True):
                            if update_faq(
                                faq["id"],
                                question=new_question,
                                answer=new_answer,
                                category=new_category,
                                is_active=new_is_active
                            ):
                                st.success("FAQ updated!")
                                st.rerun()
                    
                    with col2:
                        if st.form_submit_button("🗑️ Delete", type="secondary", use_container_width=True):
                            if delete_faq(faq["id"], soft_delete=True):
                                st.success("FAQ deleted!")
                                st.rerun()
    
    # ========================================================================
    # TAB 3: Add New FAQ
    # ========================================================================
    with tab3:
        st.subheader("➕ Add New FAQ")
        
        with st.form("add_faq"):
            question = st.text_area("Question", placeholder="Enter the FAQ question...")
            answer = st.text_area("Answer", placeholder="Enter the answer...")
            
            col1, col2 = st.columns(2)
            
            with col1:
                category = st.selectbox(
                    "Category",
                    ["general", "account", "security", "billing", "settings", "privacy", "support", "mobile"]
                )
            
            with col2:
                is_active = st.checkbox("Active", value=True)
            
            if st.form_submit_button("➕ Add FAQ", use_container_width=True):
                if question and answer:
                    if create_faq(question, answer, category, is_active):
                        st.success("FAQ added successfully!")
                        st.rerun()
                else:
                    st.error("Please fill in both question and answer")
    
    # ========================================================================
    # TAB 4: Import/Export
    # ========================================================================
    with tab4:
        st.subheader("📤 Import/Export FAQs")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📥 Export")
            st.markdown("Download all FAQs as JSON")
            
            if st.button("📥 Export FAQs", use_container_width=True):
                faqs = get_all_faqs(active_only=False)
                
                import json
                json_str = json.dumps(faqs, indent=2)
                
                st.download_button(
                    label="💾 Download JSON",
                    data=json_str,
                    file_name="faqs_export.json",
                    mime="application/json",
                    use_container_width=True
                )
        
        with col2:
            st.markdown("### 📤 Import")
            st.markdown("Upload FAQs from JSON file")
            
            uploaded_file = st.file_uploader("Choose a JSON file", type="json")
            
            if uploaded_file:
                import json
                
                try:
                    faqs_data = json.load(uploaded_file)
                    
                    st.info(f"Found {len(faqs_data)} FAQs in file")
                    
                    replace_existing = st.checkbox("Replace all existing FAQs")
                    
                    if st.button("📤 Import", use_container_width=True):
                        response = requests.post(
                            f"{BACKEND_URL}/admin/faqs/bulk-import",
                            json={
                                "replace_existing": replace_existing,
                                "faqs": faqs_data,
                            },
                            timeout=30
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            st.success(f"Imported {result['imported']} FAQs!")
                            if result['errors']:
                                st.error(f"Errors: {result['errors']}")
                            st.rerun()
                        else:
                
                            st.error("Import failed")
                except Exception as e:
                    st.error(f"Error reading file: {e}")