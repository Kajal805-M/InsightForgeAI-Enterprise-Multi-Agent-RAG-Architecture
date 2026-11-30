<div align="center">

# 🚀 InsightForge AI

### Enterprise Multi-Agent RAG Architecture

**A document and dataset workspace with AI chat, analytics, and reports, powered by Gemini and ChromaDB.**

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C?style=for-the-badge)](https://www.langchain.com/langgraph)
[![Gemini](https://img.shields.io/badge/Gemini-AI_Engine-8E75B2?style=for-the-badge&logo=google-gemini&logoColor=white)](https://ai.google.dev/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

[**🌐 Live Demo**](#-live-demo) • [**📖 API Docs**](#-api-documentation) • [**🏗 Architecture**](#-architecture) • [**🚀 Quick Start**](#-installation--local-development)

</div>

---

## ✨ Overview

**InsightForge AI** is a RAG (Retrieval-Augmented Generation) platform built with **Python, FastAPI, LangGraph, and Vanilla JS**. Upload PDF, DOCX, TXT, CSV, or XLSX files, then ask questions, inspect datasets, and create reports.

It has a responsive workspace UI, vector search, and Docker configurations for local and Render deployment.

## 🌐 Live Demo

> 🔗 [InsightForge AI on Render](https://insightforgeai-enterprise-multi-agent-7vhk.onrender.com)
>
> See the [deployment guide](#️-deployment-guide-rendercom) for setup and checks.

## 🌟 Key Features

| | |
|---|---|
| 🤖 **AI Chat** | Retrieves document passages and streams Gemini answers, with a source-based fallback |
| 📄 **Document Ingestion** | Upload and vectorize CSV, TXT, and PDF files in the background |
| 🔍 **Vector Search** | Fast, relevant context retrieval powered by ChromaDB |
| 💬 **Real-Time Chat** | Server-Sent Events (SSE) streaming for responsive, live AI conversations |
| 📊 **Executive Reports** | One-click PDF report generation synthesized from your data |
| 🎨 **Responsive UI** | Dashboard, documents, chat, analytics, and reports built with Vanilla JS + Vite |
| 🐳 **Docker-Native** | Fully containerized backend + frontend, ready for local or cloud deployment |
| ☁️ **Render Blueprint** | Built-in `render.yaml` for one-service deployment |

## 🏗 Architecture

On Render, FastAPI serves the Vite frontend and API from one origin. Docker Compose runs them as separate containers for local development.

```mermaid
graph TD
    User([User]) -->|HTTP/SSE| FastAPI[FastAPI Backend]
    FastAPI -->|Static Files| SPA[Vite Vanilla JS SPA]

    SPA -->|Render UI| Dashboard
    SPA -->|SSE Stream| ChatUI

    FastAPI -->|Ingest| SQLite[(SQLite Metadata DB)]
    FastAPI -->|Vectorize| Chroma[(ChromaDB Vector Store)]
    FastAPI -->|Analytics| Pandas[Pandas Engine]

    FastAPI -->|Generate PDF| xhtml2pdf
    FastAPI <-->|API| Gemini[Google Gemini API]
```

Chat retrieves document passages and makes one Gemini answer request. Planning
and report formatting run locally, and the request has a fixed time limit.
It uses `gemini-embedding-001` for a separate Chroma collection and reindexes
saved documents on startup. If Gemini generation is temporarily unavailable,
chat returns clearly labeled source passages instead of leaving the spinner open.
Analytics still shows computed statistics, and reports can produce a labeled
statistics-based PDF when Gemini synthesis is unavailable.

## 🛠 Tech Stack

<div align="left">

| Technology | Badge |
|---|---|
| Python | ![Python](https://img.shields.io/badge/-Python-3776AB?style=flat-square&logo=python&logoColor=white) |
| FastAPI | ![FastAPI](https://img.shields.io/badge/-FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white) |
| LangGraph | ![LangGraph](https://img.shields.io/badge/-LangGraph-1C3C3C?style=flat-square) |
| Gemini | ![Gemini](https://img.shields.io/badge/-Gemini-8E75B2?style=flat-square&logo=google-gemini&logoColor=white) |
| ChromaDB | ![ChromaDB](https://img.shields.io/badge/-ChromaDB-FF6F00?style=flat-square) |
| SQLite | ![SQLite](https://img.shields.io/badge/-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white) |
| Vite | ![Vite](https://img.shields.io/badge/-Vite-646CFF?style=flat-square&logo=vite&logoColor=white) |
| Docker | ![Docker](https://img.shields.io/badge/-Docker-2496ED?style=flat-square&logo=docker&logoColor=white) |
| NGINX | ![NGINX](https://img.shields.io/badge/-NGINX-009639?style=flat-square&logo=nginx&logoColor=white) |

</div>

## 📂 Folder Structure

```
enterprise-rag-platform/
├── backend/
│   ├── app/
│   │   ├── agents/      # LangGraph Multi-Agent orchestration
│   │   ├── api/         # FastAPI REST endpoints
│   │   ├── core/        # Configuration, Exceptions, Logging
│   │   ├── db/          # SQLite models and ChromaDB setup
│   │   └── services/    # Business logic (Analytics, Chat, Reports, Document processing)
│   ├── tests/           # Pytest API integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/  # Reusable UI elements (Skeleton, Buttons)
│   │   ├── layouts/     # Dashboard container layout
│   │   ├── pages/       # SPA Views (Chat, Analytics, Reports, Documents)
│   │   └── services/    # Axios API client
│   ├── tests/           # Vitest unit tests
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
├── Dockerfile.render
├── docs/operations.md
├── render.yaml
└── .gitignore
```

## 📖 API Documentation

The backend auto-generates interactive Swagger docs. Once running, navigate to:

```
http://localhost:8000/docs
```

### Key Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/documents/upload` | Ingests and vectorizes CSV/TXT/PDF files in the background |
| `GET` | `/api/v1/system/status` | Returns comprehensive system metrics |
| `POST` | `/api/v1/chat/{session_id}/stream` | Opens an SSE stream for real-time AI inference |
| `POST` | `/api/v1/reports/generate/{document_id}` | Synthesizes a Business Executive PDF report |

## 🚀 Installation & Local Development

### 1. Clone the repository

```bash
git clone https://github.com/Kajal805-M/InsightForgeAI-Enterprise-Multi-Agent-RAG-Architecture.git
cd InsightForgeAI-Enterprise-Multi-Agent-RAG-Architecture
```

### 2. Configure environment

Create a root `.env` file and add your Gemini API key.

```bash
GEMINI_API_KEY=your-key
```

### 3. Run with Docker Compose (recommended)

```bash
docker compose up --build
```

The platform will be available at **`http://localhost`**. Docker Compose keeps
uploads in `backend/uploads` and stores SQLite metadata and Chroma embeddings
in the `rag_data` volume. Existing local development data is not copied into
that volume automatically.

## ☁️ Deployment Guide (Render.com)

This repository ships with a `render.yaml` Blueprint for 1-click cloud deployment.

1. Push the repo to GitHub.
2. Log into [Render](https://render.com) and create a **New Blueprint Instance**.
3. Select your repository. Render provisions one web service that serves the UI and API from the same origin.
4. Add your `GEMINI_API_KEY` to the Render Environment Variables dashboard.
5. Deploy and check the app URL and readiness endpoint using [operations.md](docs/operations.md).

The backend Blueprint uses Render's paid Starter plan because persistent disks are
not available on the Free plan. Its disk at `/app/data` holds uploads, SQLite
metadata, and Chroma embeddings. See [operations.md](docs/operations.md) for deployment checks, backups, and recovery.

## 🔮 Future Roadmap

- [ ] User authentication (OAuth2 / JWT)
- [ ] PostgreSQL support as a highly-concurrent alternative to SQLite
- [ ] Real-time WebSockets for multi-user collaborative chat
- [ ] Additional agent nodes (e.g., Code Execution Agent, Web Search Agent)


## 🤝 Contributing

Contributions are welcome! Please see [`CONTRIBUTING.md`](CONTRIBUTING.md) for code formatting standards and PR submission guidelines.

## 📄 License

This project is licensed under the **MIT License** — see the [`LICENSE`](LICENSE) file for details.

---

<div align="center">

Made by [Kajal805-M](https://github.com/Kajal805-M)

</div>
