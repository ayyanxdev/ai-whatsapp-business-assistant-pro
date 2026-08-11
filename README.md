# AI WhatsApp Business Assistant Pro

> A practical AI-powered business assistant for handling customer conversations, orders, bookings, payments, and business operations from one dashboard.

**AI WhatsApp Business Assistant Pro** is a full-stack business automation system designed for small businesses that receive customer inquiries through WhatsApp.

Instead of relying on manual replies and disconnected spreadsheets, the system provides a central workflow where customer conversations can lead to real business actions — such as creating an order, booking a service, tracking payment status, and updating business analytics.

The project is being developed with a strong focus on **real data, reliable backend workflows, and a clean business dashboard**.

---

## What It Does

The assistant is designed to understand everyday customer messages and connect those conversations to actual business operations.

For example, a customer can send:

> "Hi"

The assistant can respond naturally.

A customer can then ask:

> "Can you show me the menu?"

The system can provide the available products/services.

The customer can continue with:

> "I want 2 burgers and 1 pizza."

The system can process the order and store the resulting business data in SQLite.

The same order can then appear inside the business dashboard.

The owner can review the order, verify payment, and mark it as paid. Once payment is confirmed, the order can automatically move to the appropriate completed state and contribute to the relevant business analytics.

The goal is to make the workflow feel like a **real business assistant**, rather than a simple chatbot.

---

## Current Product Capabilities

### Customer Management

The system maintains customers using their business and phone information.

A returning customer should be recognized instead of creating a duplicate customer record for every message.

Customer relationships connect to:

* Conversations
* Orders
* Bookings
* Business

---

### AI Conversations

Incoming customer messages are processed through the AI layer.

The assistant is designed to recognize different types of customer requests, including:

* General questions
* Orders
* Bookings
* Business-related requests

Conversations and messages are stored so the business can review actual customer interactions later.

---

### Order Management

Orders are stored as real database records rather than frontend demo data.

The order workflow supports information such as:

* Order ID
* Customer
* Items
* Quantity
* Total amount
* Order status
* Payment status
* Created date/time

The dashboard provides an owner-facing workflow for reviewing orders and marking payments.

When an order is marked as paid, the system can update the order to the appropriate completed state.

---

### Booking Management

The booking system supports real database-backed bookings.

Bookings can contain:

* Customer
* Business
* Service
* Date
* Time
* Status
* Created date/time

The system also checks whether a requested booking slot is already occupied.

---

### Payment Tracking

Orders include payment status information.

The owner can review whether an order has been paid.

The intended workflow is:

```text
Order Created
      ↓
Payment Pending
      ↓
Owner Verifies Payment
      ↓
Mark Paid
      ↓
Order Completed
      ↓
Analytics Updated
```

This provides a practical bridge between customer ordering and actual business operations.

---

### Dashboard

The dashboard provides a central view of business activity.

It is designed to surface real information from the backend, including:

* Customers
* Conversations
* Orders
* Bookings
* Messages
* Business activity
* Analytics

The frontend does not act as the database.

---

### Analytics

Analytics are generated from actual business data.

For example, order activity can contribute to business-level statistics after the underlying order has been created and processed.

The purpose is to give the business owner a quick understanding of what is happening without manually calculating everything.

---

### Business Settings

Business information is stored through the backend rather than relying on browser-only storage.

The system is designed to support information such as:

* Business name
* Business type
* Phone
* Email
* WhatsApp number

---

# Architecture

The project follows a simple separation between customer communication, business logic, database storage, APIs, and the dashboard.

```text
Customer
   │
   │ WhatsApp Message
   ▼
WhatsApp Integration
   │
   ▼
FastAPI
   │
   ├── AI / Intent Detection
   │
   ├── Conversation Service
   │
   ├── Order Service
   │
   ├── Booking Service
   │
   └── Business Tools
   │
   ▼
SQLite
   │
   ├── Businesses
   ├── Customers
   ├── Conversations
   ├── Messages
   ├── Orders
   ├── Bookings
   ├── Services
   └── Availability
   │
   ▼
FastAPI API Endpoints
   │
   ▼
Business Dashboard
   │
   ├── Dashboard
   ├── Orders
   ├── Bookings
   ├── Customers
   ├── Conversations
   ├── Analytics
   └── Settings
```

### Single Source of Truth

SQLite is the source of truth for the current MVP.

The frontend should not create fake business records or maintain a separate local database.

The intended data flow is:

```text
SQLite
   ↓
FastAPI
   ↓
Frontend JavaScript
   ↓
Dashboard UI
```

This makes the system easier to reason about and reduces inconsistencies between what the backend knows and what the dashboard displays.

---

# Technology Stack

### Backend

* Python
* FastAPI
* SQLAlchemy
* SQLite
* Uvicorn

### AI Layer

* Groq API
* Intent detection
* AI tools
* Conversation processing

### Frontend

* HTML
* CSS
* JavaScript
* Responsive dashboard interface

### Testing

* Pytest
* FastAPI TestClient
* SQLite verification
* End-to-end integration tests

### Future Integration

* WhatsApp Cloud API
* Webhooks
* Real customer messaging

---

# Project Structure

```text
ai-whatsapp-business-assistant-M3/
│
├── app/
│   ├── ai/
│   │   ├── groq_client.py
│   │   ├── intent.py
│   │   ├── prompts.py
│   │   ├── schemas.py
│   │   └── tools.py
│   │
│   ├── api/
│   │   └── whatsapp.py
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py
│   │
│   ├── database/
│   │   ├── database.py
│   │   ├── models.py
│   │   └── seed.py
│   │
│   ├── services/
│   │   ├── booking_service.py
│   │   ├── conversation_service.py
│   │   ├── memory_service.py
│   │   └── order_service.py
│   │
│   ├── utils/
│   │   ├── auth.py
│   │   └── helpers.py
│   │
│   └── main.py
│
├── dashboard/
│   ├── __init__.py
│   └── auth.py
│
├── frontend/
│   ├── css/
│   │   └── dashboard.css
│   │
│   ├── js/
│   │   ├── analytics.js
│   │   ├── api.js
│   │   ├── app.js
│   │   ├── auth.js
│   │   ├── bookings.js
│   │   ├── config.js
│   │   ├── conversations.js
│   │   ├── customers.js
│   │   ├── dashboard.js
│   │   ├── orders.js
│   │   └── settings.js
│   │
│   ├── analytics.html
│   ├── bookings.html
│   ├── conversations.html
│   ├── customers.html
│   ├── dashboard.html
│   ├── login.html
│   ├── orders.html
│   └── settings.html
│
├── tests/
│   ├── test_ai.py
│   ├── test_dashboard_api.py
│   └── test_end_to_end_integration.py
│
├── .env.example
├── .gitignore
├── config.py
├── requirements.txt
├── structure.txt
└── README.md
```

---

# Database Model

The current database contains the main business entities required by the MVP.

```text
Business
   │
   ├── Customers
   │      ├── Conversations
   │      │      └── Messages
   │      │
   │      ├── Orders
   │      │
   │      └── Bookings
   │
   ├── Services
   │
   └── Availability
```

The main tables are:

```text
businesses
customers
conversations
messages
orders
bookings
services
availabilities
```

---

# API

The application exposes backend endpoints for the dashboard and customer communication workflows.

Examples include:

```text
GET  /api/dashboard/summary
GET  /api/orders
GET  /api/bookings
GET  /api/customers
GET  /api/conversations
GET  /api/analytics
GET  /api/settings
POST /api/settings

POST /api/whatsapp/message

GET  /api/whatsapp/conversations/{conversation_id}

PUT  /api/orders/{order_id}/pay
PUT  /api/orders/{order_id}/status
```

The exact API contract may evolve as the WhatsApp integration is added.

---

# Example Order Workflow

A customer message such as:

```text
I want a pizza
```

can follow this workflow:

```text
Customer Message
      ↓
Message Processing
      ↓
Intent Detection
      ↓
Order Intent
      ↓
Customer Lookup / Creation
      ↓
Product / Catalog Processing
      ↓
Order Creation
      ↓
SQLite
      ↓
GET /api/orders
      ↓
Orders Dashboard
```

The important distinction is that the system does not merely return:

```text
"Order created"
```

The order is intended to become a real database record that can be retrieved by the dashboard.

---

# Testing

The project includes automated tests covering the main application workflows.

The current stable checkpoint has been tested with:

```bash
pytest -v
```

The verified areas include:

* AI processing
* Order creation
* Booking creation
* Customer handling
* Dashboard APIs
* API/database integration
* Payment status handling
* Frontend order data compatibility

The current working version reached:

```text
29 / 29 tests passed
```

before beginning the next major integration stage.

---

# Local Development

## 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd ai-whatsapp-business-assistant-M3
```

## 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Configure environment variables

Create:

```text
.env
```

using:

```text
.env.example
```

Never commit real API keys or tokens to GitHub.

## 5. Start the application

```bash
uvicorn app.main:app --reload
```

The local application can then be accessed through the configured FastAPI frontend/API.

Swagger documentation is available at:

```text
/docs
```

For local development this is normally:

```text
http://127.0.0.1:8000/docs
```

---

# Development Philosophy

This project is intentionally being developed around a few important principles.

### Real data over demos

The dashboard should display real records created by the backend.

### Small changes over destructive rewrites

Existing working functionality should be preserved whenever possible.

### Database consistency

SQLite remains the source of truth for the MVP.

### Business usefulness

Features should solve an actual business problem rather than simply demonstrate an AI technique.

### Human customer experience

The eventual WhatsApp assistant should communicate naturally and guide customers through useful actions instead of behaving like a rigid command-based bot.

---

# Roadmap

## Phase 1 — Core Backend

* FastAPI application
* Database models
* SQLite persistence
* Business management
* Customer management
* Conversation management
* Order management
* Booking management

**Status: Completed**

---

## Phase 2 — AI Business Assistant

* AI message processing
* Intent detection
* Business tools
* Order handling
* Booking handling
* Conversation memory

**Status: Completed / integrated into current MVP**

---

## Phase 3 — Business Dashboard

* Authentication
* Dashboard
* Orders
* Bookings
* Customers
* Conversations
* Analytics
* Settings
* Payment tracking

**Status: Completed for the current MVP checkpoint**

---

## Phase 4 — WhatsApp Cloud API

The next major stage is connecting the system to real WhatsApp messaging.

The target workflow is:

```text
Real Customer
      ↓
WhatsApp
      ↓
Meta WhatsApp Cloud API
      ↓
Webhook
      ↓
FastAPI
      ↓
AI Assistant
      ↓
Business Tools
      ↓
SQLite
      ↓
Dashboard
```

The goal is for a real WhatsApp message to travel through the same business logic already tested locally.

Examples:

```text
"Hi"
```

→ natural greeting

```text
"Show me the menu"
```

→ available products/services

```text
"I want 2 burgers"
```

→ order workflow

```text
"How much is a burger?"
```

→ price/product information

```text
"Book a haircut tomorrow at 5"
```

→ booking workflow

The WhatsApp integration should extend the existing system rather than replace the backend architecture.

---

# Production Direction

The long-term goal is to evolve this MVP into a client-ready automation product for small businesses.

Potential use cases include:

* Restaurants
* Salons
* Clinics
* Service businesses
* Local stores
* Appointment-based businesses

The system can eventually be extended with:

* Real WhatsApp messaging
* Webhook processing
* Rich WhatsApp responses
* Product catalogs
* Automated order confirmations
* Booking confirmations
* Payment verification
* Customer follow-ups
* Business notifications
* Cloud deployment
* Production database
* Multi-business support
* Additional CRM integrations

---

# Client / Fiverr Positioning

The project is being developed as a practical business automation solution rather than a generic "AI chatbot."

The value proposition is:

> **AI-powered WhatsApp automation that connects customer conversations to real business operations.**

Instead of only answering questions, the system is designed to help businesses:

* Handle customer inquiries
* Capture orders
* Manage bookings
* Track customers
* Monitor conversations
* Verify payments
* View business analytics
* Reduce repetitive manual work

This makes the project suitable as the foundation for a professional freelance automation service.

---

# Security Notes

Never commit:

```text
.env
API keys
WhatsApp access tokens
private credentials
production secrets
```

The repository should contain `.env.example` instead.

The SQLite database is also intentionally excluded from GitHub through `.gitignore`.

A separate local backup should be maintained for the working database.

---

# Current Stable Checkpoint

This repository represents a stable development checkpoint before the real WhatsApp Cloud API integration.

The checkpoint includes:

```text
Backend              ✅
SQLite               ✅
SQLAlchemy           ✅
AI processing        ✅
Orders               ✅
Bookings             ✅
Customers            ✅
Conversations        ✅
Dashboard            ✅
Analytics            ✅
Settings             ✅
Payment tracking     ✅
Automated tests      ✅
Frontend integration ✅

Next major stage:
WhatsApp Cloud API
```

The intention is to preserve this version as a Git checkpoint before making further integration changes.

---

## License

This project is currently under private development.

Licensing and commercial distribution terms will be defined before public release.

---

## Author

**Ayyan Tech**

Building practical AI automation systems with Python, FastAPI, AI integrations, and modern business dashboards.
