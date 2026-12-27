# AI-Based Cyber Threat Detection and Real-Time Monitoring System

College mini project. All network data is **simulated**. No real network is scanned.

## Requirements
Python 3.10+ and Node.js 18+

## Setup (run from this folder)
    python -m venv venv
    venv\Scripts\activate          # Windows
    source venv/bin/activate       # Linux / macOS
    pip install -r requirements.txt
    python backend/check_env.py

Copy `.env.example` to `.env` and set SECRET_KEY. Generate one with:

    python -c "import secrets; print(secrets.token_hex(32))"

Create the admin account (there is no default password):

    python -m backend.create_admin

Run the tests:

    python -m unittest discover -s backend/tests -t .

## Train the model

    python -m backend.ai_engine.train

## Run
Terminal 1:

    uvicorn backend.main:app --reload

Terminal 2:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. You should see "Backend connected".

## Progress
- [x] Stage 1: project structure and configuration
- [x] Stage 2: database and authentication
- [x] Stage 3: ML detection engine
- [x] Stage 4: FastAPI backend
- [x] Stage 5: React dashboard
- [x] Stage 6: WebSocket monitoring
- [ ] Stage 7: Tamil support and reports
- [ ] Stage 8: full testing
