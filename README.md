# 🤖 FAQ Assistant - AI-Powered Customer Support System

An intelligent FAQ matching system using semantic search, built with FastAPI, LangChain, PostgreSQL, and Streamlit.

---

## 📋 Table of Contents

- [🤖 FAQ Assistant - AI-Powered Customer Support System](#-faq-assistant---ai-powered-customer-support-system)
  - [📋 Table of Contents](#-table-of-contents)
  - [🎯 Overview](#-overview)
    - [The Challenge](#the-challenge)
    - [The Solution](#the-solution)
  - [🔍 Problem Analysis](#-problem-analysis)
    - [Key Requirements Identified](#key-requirements-identified)
    - [Assumptions Made](#assumptions-made)
  - [🏗️ Solution Architecture](#️-solution-architecture)
    - [High-Level Architecture](#high-level-architecture)
    - [Request Flow](#request-flow)
  - [✨ Key Features](#-key-features)
    - [1. Semantic Search](#1-semantic-search)
    - [2. Confidence-Based Response Strategy](#2-confidence-based-response-strategy)
    - [3. PostgreSQL + pgvector](#3-postgresql--pgvector)
    - [4. Admin Panel](#4-admin-panel)
    - [5. Data Quality Pipeline](#5-data-quality-pipeline)
    - [6. Analytics Infrastructure](#6-analytics-infrastructure)
  - [🧠 Design Decisions](#-design-decisions)
    - [Why Embeddings over Keyword Search?](#why-embeddings-over-keyword-search)
    - [Why Cache Embeddings?](#why-cache-embeddings)
    - [Why Three Confidence Levels?](#why-three-confidence-levels)
    - [Why PostgreSQL + pgvector?](#why-postgresql--pgvector)
    - [What I Didn't Do (And Why)](#what-i-didnt-do-and-why)
      - [❌ Fine-Tuning a Model](#-fine-tuning-a-model)
      - [❌ Complex NLP Pipeline](#-complex-nlp-pipeline)
      - [❌ Vector Database (Pinecone, Weaviate)](#-vector-database-pinecone-weaviate)
      - [❌ Real-time Embedding Generation](#-real-time-embedding-generation)
  - [🛠️ Technology Stack](#️-technology-stack)
    - [Backend](#backend)
    - [Frontend](#frontend)
    - [Infrastructure](#infrastructure)
  - [🚀 Setup Instructions](#-setup-instructions)
    - [Prerequisites](#prerequisites)
    - [🐳 Option 1: Docker Setup (Recommended for Reviewers)](#-option-1-docker-setup-recommended-for-reviewers)
    - [🤖 Option 2: Automated Setup Scripts](#-option-2-automated-setup-scripts)
  - [💻 Usage Guide](#-usage-guide)
    - [User Interface (Q\&A)](#user-interface-qa)
    - [Admin Panel](#admin-panel)
  - [🔌 API Documentation](#-api-documentation)
    - [Interactive API Docs](#interactive-api-docs)
    - [Key Endpoints](#key-endpoints)
      - [User Endpoints](#user-endpoints)
    - [Test Coverage](#test-coverage)
      - [Current Tests:](#current-tests)
      - [Test Files:](#test-files)
    - [Manual Testing](#manual-testing)
      - [Test Scenarios:](#test-scenarios)
  - [📁 Project Structure](#-project-structure)
  - [🔮 Limitations \& Future Improvements](#-limitations--future-improvements)
    - [Current Limitations](#current-limitations)
      - [1. **Static FAQ Categories**](#1-static-faq-categories)
      - [2. **No Authentication**](#2-no-authentication)
      - [3. **Single Language**](#3-single-language)
      - [4. **No Rate Limiting**](#4-no-rate-limiting)
      - [5. **Limited Analytics UI**](#5-limited-analytics-ui)
      - [6. **No Caching Layer**](#6-no-caching-layer)
    - [Future Improvements](#future-improvements)
      - [Short-term (1-2 weeks)](#short-term-1-2-weeks)

---

## 🎯 Overview

This project addresses the challenge of matching user questions to FAQ entries when users rarely phrase questions exactly as written in the knowledge base. The system uses **semantic search** to understand the intent behind queries and provides intelligent, confidence-based responses.

### The Challenge

Customer support teams are overwhelmed with repetitive questions. Traditional keyword-based FAQ systems fail because:
- Users phrase questions differently ("reset password" vs "forgot my login")
- Typos and variations are common
- Intent matters more than exact wording

### The Solution

An AI-powered system that:
1. **Understands intent** using OpenAI embeddings (semantic meaning)
2. **Finds relevant answers** using vector similarity search
3. **Adapts responses** based on confidence levels
4. **Provides fallbacks** using LLM when no good match exists
5. **Enables management** through an intuitive admin interface

---

## 🔍 Problem Analysis

### Key Requirements Identified

1. **Semantic Understanding** - Match intent, not just keywords
2. **Ambiguity Handling** - Deal with unclear or off-topic questions
3. **Scalability** - System should handle growing FAQ database
4. **Maintainability** - Easy to update and manage FAQs
5. **User Experience** - Fast, helpful, and reliable responses

### Assumptions Made

- FAQs change infrequently (minutes/hours, not seconds)
- English language only (for MVP)
- ~30-50 FAQs in database (current scale)
- Response time < 1 second is acceptable
- No authentication required (internal tool or public FAQ)

---

## 🏗️ Solution Architecture

### High-Level Architecture

### Request Flow
```python
User Query: "I forgot my password"                          ↓ [1] Input Validation 
├─ Empty/too short? → Return error (422) 
└─ Valid → Continue                                         ↓ [2] Generate Query Embedding 
    └─ OpenAI text-embedding-3-small                        ↓ [3] Vector Similarity Search 
        └─ PostgreSQL pgvector: Find top 3 matches          ↓ [4] Calculate Confidence 
            ├─ High (≥0.85) → Return FAQ answer directly 
            ├─ Medium (0.70-0.85) → Return FAQ + disclaimer 
            └─ Low (<0.70) → LLM generates helpful response ↓ [5] Log Query & Return Response 
                └─ Store for analytics
```

---

## ✨ Key Features

### 1. Semantic Search

Uses OpenAI embeddings to understand meaning, not just keywords:
User: "I forgot my password" Matches: "How do I reset my password?" (similarity: 0.92)

**Benefits:**
- Handles typos and variations
- Understands synonyms and paraphrasing
- Works with different phrasings

### 2. Confidence-Based Response Strategy

| Confidence | Threshold | Response Strategy | Example |
|------------|-----------|-------------------|---------|
| **High** | ≥ 0.85 | Direct FAQ answer | Exact or very close match |
| **Medium** | 0.70-0.85 | FAQ + disclaimer | Similar but not perfect |
| **Low** | < 0.70 | LLM fallback | No good match, generate helpful response |

**Why this approach?**
- Prevents wrong answers (high threshold for direct responses)
- Sets user expectations (disclaimers for medium confidence)
- Always helpful (LLM fallback instead of "no results")

### 3. PostgreSQL + pgvector

Production-grade vector storage instead of in-memory:

**Benefits:**
- ✅ Persistent storage (survives restarts)
- ✅ Scalable (handles millions of vectors)
- ✅ ACID compliance (data integrity)
- ✅ Efficient similarity search (HNSW indexing)
- ✅ Easy backup and replication

**Trade-offs:**
- Requires database setup (handled by Docker)
- Slightly more complex than in-memory
- Worth it for production use

### 4. Admin Panel

Full CRUD interface for FAQ management:

- **View & Search** - Browse all FAQs with filtering
- **Add** - Create new FAQs with categories
- **Edit** - Update questions, answers, categories
- **Delete** - Soft delete (mark inactive) or hard delete
- **Import/Export** - Bulk operations via JSON
- **Statistics** - Overview of FAQ database

### 5. Data Quality Pipeline

Automated cleaning of FAQ data:

```python
Raw FAQs (40 entries)
    ↓
[1] Unicode Normalization  → Handle special characters
    ↓
[2] Remove Empty          → Filter invalid entries
    ↓
[3] Remove Garbage        → Detect nonsense ("asdfghjkl")
    ↓
[4] Remove Duplicates     → Fuzzy matching (85% similarity)
    ↓
[5] Add Metadata          → Categories, IDs
    ↓
Clean FAQs (33 entries)

Removed:

- 3 duplicates (similar questions)
- 2 garbage entries (keyboard mashing, off-topic)
- 2 empty/invalid entries
```
### 6. Analytics Infrastructure

Query logging and feedback collection (backend ready):

- Query Logs - Track all questions asked
- Feedback Collection - User satisfaction (👍/👎)
- Performance Metrics - Response times, confidence distribution
- Top Questions - Most frequently asked
- Low Performers - FAQs with poor satisfaction rates

*Note: Analytics dashboard UI is designed but not implemented (see Future Improvements)*

---

## 🧠 Design Decisions

### Why Embeddings over Keyword Search?

**Alternatives Considered:**

| Approach | Pros | Cons | Decision |
|----------|------|------|----------|
| **Keyword Matching** (TF-IDF, BM25) | Fast, simple, no API costs | Misses semantic meaning, poor with variations | ❌ Rejected |
| **Fine-tuned Classifier** | Highly accurate for known patterns | Expensive ($100s), needs training data, inflexible | ❌ Rejected |
| **Embeddings + Similarity** | Captures semantic meaning, no training needed, flexible | API costs, requires vector storage | ✅ **Selected** |

**Reasoning:**
- Semantic understanding is critical for FAQ matching
- No training data available (cold start)
- Easy to add new FAQs (just add to database)
- Cost is acceptable (~$0.0001 per query)

### Why Cache Embeddings?

**Trade-off Analysis:**

Option A: Generate embeddings per request

- Cost: $0.0001 × 40 FAQs × N requests = $$
- Latency: +500ms per request
- Freshness: Always up-to-date

Option B: Pre-generate and cache

- Cost: $0.0001 × 40 FAQs × 1 = $0.004 (one-time)
- Latency: Instant (already in database)
- Freshness: Updated on FAQ changes

**Decision:** Cache in database (Option B)
- FAQs change infrequently
- Massive performance improvement
- Negligible staleness risk

### Why Three Confidence Levels?

**Empirically Tuned Thresholds:**

Tested with sample queries:

High (≥0.85):

- "How do I reset my password?" → "How do I reset my password?" (0.98)
- "Change my username" → "How can I update my username?" (0.89)
- 
Medium (0.70-0.85):

- "I forgot my login" → "How do I reset my password?" (0.78)
- "Update my profile name" → "How can I update my username?" (0.74)

Low (<0.70):

- "What's your company mission?" → No good match (0.42)
- "Tell me about pricing" → No good match (0.38)


**Thresholds chosen to:**
- Minimize false positives (wrong answers)
- Maximize helpfulness (always provide guidance)
- Set appropriate user expectations

### Why PostgreSQL + pgvector?

**Alternatives Considered:**

| Option | Pros | Cons | Decision |
|--------|------|------|----------|
| **In-Memory** | Simple, fast | Lost on restart, not scalable | ❌ Not production-ready |
| **Pinecone/Weaviate** | Managed, optimized | Extra cost, vendor lock-in | ❌ Overkill for 40 FAQs |
| **PostgreSQL + pgvector** | Self-hosted, ACID, familiar | Requires setup | ✅ **Best balance** |

**Reasoning:**
- Production-grade persistence
- No vendor lock-in
- Familiar technology (PostgreSQL)
- Excellent LangChain integration
- Scales to millions of vectors if needed

### What I Didn't Do (And Why)

#### ❌ Fine-Tuning a Model
**Why not:**
- Expensive ($100-500 for training)
- Requires labeled training data (we don't have)
- Less flexible (hard to update)
- Embeddings work well out-of-the-box

**When it would make sense:**
- 1000+ FAQs with complex domain language
- Budget for ongoing model maintenance
- Stable FAQ set (infrequent changes)

#### ❌ Complex NLP Pipeline
**Why not:**
- Embeddings handle most cases elegantly
- Added complexity without clear benefit
- Harder to maintain and debug

**When it would make sense:**
- Multi-language support needed
- Entity extraction required
- Complex query understanding (multi-intent)

#### ❌ Vector Database (Pinecone, Weaviate)
**Why not:**
- Overkill for 40 FAQs
- Additional cost and complexity
- PostgreSQL + pgvector is sufficient

**When it would make sense:**
- 100,000+ FAQs
- Multi-tenant with isolation needs
- Need managed service (no ops)

#### ❌ Real-time Embedding Generation
**Why not:**
- Adds 500ms latency per request
- Unnecessary API costs
- FAQs change infrequently

**When it would make sense:**
- FAQs update every few minutes
- Dynamic content generation
- Personalized responses per user

---

## 🛠️ Technology Stack

### Backend
- **FastAPI** - Modern async web framework
- **LangChain** - AI/LLM orchestration framework
- **PostgreSQL** - Relational database
- **pgvector** - Vector similarity search extension
- **OpenAI API** - Embeddings and chat completions
- **SQLAlchemy** - Database ORM
- **Pydantic** - Data validation

### Frontend
- **Streamlit** - Rapid UI development
- **Pandas** - Data manipulation for admin panel
- **Requests** - HTTP client for API calls

### Infrastructure
- **Poetry** - Dependency management
- **Poe the Poet** - Task automation
- **Docker** - Containerization
- **pytest** - Testing framework
- **pyenv** - Python version management

---

## 🚀 Setup Instructions

### Prerequisites

- **Python 3.13+**
- **pyenv** ([Installation Guide](https://github.com/pyenv/pyenv#installation))
  - macOS: `brew install pyenv`
  - Linux: `curl https://pyenv.run | bash`
- **Docker Desktop** (for Docker setup) - [Download](https://www.docker.com/products/docker-desktop)
- **OpenAI API Key** (provided in assignment)

---

### 🐳 Option 1: Docker Setup (Recommended for Reviewers)

**Fastest way to run the complete system:**

```bash
# 1. Clone the repository
git clone <repository-url>
cd faq-assistant

# 2. Create environment file
cp .env.docker.example .env

# 3. Add your OpenAI API key to .env
nano .env  # or use your preferred editor
# Set: OPENAI_API_KEY=sk-proj-...

# 4. Start all services
# The compose use a particular dependency management to ensure the services are started in the correct order and properly started and responding on the expected ports. The service **ducktors/docker-wait-for-dependencies** is used to wait for the database to be ready before starting the other services.
docker compose up faq -d --build

# 5. Wait for services to initialize (~30 seconds)
# Look for: "Application startup complete"

# 6. Access the application
# Frontend UI: http://localhost:8501
# Backend API: http://localhost:8000
# API Docs:    http://localhost:8000/docs
```

Stop services:
```bash
# Stop (keeps data)
docker-compose down

# Stop and remove all data (fresh start)
docker-compose down -v
```

### 🤖 Option 2: Automated Setup Scripts
```bash
# One command setup
chmod +x setup.sh
./setup.sh

# Then start services manually:
cd backend && poetry run poe dev  # Terminal 1
cd frontend && poetry run poe dev  # Terminal 2
```

---

## 💻 Usage Guide

### User Interface (Q&A)

1. **Open** http://localhost:8501
2. **Select** "💬 Ask Questions" page
3. **Type** your question or click an example
4. **Get** instant answer with confidence indicator
5. **Provide feedback** (👍/👎) to improve the system

**Example Queries:**
High Confidence:
- "How do I reset my password?"
- "Can I change my username?"
- "How do I enable 2FA?"

Medium Confidence:
- "I forgot my login credentials"
- "Update my profile name"
- "Set up two-step verification"

Low Confidence (LLM Fallback):
- "What's your company's mission?"
- "Tell me about your pricing"

### Admin Panel

1. **Open** http://localhost:8501
2. **Select** "⚙️ Admin Panel" page

**Features:**

- **📊 Overview** - Statistics and category breakdown
- **📝 Manage FAQs** - Edit, delete, or deactivate FAQs
- **➕ Add FAQ** - Create new FAQ entries
- **📤 Import/Export** - Bulk operations via JSON

**Adding a FAQ:**

1. Go to "➕ Add FAQ" tab
2. Enter question and answer
3. Select category
4. Click "Add FAQ"
5. New FAQ is immediately searchable

**Editing a FAQ:**

1. Go to "📝 Manage FAQs" tab
2. Find the FAQ (use search if needed)
3. Click to expand
4. Edit fields in the form
5. Click "Save Changes"
6. Embeddings are automatically regenerated

---

## 🔌 API Documentation

### Interactive API Docs

**Swagger UI:** http://localhost:8000/docs  
**ReDoc:** http://localhost:8000/redoc  
**OpenAPI Spec:** http://localhost:8000/openapi.json

### Key Endpoints

#### User Endpoints

**Ask a Question:**
```bash
POST /ask
Content-Type: application/json

{
  "question": "How do I reset my password?",
  "category": "security"  # optional
}
```

Response:
```json
{
  "answer": "Click 'Forgot Password' on the login page...",
  "confidence": "high",
  "strategy": "faq_match",
  "matches": [
    {
      "faq_id": "faq_012",
      "question": "How do I reset my password?",
      "answer": "Click 'Forgot Password'...",
      "category": "security",
      "similarity_score": 0.98,
      "confidence": "high"
    }
  ],
  "metadata": {
    "processing_time_ms": 234,
    "best_similarity_score": 0.98,
    "query_log_id": 42
  }
}
```

Health Check:
```bash
GET /health
```

Response:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "openai_configured": true,
  "database_connected": true
}
```
### Test Coverage

#### Current Tests:

- ✅ API endpoints (health, ask, admin CRUD)
- ✅ Data cleaning (unicode, duplicates, garbage)
- ✅ Input validation (empty, short, invalid)
- ✅ Edge cases (whitespace, nonsense)

#### Test Files:

- `tests/test_api.py` - API endpoint tests
- `tests/test_data_cleaner.py` - Data cleaning tests

### Manual Testing

#### Test Scenarios:

```bash
# 1. High confidence match
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I reset my password?"}'

# 2. Medium confidence match
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "I forgot my login info"}'

# 3. Low confidence (LLM fallback)
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is your company mission?"}'

# 4. Invalid input
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": ""}'

# 5. Edge case
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "asdfghjkl"}'
```

## 📁 Project Structure
```python
faq-assistant/
├── README.md                      # This file
├── SETUP.md                       # Detailed setup guide
├── docker-compose.yml             # Production Docker setup
├── docker-compose.dev.yml         # Development Docker setup
├── init-db.sql                    # Database initialization
├── setup.sh                       # Automated setup script
├── check-docker-health.sh         # Health check script
├── .env.docker.example            # Environment template
├── .gitignore
│
├── backend/                       # FastAPI Backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI application
│   │   ├── config.py              # Configuration management
│   │   ├── database.py            # Database connection (legacy)
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── schemas.py         # Pydantic models (DTOs)
│   │   │   └── database.py        # SQLAlchemy models
│   │   │
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── faq_matcher.py     # Core matching logic
│   │       ├── vector_store.py    # PostgreSQL + pgvector
│   │       ├── llm_service.py     # OpenAI integration
│   │       ├── data_cleaner.py    # FAQ data cleaning
│   │       └── analytics_service.py # Query logging & analytics
│   │
│   ├── data/
│   │   └── faq_database.py        # Raw FAQ data
│   │
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py            # Pytest configuration
│   │   ├── test_api.py            # API endpoint tests
│   │   └── test_data_cleaner.py   # Data cleaning tests
│   │
│   ├── .python-version            # Python version (3.11+)
│   ├── .env.example               # Environment template
│   ├── pyproject.toml             # Poetry dependencies
│   ├── pytest.ini                 # Pytest configuration
│   ├── Dockerfile                 # Container definition
│   ├── setup.sh                   # Setup script
│   └── README.md                  # Backend documentation
│
└── frontend/                      # Streamlit Frontend
    ├── app.py                     # Main Streamlit app
    ├── pages/
    │   ├── __init__.py
    │   ├── user_page.py           # Q&A interface
    │   └── admin_page.py          # Admin panel
    │
    ├── .env.example               # Environment template
    ├── .python-version            # Python version
    ├── pyproject.toml             # Poetry dependencies
    ├── setup.sh                   # Setup script
    ├── Dockerfile                 # Container definition
    └── README.md                  # Frontend documentation
```

---

## 🔮 Limitations & Future Improvements

### Current Limitations

#### 1. **Static FAQ Categories**
- Categories are predefined in code
- No dynamic category creation

**Future:** Admin UI for category management

#### 2. **No Authentication**
- Admin panel is publicly accessible
- No user management

**Future:** Add authentication (OAuth, JWT)

#### 3. **Single Language**
- English only
- No multilingual support

**Future:** Multi-language embeddings, language detection

#### 4. **No Rate Limiting**
- API can be abused
- No per-user quotas

**Future:** Add rate limiting (slowapi, Redis)

#### 5. **Limited Analytics UI**
- Backend infrastructure ready
- Dashboard not fully implemented

**Future:** Complete analytics dashboard (see below)

#### 6. **No Caching Layer**
- Each query hits OpenAI API
- No Redis for frequent queries

**Future:** Add Redis caching for common questions

---

### Future Improvements

#### Short-term (1-2 weeks)

**1. Complete Analytics Dashboard**

Already designed, needs UI implementation:






