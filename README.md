<div align="center">

# LeadIntel AI

### Turn customer conversations into actionable business intelligence.

**A portfolio project showcasing custom AI agents, reliable business rules, and full-stack engineering.**

![AI Agents](https://img.shields.io/badge/AI_AGENTS-LangGraph-6366F1?style=for-the-badge)
![Backend](https://img.shields.io/badge/BACKEND-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Frontend](https://img.shields.io/badge/FRONTEND-React-2563EB?style=for-the-badge&logo=react&logoColor=white)
![Validation](https://img.shields.io/badge/VALIDATION-Pydantic-E11D48?style=for-the-badge)

**Have a workflow you'd like to automate?**

[Let's connect on GitHub →](https://github.com/udaybhaskar717)

[Explore the demo](#-see-it-in-action) · [Business capabilities](#-built-for-real-business-workflows) · [Architecture](#-how-it-works) · [Run locally](#-run-it-locally) · [Work with me](#-work-with-me)

</div>

---

## ✨ The idea

Customer enquiries arrive as conversations—not neatly organized database records. Teams often spend valuable time collecting missing details, interpreting changes, and deciding what to do next.

**LeadIntel AI demonstrates a different approach:** an AI-assisted workflow that understands messages, maintains context, structures customer information, and applies explicit qualification rules.

> **The example:** a real estate assistant collects a customer's property requirements and budget, then reassesses the lead when those requirements change.
>
> **The opportunity:** the same engineering approach can be adapted to other enquiry-handling and information-gathering workflows.

## 🎬 See it in action

| 💬 Conversation | 🧠 Intelligence | 🎯 Decision |
| --- | --- | --- |
| A customer describes what they need in natural language. | The agent extracts and retains structured details across turns. | Business rules assess the lead and explain any mismatch. |

The landing page includes a **scripted, replayable showcase**. The interactive workspace is connected to the FastAPI chat endpoint and displays the accumulated lead information and qualification result.

<details>
<summary><strong>See an illustrative conversation</strong></summary>
<br>

| Customer message | Expected result |
| --- | --- |
| I want a 3 BHK apartment in Whitefield. | 🟡 Collecting information |
| My budget is ₹85 lakhs. | 🟡 Collecting information |
| I plan to purchase within two months. | 🟢 Qualified |
| Actually, my budget is ₹30 lakhs. | 🔴 Unqualified |
| I can increase my budget to ₹70 lakhs. | 🟢 Qualified again |

These are illustrative expectations under the sample business rules. Browser integration and the five-turn workflow have been tested with mocked model responses; live browser-to-LLM validation and a recorded demo are still pending.

</details>

## 💡 Built for real business workflows

| Capability | What it demonstrates |
| --- | --- |
| 💬 **Context-aware conversations** | Retain customer details across multiple messages. |
| 🧾 **Structured data extraction** | Transform free-form text into validated information that applications can use. |
| 🔄 **Corrections and reassessment** | Update requirements and evaluate the latest information. |
| 🎯 **Deterministic decisions** | Apply explicit business criteria rather than relying on an LLM to make qualification decisions. |
| 🔍 **Visible lead intelligence** | Show collected fields, completeness, qualification status, and reasons. |
| 🔌 **API-first integration** | Connect a React experience to a validated FastAPI backend. |

## 🏗️ How it works

```mermaid
flowchart LR
    U[Customer] --> UI[React workspace]
    UI -->|Chat request| API[FastAPI]
    API --> E[Extract information]
    E --> L[Update lead]
    L --> Q[Apply business rules]
    Q --> R[Prepare and generate response]
    R --> API
    API -->|Response and lead data| UI
    E -.-> M[OpenAI API]
    R -.-> M
    API -.-> S[(In-memory conversation state)]

    classDef interface fill:#312e81,stroke:#818cf8,color:#fff
    classDef agent fill:#164e63,stroke:#22d3ee,color:#fff
    classDef decision fill:#064e3b,stroke:#34d399,color:#fff
    class U,UI interface
    class API,E,L,R,M,S agent
    class Q decision
```

- **Language understanding:** structured extraction interprets the customer's latest message in context.
- **Business logic:** Python rules make the qualification decision independently of the language model.
- **Conversation memory:** LangGraph uses a conversation ID to maintain state across turns.
- **Controlled responses:** qualified and unqualified responses are generated deterministically; pending conversations can use the language model.
- **Server-side credentials:** the OpenAI API key stays in the backend environment, not the browser.

## 🧰 Technology stack

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Agent_Workflows-0F766E?style=flat-square)
![OpenAI](https://img.shields.io/badge/OpenAI-LLM_Integration-475569?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-UI-2563EB?style=flat-square&logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-Types-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-Styling-0891B2?style=flat-square&logo=tailwindcss&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-Validation-E11D48?style=flat-square)

**Quality and testing:** pytest · Ruff · mypy · Oxlint · GitHub Actions

## 🚀 Run it locally

**You'll need:** Python 3.12+, [uv](https://docs.astral.sh/uv/), npm, a Node.js version compatible with the project's Vite version, and an OpenAI API key for live conversations.

### 1. Get the project

```bash
git clone https://github.com/udaybhaskar717/LeadIntel-AI.git
cd LeadIntel-AI
uv sync --locked
```

### 2. Configure and start the backend

Create a `.env` file in the repository root:

```dotenv
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Keep the key private and never commit `.env`. Live model calls may incur API charges.

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 3. Start the frontend

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the URL printed by Vite (normally [http://localhost:5173](http://localhost:5173)), then select **Live Demo**. Use fictional customer information.

The Vite development server proxies `/api` requests to the backend. Production hosting needs its own API routing.

<details>
<summary><strong>API request and response example</strong></summary>
<br>

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"I want a 3 BHK apartment in Whitefield."}'
```

Illustrative response:

```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "What is your approximate budget?",
  "qualification_status": "pending",
  "lead_information": {
    "requirement": "3 BHK apartment",
    "budget": null,
    "currency": null,
    "location": "Whitefield",
    "timeline_days": null
  },
  "missing_fields": ["budget", "currency", "timeline_days"],
  "qualification_reasons": []
}
```

Send the returned `conversation_id` with the next message to continue the conversation. The response is illustrative; extraction and generated wording may vary.

</details>

## 🧪 Testing and evaluation

```bash
# Backend, from the repository root
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest

# Frontend
cd frontend
npm run build
npm run lint
npm test
```

Frontend tests require Node.js 22.6 or newer for built-in TypeScript support. See [frontend/README.md](frontend/README.md) for frontend setup details.

<details>
<summary><strong>Evaluation datasets</strong></summary>
<br>

Generate the validated smoke, full, and regression datasets without calling an LLM:

```bash
uv run python -m evaluations.build_datasets
```

Load a suite with `evaluations.loader.load_suite("smoke")`, `"full"`, or `"regression"`.

</details>

## 📌 Project status

This is an **independent portfolio prototype**, not a production SaaS product.

- ✅ Landing page, interactive workspace, and API integration implemented.
- ✅ Lead fields and qualification changes verified with mocked model responses.
- 🔜 Live browser-to-LLM validation, demo recording, and architecture visualization.
- ⚠️ Conversation state is held in memory and resets when the backend restarts. Authentication, persistent storage, public hosting, and production abuse controls are outside the current scope.

## 🤝 Work with me

### Have a repetitive workflow that could work smarter?

I'm available for freelance projects involving:

- **Custom AI agents** and LangGraph workflows
- **Customer enquiry handling** and lead qualification
- **Structured extraction** from natural language
- **FastAPI and React integration** for AI-powered applications
- **Agent testing and evaluation** for more dependable workflows

I can help turn a business problem into a focused proof of concept—from defining the workflow and data contracts to building an interactive interface.

**G R Uday Kumar Reddy · Data Scientist & AI Engineer**

➡️ **[Visit my GitHub profile to connect](https://github.com/udaybhaskar717)**

---

<div align="center">

Built to demonstrate thoughtful AI engineering—not just another chatbot.

</div>
