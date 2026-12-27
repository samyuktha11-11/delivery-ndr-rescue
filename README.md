## Current scope
Rule-based chat and dashboard on sample data. TMS write-back, evaluation test hooks and human takeover are not yet implemented.

# Delivery NDR Rescue

A FastAPI academic/demo application for monitoring Non-Delivery Reports (NDRs) and recording customer recovery preferences.

## Features

- Responsive browser dashboard with open/closed NDR filters and summary cards.
- Fictional sample shipment records for demonstrations.
- Customer recovery conversations in English, Hindi, Telugu and Tamil.
- Recovery choices: reschedule, address correction, prepaid-payment query, cancellation/refusal and STOP.
- Conversation history endpoints, health check and assistant readiness endpoint.
- Optional TMS read integration through `backend/tms_client.py`.

## Important demo limitations

- `TMS_MODE=demo` is the default. Demo records are fictional.
- Conversations are simulated. The app does **not** send SMS/WhatsApp messages, collect payments, change courier addresses or schedule real deliveries.
- Recovery choices are recorded for review only; they are not confirmed carrier actions.
- Conversations are stored in memory and cleared when the server restarts.
- The assistant uses deterministic rules and templates. No OpenAI API key, paid credits or OpenAI SDK is required.
- Confirm TMS endpoint paths, authentication and response schema with your provider before enabling `TMS_MODE=tms`.

## Windows PowerShell setup

Open VS Code in the project root (the folder containing `backend`, `tests` and `requirements.txt`).

```powershell
py -3.12 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Keep `TMS_MODE=demo` in `.env` for your demonstration. No API credentials are required.

Start the server from the project root:

```powershell
python -m uvicorn backend.main:app --reload
```

Keep the terminal open, then visit:

- Dashboard: http://127.0.0.1:8000/
- Swagger docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health
- NDR list: http://127.0.0.1:8000/api/ndr?status=open
- Dashboard summary: http://127.0.0.1:8000/api/summary
- Assistant status: http://127.0.0.1:8000/api/ai-status
- Assistant test: http://127.0.0.1:8000/ai-test

If the browser shows `ERR_CONNECTION_REFUSED`, start the server in VS Code. Keep the terminal open while testing.

## Demo walkthrough

1. Open the dashboard and view open/closed NDR records.
2. Click **Recover** beside a record, or enter a shipment ID and customer name.
3. Select English, Hindi, Telugu or Tamil and click **Start conversation**.
4. Test `RESCHEDULE`, `ADDRESS`, `PREPAID`, `CANCEL` and `STOP`.
5. After `ADDRESS`, send the corrected address as the next message. It is recorded for review only.
6. After `STOP`, the conversation is opted out and further messages are rejected.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/health` | Health check |
| GET | `/api/ndr` | List NDR records (`status`, `page`, `page_size`) |
| GET | `/api/summary` | Demo dashboard counts |
| GET | `/api/ai-status` | Assistant mode and paid-AI requirement |
| GET | `/ai-test` | Assistant readiness check |
| POST | `/api/chat/start` | Start a recovery conversation |
| POST | `/api/chat/{conversation_id}/message` | Submit a customer message |
| GET | `/api/chat` | List in-memory conversations |
| GET | `/api/chat/{conversation_id}` | Retrieve conversation history |

## Tests

```powershell
python -m pytest -q
```

Tests cover dashboard and health routes, demo NDR pagination, rescheduling, address submission, STOP opt-out and Telugu greeting.

## Project structure

```text
delivery_ndr_rescue/
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── tms_client.py
│   ├── conversation.py
│   └── static/index.html
├── tests/test_api.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Before real deployment

Add authentication and role-based access, persistent database storage, audit logs, consent controls, rate limiting, encryption and secure secret management. Verify TMS read/write contracts and add real integration tests. Never store payment card data, CVVs, passwords or OTPs.
