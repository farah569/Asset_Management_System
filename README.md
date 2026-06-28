# DarkAtlas Asset Management System - Track B (AI Applications)

> [!NOTE]
> ### Project Overview
> This is a minimal, containerized FastAPI application built for the Buguard Internship Acceptance Task. It implements the core Asset Management API and features a LangChain-powered AI analysis layer.

## Stack Used
- **Backend:** Python 3.11, FastAPI
- **Database:** PostgreSQL (with Async SQLAlchemy & asyncpg)
- **AI/LLM:** LangChain, Groq API (model: `llama-3.1-8b-instant`)
- **Infrastructure:** Docker & Docker Compose

## Features Implemented
1. **Asset Ingestion & Deduplication:** A `POST /import` endpoint that accepts JSON data, saves it to PostgreSQL, and safely updates the `last_seen` timestamp for existing assets to prevent duplication.
2. **AI Risk Scoring:** A LangChain feature (`GET /analyze/risk/{asset_id}`) that retrieves an asset from the DB and uses an LLM to generate a concise, 2-sentence risk assessment based on its metadata.
3. **AI Categorization:** A LangChain feature (`GET /analyze/categorize/{asset_id}`) that instructs the LLM to classify an asset's environment as `prod`, `staging`, or `dev`.

> [!NOTE]
> ### Assumptions & Dataset
> 
> **Dataset Handling:** The assignment document mentioned that a sample JSON dataset would be provided. Since no dataset was attached to the email, I extracted the representative `sample_dataset.json` based on the schema and examples described in Appendix A of the assignment document to demonstrate and test the required functionality.
> 
> **Time Constraint Focus:** Due to the time constraints, I prioritized building a solid, bug-free foundation (Async DB + Docker) and implementing two functional LangChain features exceptionally well, rather than attempting all features partially.

## Setup & Run Instructions

### Prerequisites
- Docker and Docker Desktop installed.
- A Groq API Key for the LangChain features.

### 1. Environment Variables
Create a `.env` file in the root directory and add your Groq API key:
```env
GROQ_API_KEY=your_api_key_here
```
---
