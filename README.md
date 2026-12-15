<div align="center">

# LeadIntel AI

### Intelligent conversations. Structured insights. Automated business decisions.

A stateful AI agent workflow that transforms natural customer conversations into structured lead information and business qualification decisions.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Agent_Workflows-1C3C3C)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)

**AI workflow engineering · LLM integration · Full-stack development**

[Demo](#product-demo) · [Capabilities](#what-it-demonstrates) · [Architecture](#architecture) · [Run locally](#run-locally) · [Work with me](#work-with-me)

</div>

---

## Business problem

Businesses receive customer enquiries in natural language, but employees often need to manually collect requirements, organize information, ask follow-up questions and determine whether an enquiry meets business criteria.

LeadIntel AI demonstrates how a custom AI workflow can automate these steps. Real estate lead qualification is the example use case; the underlying engineering approach can be adapted to other business processes.

## Product demo

<!-- Replace this comment and the following placeholder with your recorded demo. For an animated GIF, use: ![LeadIntel AI demo](docs/media/demo.gif). For a video, upload it to GitHub or a video hosting service and add the resulting URL. -->

**Demo recording — coming soon.** The application can currently be run locally using the instructions below.

The landing page includes a replayable, scripted product demonstration. The interactive workspace is connected to the FastAPI chat endpoint and is designed to execute the actual agent workflow.

### Example conversation

| Customer message | Expected qualification |
| --- | --- |
| I want a 3 BHK apartment in Whitefield. | Collecting information |
| My budget is ₹85 lakhs. | Collecting information |
| I plan to purchase within two months. | Qualified |
| Actually, my budget is ₹30 lakhs. | Unqualified |
| I can increase my budget to ₹70 lakhs. | Qualified |

*Illustrative scenario using sample business rules. The latest browser integration has been tested with mocked responses; a live browser-to-LLM recording is pending.*

## What it demonstrates

| Capability | Business value |
| --- | --- |
| Multi-turn conversation memory | Retain customer requirements across interactions. |
| Structured LLM extraction | Convert free-form messages into validated data. |
| Missing-information handling | Ask relevant follow-up questions. |
| Requirement corrections | Update previously collected information when customers change their minds. |
| Deterministic qualification | Apply explicit business criteria instead of delegating decisions entirely to an LLM. |
| Stateful workflow orchestration | Separate processing into focused, maintainable nodes. |
| API integration | Connect the workflow to a custom application interface. |
| Responsive user interface | Provide an accessible desktop and mobile demonstration. |

## Architecture

```mermaid
flowchart TD
    UI[React workspace] -->|HTTP POST /api/v1/chat| API[FastAPI]
    API --> S[ChatService]
    S --> E[Extract information]
    E --> U[Update lead]
    U --> Q[Evaluate qualification]
    Q --> P[Prepare response context]
    P --> R[Generate response]
    R --> S
    S -->|JSON response| API
    API --> UI
    S -. Conversation ID / thread ID .-> M[(In-memory checkpoints)]
    E -. Structured extraction .-> L[OpenAI API]
    R -. Pending response generation .-> L
```

### Engineering decisions

- **LLM for language understanding, Python for decisions:** structured extraction is separated from deterministic qualification rules.
- **Stateful orchestration:** LangGraph coordinates five focused processing nodes and maintains conversation state using a thread ID.
- **Validated data contracts:** Pydantic schemas define lead information, extraction results and API requests and responses.
- **Controlled responses:** terminal qualification messages use deterministic response generation to reduce contradictions between the decision and the customer-facing message.
- **Separation of concerns:** frontend components, HTTP services, domain rules and agent orchestration have distinct responsibilities.
- **Server-side credentials:** the OpenAI API key stays in the backend environment, never in the browser.

## Technology stack

| Layer | Technology |
| --- | --- |
| Agent orchestration | LangGraph, LangChain |
| Language model | OpenAI API |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| Conversation state | LangGraph InMemorySaver |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Motion |
| Engineering quality | pytest, Ruff, mypy, ESLint, GitHub Actions |

## Project structure

```text
LeadIntel-AI/
├── app/
│   ├── agents/lead_qualification/  # Graph, nodes, state and prompts
│   ├── api/                       # HTTP endpoints
│   ├── core/                      # Configuration and runtime
│   ├── domain/leads/              # Lead entities and business rules
│   ├── schemas/                   # API contracts
│   └── services/                  # Conversation service
├── frontend/
│   └── src/
│       ├── components/            # Landing page and workspace UI
│       ├── pages/                 # Application routes
│       ├── services/              # API integration
│       └── types/                 # TypeScript contracts
├── tests/
└── pyproject.toml
```

## Run locally

Prerequisites: Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js compatible with the project's Vite version, npm, and an OpenAI API key for live conversations.

### 1. Clone the repository

```bash
git clone https://github.com/udaybhaskar717/LeadIntel-AI.git
cd LeadIntel-AI
uv sync --locked
```

### 2. Configure the backend

Create a `.env` file in the repository root:

```dotenv
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Never commit this file or expose the API key in screenshots or recordings. Live model calls may incur API charges.

### 3. Start the backend

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API documentation: http://127.0.0.1:8000/docs

### 4. Start the frontend

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open the URL printed by Vite (normally http://localhost:5173). Select **Live Demo** to open the workspace. The development proxy forwards API requests to FastAPI.

## API example

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"I want a 3 BHK apartment in Whitefield."}'
```

Example response (illustrative):

```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "What is your approximate budget?",
  "qualification_status": "pending"
}
```

Send the returned `conversation_id` with subsequent messages to continue the same conversation.

## Testing and quality checks

Backend:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest
```

Frontend (from `frontend/`):

```bash
npm run build
npm run lint
```

## Project status

This is an independent engineering portfolio prototype, not a production SaaS offering.

- Landing page and responsive workspace implemented.
- Frontend build, lint, mocked integration tests and development proxy verified by the developer.
- Live browser-to-LLM validation and recorded demo pending.
- The confirmed API exposes conversation responses and qualification status. Live extracted-field display and a dedicated architecture page are not confirmed complete.
- Conversation memory is in-process and resets when the backend restarts. Authentication, persistent storage, public hosting and production abuse controls are outside the current scope.

## Work with me

**Looking to automate a business workflow using AI?**

I am available for freelance projects involving:

- Custom AI agents and LangGraph workflows
- Customer enquiry handling and lead qualification
- Structured information extraction and conversational automation
- LLM-powered business process automation
- FastAPI backend development and React integration
- Agent workflow debugging, testing and evaluation

I can help translate your business requirements into a focused AI workflow, define the state and decision logic, integrate language models, and build an interactive proof of concept.

**G R Uday Kumar Reddy — Data Scientist & AI Engineer**

[GitHub profile](https://github.com/udaybhaskar717)

<!-- Add your preferred freelance profile or professional contact link here before publishing. -->
