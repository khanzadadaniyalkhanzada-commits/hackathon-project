# 🏙️ AI Smart Civic Services

**An end-to-end AI-powered civic complaint & service-management platform.**
Citizens report local problems in plain language; the system uses AI to
**understand, classify, prioritize, summarize and route** each complaint to the
right department, and gives service teams a live analytics dashboard.

> **Hackathon:** SMIT — AI Smart Civic Services (Problem-Solving Hackathon)
> **Benchmark:** **Batch 5 — Object-Oriented Programming (OOP)**
> **Stack:** Python · Flask · scikit-learn · SQLite · HTML/CSS/JS

---

## 1. The Civic Problem

Citizens regularly face local infrastructure problems — broken streetlights,
water leaks, overflowing garbage, damaged roads, drainage/sewage overflow,
electrical hazards and unsafe public areas. Reporting is fragmented and service
teams struggle to know **which complaint is urgent** and **which department**
should handle it.

**Our solution turns an unstructured citizen complaint into structured,
actionable information** — automatically.

| User | Pain point | What our app does |
|------|-----------|-------------------|
| **Citizen** | "Where do I report this? Will anyone act?" | One simple form; instant AI feedback + tracking ID |
| **Service team** | "Which of 100s of complaints is urgent?" | AI category + priority + department + dashboard |

---

## 2. The Mandatory AI Feature

AI is the **core** of this project, wrapped in a single OOP class — `AIAnalyzer`.

| | |
|---|---|
| **AI receives** | Raw complaint text (a string) |
| **AI does** | 2 trained **TF-IDF + Logistic Regression** models → **Category** and **Priority**, plus an extractive **summary** generator |
| **AI returns** | `{ category, priority, summary, confidence, department }` |
| **Limitations** | Trained on a small **synthetic civic dataset** (420 labeled examples). It recognises common civic vocabulary; unusual or non-civic phrasing may be misclassified. A **confidence score** is returned so low-confidence predictions can be flagged. |

**Categories:** Road · Water · Waste · Electricity · Drainage · Safety · Other
**Priorities:** Critical · High · Medium · Low

> Why a self-contained scikit-learn model (not an external LLM API)?
> - **No API key** to leak (a submission rule) and **no per-call cost**
> - **Works offline** → the deployed demo never breaks
> - **Explainable & reproducible** → we can show exactly why it predicts a label

---

## 3. Example User Journey

A citizen reports:
> *"There is a large water leak near the main road and traffic is becoming difficult."*

| Step | System behavior |
|------|-----------------|
| 1. Submit | Citizen enters complaint + location |
| 2. Analyze | `AIAnalyzer.analyze()` reads the text |
| 3. Classify | Category → **Water** |
| 4. Prioritize | Priority → **High** |
| 5. Summarize | *"Dispatch a team immediately. Water issue reported: … Route to Water & Sanitation Department."* |
| 6. Store | Saved in SQLite with all fields |
| 7. Manage | Admin views, filters, and updates status |
| 8. Analyze | Dashboard shows live statistics |

---

## 4. Object-Oriented Architecture (Batch-5 focus)

Every core responsibility is a class. A complaint flows **through objects**, not
through one big script — the AI output becomes part of the object's state.

```
Citizen / Admin UI  (HTML · CSS · JS)
          │  HTTP/JSON
          ▼
     Flask API   (app.py)         ← thin web layer only
          │
          ▼
  ComplaintManager                ← business logic / orchestration
   ├── AIAnalyzer                 ← THE AI (category + priority + summary)
   ├── DatabaseManager            ← the only class that touches SQLite
   └── Complaint / Citizen /      ← domain entities (encapsulated state)
       Department
          │
          ▼
   StatisticsService              ← dashboard analytics
```

### Classes

| Class | File | Responsibility | OOP concepts shown |
|-------|------|----------------|--------------------|
| `Person` → `Citizen` | `src/models.py` | Who reports a complaint | **Inheritance**, method override |
| `Department` | `src/models.py` | Category → team mapping | Class attribute, **factory classmethod** |
| `Complaint` | `src/models.py` | Central entity | **Encapsulation** (properties), controlled mutation, serialization |
| `AIAnalyzer` | `src/ai_analyzer.py` | AI classification, priority, summary | Loads models once, single `analyze()` API |
| `CivicAssistant` | `src/assistant.py` | NL chatbot over the complaint data (intent detection + retrieval) | Composition, reuses services |
| `DatabaseManager` | `src/database_manager.py` | SQLite persistence | **Single Responsibility** |
| `NotificationManager` | `src/notification_manager.py` | Records/sends notifications (activity feed) | **Single Responsibility** |
| `AuthManager` | `src/auth_manager.py` | Citizen sign-up / login (hashed passwords) | **Single Responsibility**, encapsulation |
| `ComplaintManager` | `src/complaint_manager.py` | End-to-end workflow | **Dependency injection**, composition |
| `StatisticsService` | `src/analytics.py` | Metrics & distributions | Pure computation, no side effects |

### Reference flow

```
Complaint text → preprocessing (TF-IDF) → model/API → category + priority + summary
              → stored in SQLite → administrator dashboard
```

---

## 5. Data Model

| Field | Description |
|-------|-------------|
| `id` | Unique complaint identifier (e.g. `CMP-2B2B1413`) |
| `description` | Citizen's complaint text |
| `location` | Where the problem is |
| `citizen_name` / `citizen_contact` | Reporter details (optional) |
| `date` | Submission date/time |
| `category` | **AI** classification |
| `priority` | **AI** priority level |
| `summary` | **AI** actionable summary |
| `assigned_department` | Derived from category |
| `confidence` | **AI** confidence score (0–1) |
| `status` | Open / Assigned / In Progress / Resolved |

---

## 6. Features

- 🔐 **Citizen accounts** — secure sign-up / log-in (passwords hashed with scrypt); **login is required to submit a complaint**, and the complaint is filed under the account's identity
- 📝 **Citizen portal** — submit a complaint, get an instant AI analysis + tracking ID
- 🤖 **Genuine AI** — category + priority + actionable summary + confidence
- 💬 **AI Civic Assistant** — a chatbot that answers natural-language questions about
  the complaint data (*"how many critical complaints?"*, *"status of CMP-1234"*)
- 📷 **Photo upload** — citizens can attach a photo of the problem; shown to the service team
- 🔔 **Recent Activity feed** — live notifications (new complaints, status changes) via `NotificationManager`
- 🏢 **Auto-routing** — each complaint is assigned to the correct department
- 📊 **Admin dashboard** — KPIs, category/priority/status charts, resolution rate
- 🔍 **Search & filters** — by text, category, priority, status
- 🔄 **Status management** — update complaint status inline
- 🛡️ **Error handling** — invalid input, empty fields, and AI/DB failures handled gracefully
- 🚀 **Deploy-ready** — Procfile + render.yaml, auto-trains model on first boot

---

## 7. Run Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Train the AI models (creates models/*.pkl)
python train_model.py

# 3. (optional) Seed demo complaints for a lively dashboard
python seed_data.py

# 4. Start the app
python app.py
```

Open **http://localhost:5000** (citizen) and **http://localhost:5000/admin** (dashboard).

> The app **auto-trains** the models on first startup if `models/*.pkl` are missing,
> so step 2 is optional.

---

## 8. Deploy (Render — free)

1. Push this repo to **GitHub**.
2. On [render.com](https://render.com): **New +** → **Blueprint** → select the repo
   (it reads `render.yaml` automatically).
3. Render runs `pip install -r requirements.txt && python train_model.py`, then
   `gunicorn app:app`. Your public URL is ready in ~2–3 minutes.

*(Alternatives: Railway, PythonAnywhere — the `Procfile` works there too.)*

**Security:** no API keys or secrets are used or stored, so nothing sensitive is
committed to GitHub.

---

## 9. AI Testing Evidence

Real inputs and the AI's structured output (from `train_model.py` sanity check
and live API tests):

| Complaint text | Category | Priority | Correct? |
|----------------|----------|----------|----------|
| "A live electric wire has fallen on the road, this is an emergency!" | Electricity | Critical | ✅ |
| "The garbage bin near the park is overflowing, please clean it soon." | Waste | Medium | ✅ |
| "There is a small pothole, fix it whenever convenient." | Road | Low | ✅ |
| "A transformer near the hospital is sparking badly … someone could get electrocuted" | Electricity | Critical | ✅ |
| "Sewage is overflowing onto the street and dirty water is entering homes" | Drainage | Critical | ✅ |

**Held-out test accuracy:** Category ~100%, Priority ~100% on the synthetic
split. **Honest note:** this dataset is cleanly separable, so real-world,
free-form complaints will be lower — the returned **confidence score** helps the
team spot uncertain predictions. This is a deliberate, explainable model rather
than a black box.

---

## 10. Project Structure

```
hackathon-project/
├── app.py                     # Flask API + routes (thin web layer)
├── train_model.py             # trains & saves the two AI models
├── seed_data.py               # demo data seeder
├── requirements.txt
├── Procfile / render.yaml     # deployment
├── data/
│   └── dataset.py             # synthetic labeled dataset generator
├── src/                       # OOP core
│   ├── models.py              # Person, Citizen, Department, Complaint
│   ├── ai_analyzer.py         # AIAnalyzer (the AI)
│   ├── assistant.py           # CivicAssistant (AI chatbot)
│   ├── database_manager.py    # DatabaseManager (SQLite)
│   ├── auth_manager.py        # AuthManager (accounts, hashed passwords)
│   ├── notification_manager.py# NotificationManager (activity feed)
│   ├── complaint_manager.py   # ComplaintManager (workflow)
│   └── analytics.py           # StatisticsService
├── templates/                 # index.html (citizen), admin.html, about.html
├── static/                    # style.css, citizen.js, admin.js, chat.js
└── models/                    # trained *.pkl (generated)
```

---

## 11. Demo Checklist

- [x] Explain the civic problem & target users
- [x] Submit a live complaint
- [x] Show AI classification + priority + summary
- [x] Show the stored complaint + AI output
- [x] Demonstrate admin management (status update)
- [x] Demonstrate search & filtering
- [x] Show statistics & dashboard insights
- [x] Explain the AI technology & limitations
- [ ] Demonstrate the deployed public URL *(deploy on Render — §8)*

---

*Built for the SMIT AI Smart Civic Services Hackathon — Batch 5 (OOP).*
