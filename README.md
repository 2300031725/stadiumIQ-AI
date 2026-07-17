# StadiumIQ AI – GenAI Smart Stadium Assistant for FIFA World Cup 2026

StadiumIQ AI is a Generative AI-enabled smart assistant and command platform designed for the FIFA World Cup 2026. The solution enhances stadium operations and improves the experience of fans, organizers, volunteers, venue staff, and accessibility users.

## 📌 Challenge Vertical
**Vertical:** Challenge 4 – Smart Stadiums & Tournament Operations  
Develops logical decision support, real-time crowding simulation, and accessibility assistance to resolve key difficulties during large-scale tournament events.

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[React Client - Vite + Tailwind + Leaflet] <-->|HTTP / JSON| B[FastAPI Backend - Uvicorn]
    B <-->|Dual Repository| C[MongoDB / JSON Fallback Database]
    B <-->|LangChain Integration| D[AI Agent Core]
    D <-->|API Key / Offline Fallback| E[Ollama Gemma / OpenAI / Gemini / Offline Solver]
    B -->|Navigation Graph| F[ADA & Congestion Path Router]
```

---

## 🌟 Key Features

1. **AI Smart Assistant:** Supports natural language chats about stadium locations, food options, safety instructions, and accessibility guidelines.
2. **Intelligent Indoor Navigation:** Dynamically calculates routes. Bypasses stairs and redirects through ramps/elevators when "ADA Route" is toggled.
3. **Crowd Intelligence:** Simulates gate congestion, restroom queues, and parking spaces across different match stages:
   - **Pre-Match:** Heavy entrance gates and parking occupancy.
   - **During Match:** Busy food stalls and restrooms.
   - **Post-Match:** Dense gate exits and transit stations.
4. **Emergency Coordinator:** Recognizes emergency/medical inputs automatically, alerts the organizer dashboard, plots the incident on the Leaflet map, and provides safety advice.
5. **Volunteer Assistant:** Generates allocation updates advising coordinators where to reassign volunteers based on live queues and incidents.
6. **Organizer Dashboard:** Provides a command center console where coordinators see active incidents, assign volunteers, and view AI recommendations.
7. **Sustainability Assistant:** Calculates the carbon footprint offset of different transit methods (walking, metro, shuttle buses) compared to private vehicles.
8. **Multilingual AI & Accessibility:** Fully translates AI responses and controls into **English, Spanish, French, Arabic, and Hindi**, and incorporates text-to-speech audio outputs and voice recognition controls.

---

## 🛠️ Tech Stack
- **Frontend:** React, Vite, Tailwind CSS, Leaflet, Lucide React
- **Backend:** FastAPI, Python, Pydantic, PyTest, JWT, Bcrypt
- **AI/LLM:** LangChain, Gemini, OpenAI, Ollama (Gemma 4 support), Web Speech API
- **Database:** MongoDB (with an automatic JSON-file fallback for offline setup)

---

## 🚀 How to Run Locally

### Prerequisites
- **Node.js:** v18+ (tested on v24.14.0)
- **Python:** v3.10+ (tested on v3.14.5)

### Step 1: Clone and Set Up Configuration
Copy `.env.example` to `.env`:
```bash
copy .env.example .env
```
By default, `AI_PROVIDER=mock` and `MONGO_URI=mongodb://localhost:27017` are set. If MongoDB is offline, the app automatically runs on local JSON database files. If LLM keys are absent, the app operates on an offline semantic parser.

### Step 2: Start the Backend Server
```bash
cd backend
python -m pip install -r requirements.txt
python app/main.py
```
The FastAPI documentation will be available at `http://localhost:8000/docs`.

### Step 3: Run the Frontend
In a new terminal window:
```bash
cd frontend
npm install
npm run dev
```
The client dashboard will open at `http://localhost:5173`.

---

## 🐳 Docker Container Setup

To spin up the entire stack (FastAPI backend, React frontend served on Nginx, and MongoDB database) in a containerized environment, simply execute:
```bash
docker-compose up --build
```
- **Frontend:** Accessible at `http://localhost:3000`
- **Backend API:** Accessible at `http://localhost:8000`

---

## 🧪 Testing

The backend includes a Pytest suite checking the navigation routing constraints, prompt injection protections, and JWT login flows.
To run the automated tests:
```bash
cd backend
python -m pytest tests/
```

---

## 📝 Assumptions & Fallbacks
- **MongoDB:** Motor/Pymongo are configured. If connection fails, database calls fall back to a local JSON file storage system (`backend/data/`) to enable instant deployment.
- **LLM API Keys:** If no OpenAI or Gemini keys are set, the agent uses an offline local semantic matcher that responds to World Cup queries in five languages.
