# 🔬 ResearchX

A multi-agent research API: CrewAI agents search the web and Stack Overflow and return one answer with source URLs.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![LitServe](https://img.shields.io/badge/LitServe-Serving-orange.svg?logo=lightning&logoColor=white)](https://github.com/Lightning-AI/LitServe)
[![CrewAI](https://img.shields.io/badge/CrewAI-Multi--Agent%20Orchestration-red.svg)](https://crewai.com)
[![Groq](https://img.shields.io/badge/Groq-Inference-green.svg)](https://groq.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **ResearchX** is an experimental multi-agent research service built with **CrewAI**, **LitServe**, and **Groq**. A researcher agent searches the live web (Serper) and Stack Overflow, and a writer agent synthesises an answer that cites source URLs. It is a portfolio project, not a hardened production service: there is no load testing, and throughput/latency are unmeasured.

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Architecture](#-architecture)
- [Key Features](#-key-features)
- [Repository Structure](#-repository-structure)
- [Prerequisites](#-prerequisites)
- [Installation & Setup](#-installation--setup)
- [Usage Guide](#-usage-guide)
  - [1. Starting the LitServe Backend](#1-starting-the-litserve-backend)
  - [2. Using the Client CLI](#2-using-the-client-cli)
  - [3. Running the Multi-Tool Verification Suite](#3-running-the-multi-tool-verification-suite)
- [Agent & Tool Details](#-agent--tool-details)
  - [Research & Analysis Specialist](#research--analysis-specialist)
  - [Writer Agent](#writer-agent)
  - [Custom Stack Overflow Tool](#custom-stack-overflow-tool)
- [API Reference](#-api-reference)
- [Configuration & Extensibility](#-configuration--extensibility)
- [License](#-license)

---

## 🚀 Overview

Traditional RAG systems query static vector databases that quickly become stale for fast-evolving libraries, zero-day bugs, and deep programming edge cases. 

**ResearchX** solves this by employing autonomous collaborative agents that:
1. **Understand technical intent** behind developer queries.
2. **Execute live multi-source retrieval** via Google Serper API (web search) and the StackExchange API (parsing accepted solutions, vote scores, and code blocks).
3. **Synthesize answers** into a response with source URLs, served over a [LitServe](https://github.com/Lightning-AI/LitServe) HTTP endpoint. Citations come from the researcher agent's output; they are not independently verified.

---

## 🏗 Architecture

```mermaid
flowchart TD
    subgraph Client ["Client Interface"]
        CLI["client.py (Streaming CLI / HTTP)"]
    end

    subgraph Server ["LitServe Microservice (server.py)"]
        API["AgenticRAGAPI : LitAPI\n(Port 8000)"]
        
        subgraph Crew ["CrewAI Autonomous Engine"]
            Researcher["🔍 Research & Analysis Agent"]
            Writer["✍️ Technical Writer Agent"]
            
            ResearcherTask["Task: Fact Extraction & Code Verification"]
            WriterTask["Task: Synthesize & Format Solution"]
        end
        
        subgraph Tools ["Retrieval Tools"]
            Serper["🌐 SerperDevTool (Google Web Search)"]
            SO["💻 search_stackoverflow (StackExchange 2.3 API)"]
        end
    end

    subgraph LLM ["Inference Provider"]
        Groq["⚡ Groq API (openai/gpt-oss-20b)"]
    end

    CLI -->|POST /predict\n{'query': '...'}| API
    API --> Crew
    Crew <--> Groq
    Researcher --> Serper
    Researcher --> SO
    Researcher --> ResearcherTask
    ResearcherTask --> Writer
    Writer --> WriterTask
    WriterTask -->|Structured Output| API
    API -->|JSON Response| CLI
```

---

## ✨ Key Features

- **Multi-Agent Inference**: Groq via its OpenAI-compatible endpoint (model set by `GROQ_MODEL`, default `openai/gpt-oss-20b`).
- **🌐 Real-Time Web Exploration**: Integrates `SerperDevTool` to discover relevant technical documentation, release notes, and blogs.
- **💡 Deep Stack Overflow Parsing**: Custom tool directly interacts with StackExchange 2.3 API using markdown body filters (`!6W.4nGBM(McLa`), fetching highest-voted answers and code snippets without HTML clutter.
- **LitServe Backend**: HTTP serving with optional `X-API-Key` auth (`API_KEY`) and a basic per-IP rate limit. Port is set by `PORT` (default 8000).
- **CLI Client**: `client.py` posts a query and prints the full response (no streaming). Server URL/timeout via `RESEARCHX_URL` / `RESEARCHX_TIMEOUT`.
- **Config via `.env`**: required keys are validated at startup with a clear error if missing.

---

## 📂 Repository Structure

```text
ResearchX/
├── .env.example            # Template for required environment variables
├── .gitignore              # Ignores secrets, caches, and virtual environments
├── client.py               # Interactive CLI client to query the ResearchX server
├── server.py               # LitServe API server hosting the CrewAI pipeline
├── stackoverflow_tool.py   # Custom CrewAI tool for Stack Overflow API retrieval
├── stackoverflow_test.py   # Automated integration test for multi-tool execution
├── notebook.ipynb          # Interactive exploratory notebook
├── requirements.txt        # Python dependency manifest
└── README.md               # Project documentation
```

---

## 📋 Prerequisites

- **Python 3.10+**
- **Groq API Key**: [Get a Groq API key](https://console.groq.com/)
- **Serper API Key**: [Get a Serper API key](https://serper.dev/)

---

## ⚙️ Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/Shahidkhan-0708/ResearchX.git
cd ResearchX
```

### 2. Create and Activate a Virtual Environment
```bash
# Windows PowerShell
python -m venv .venv
.venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and insert your API credentials:
```bash
cp .env.example .env
```
Edit `.env`:
```ini
GROQ_API_KEY=gsk_your_groq_api_key_here
SERPER_API_KEY=your_serper_api_key_here
```

---

## 🖥 Usage Guide

### 1. Starting the LitServe Backend

Run the server script to launch the LitServe API (default `http://127.0.0.1:8000`, override with `PORT`):
```bash
python server.py
```
*The server loads the CrewAI agents and tools, exposing a `/predict` endpoint.*

### 2. Using the Client CLI

In a separate terminal window, run `client.py` passing your query with `--query`:
```bash
python client.py --query "How to resolve 'concurrent map read and map write' panic in Go?"
```

### 3. Running the Multi-Tool Verification Suite

`stackoverflow_test.py` is a live integration check (needs real API keys), not a unit test. Unit tests for request validation run offline with `python -m unittest test_validation`. Live check:
```bash
python stackoverflow_test.py
```

---

## 🧠 Agent & Tool Details

### Research & Analysis Specialist
- **Role**: Discovers raw technical and factual data.
- **Tools**: `SerperDevTool`, `search_stackoverflow`
- **Output**: Detailed list of claims, code snippets, verified URLs, and publication metadata.

### Writer Agent
- **Role**: Synthesizes the researcher's findings into a concise, developer-friendly response.
- **Goal**: Highlight actionable solutions, root causes, and clean code blocks.

### Custom Stack Overflow Tool (`stackoverflow_tool.py`)
Queries the StackExchange advanced search API (`/search/advanced`) and question answers endpoint (`/questions/{ids}/answers`), applying custom filters to extract markdown bodies, votes, and solution ranks.

---

## 📡 API Reference

### `POST /predict`

Sends a query payload to the autonomous agent crew.

#### Request Body
```json
{
  "query": "How to handle database connection pooling in FastAPI with SQLAlchemy async?"
}
```

#### Response
```json
{
  "output": "### Solution Summary\nTo handle asynchronous database connection pooling in FastAPI with SQLAlchemy...\n\n### References & Sources\n1. Source: Stack Overflow (https://stackoverflow.com/questions/...)\n2. Source: FastAPI Documentation (https://fastapi.tiangolo.com/...)"
}
```

---

## 🔧 Configuration & Extensibility

- **Change LLM Model**: set `GROQ_MODEL` in `.env` (default `openai/gpt-oss-20b`).
- **Add New Custom Tools**: Decorate any Python function with `@tool("Tool Name")` from `crewai.tools` and append it to `researcher_agent`'s `tools` array.
- **Port Configuration**: set `PORT` in `.env` (default 8000).

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
