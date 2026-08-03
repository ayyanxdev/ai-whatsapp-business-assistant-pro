# AI WhatsApp Business Assistant Pro

A modular MVP for a sellable AI-powered WhatsApp assistant for local businesses such as restaurants, salons, clinics, and shops.

## Features
- WhatsApp webhook handling
- Groq-based AI conversation flow
- Intent detection for orders and bookings
- SQLite + SQLAlchemy persistence
- Basic Streamlit dashboard
- Demo chat simulator for portfolio presentations

## Structure
- app/: FastAPI backend modules
- config/: app-wide settings and business configuration
- dashboard/: Streamlit admin dashboard
- demo/: demo simulator
- tests/: scaffolded test coverage

## Quick start
1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and update values.
4. Run the backend: `python run.py`
5. Run the dashboard: `streamlit run app/dashboard/app.py`

## Status
This is the initial scaffold for Phase 1 and part of Phase 2. The project is intentionally modular and ready for incremental feature development.
