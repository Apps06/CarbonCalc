# CarbonCalc Deployment Architecture & Guide

> **Phase 2 Productionization & Live Deployment Specification**  
> **Course:** MLOps Lab / Capstone Evaluation, RV College of Engineering  
> **Target Audience:** Professors, Technical Evaluators, Industry Reviewers, and Peer Developers

---

## 1. Executive Summary: Where and How We Deploy

To satisfy the Phase 2 requirements (*"FastAPI inference service; Docker containerization; CI/CD; deployment; live access on evaluators' devices"*), CarbonCalc supports a **dual-tier deployment architecture**:

```mermaid
flowchart TD
    subgraph Tier1["Tier 1: Live Presentation & Viva Demo (Instant, Zero Lag)"]
        A1[FastAPI Server on 0.0.0.0:8000] -->|Campus Wi-Fi / Hotspot| B1["Local LAN: http://10.201.14.32:8000\n(Phone, Tablet, Laptop)"]
        A1 -->|ngrok Secure Tunnel| B2["Public HTTPS: https://*.ngrok-free.app\n(4G/5G Cellular Data via Dynamic QR Code)"]
    end

    subgraph Tier2["Tier 2: Permanent Cloud Production (24/7 Global URL)"]
        GitRepo[GitHub: aryawadhwa/MLops-tutorial] -->|Webhook Push to main| CI[GitHub Actions CI/CD Pipeline\n32 Tests + Docker Build]
        CI -->|Automated Trigger| Render["Render.com (Free Tier, Singapore Region)\nhttps://carboncalc-mlops.onrender.com"]
        CI -.->|Optional Mirror| HF["Hugging Face Spaces (ML Showcase)\nhttps://huggingface.co/spaces/*/carboncalc"]
    end
```

---

## 2. Deployment Options Breakdown

| Platform / Method | Cost | Setup Time | Public URL? | Best For |
| :--- | :---: | :---: | :---: | :--- |
| **1. Render.com (Recommended Cloud)** | **₹0 (Free Forever)** | **2 minutes** | Yes (`.onrender.com`) | **Permanent portfolio & project link** for evaluators to grade anytime |
| **2. ngrok Secure HTTPS Tunnel** | **₹0 (Free)** | **10 seconds** | Yes (`.ngrok-free.app`) | **Live in-person Viva & demonstration** on evaluators' phones via QR code |
| **3. Local Campus Wi-Fi / Hotspot** | **₹0** | **0 seconds** | LAN Only (`10.201.14.32`) | Fallback if mobile data is weak in the classroom |
| **4. Hugging Face Spaces** | **₹0 (16GB RAM)** | **3 minutes** | Yes (`hf.space`) | Academic AI/ML community standard showcase |

---

## 3. Option 1: Permanent 24/7 Cloud Deployment on Render (Recommended)

Render provides a zero-cost, persistent cloud environment with native Docker container execution and automated deployment from GitHub.

### Why Render?
- **Zero Cost:** Free Web Service tier (750 free hours/month).
- **Automated CI/CD:** Every time a PR is merged into `main`, Render pulls the latest image and deploys with zero downtime.
- **Singapore Region:** Choosing the Singapore region ensures **<50ms latency** from Bangalore and Indian universities.
- **Health Checks:** Native integration with `/health` ensuring traffic only routes to healthy containers.

### Step-by-Step Setup (2 Minutes):
1. Go to [https://render.com](https://render.com) and sign in with GitHub (`aryawadhwa`).
2. Click **New +** $\rightarrow$ **Web Service**.
3. Select the repository **`MLops-tutorial`** (or `aryawadhwa/MLops-tutorial`).
4. Render will automatically detect the [render.yaml](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/render.yaml) file or select:
   - **Language / Environment:** `Docker`
   - **Region:** `Singapore (Southeast Asia)`
   - **Branch:** `main`
   - **Plan:** `Free`
5. Click **Deploy Web Service**.
6. Render builds the Docker container and assigns a permanent HTTPS URL:
   ```
   https://carboncalc-mlops.onrender.com
   ```
7. Paste this URL into your GitHub README and Phase 2 project submission form!

---

## 4. Option 2: Live In-Person Viva Demo via ngrok (Instant HTTPS)

For the live demonstration during viva or evaluation, evaluators want to open the UI immediately on their own personal smartphones (iPhone / Android) over their cellular connection (Airtel, Jio, Vi).

### Step-by-Step Execution:
1. Ensure the CarbonCalc server is running:
   ```bash
   python3 run.py
   # Or using Makefile:
   make run
   ```
2. In a second terminal tab, launch the authenticated ngrok tunnel:
   ```bash
   ngrok http 8000
   ```
3. ngrok outputs a live HTTPS URL:
   ```
   Forwarding   https://a1b2-c3d4-e5f6.ngrok-free.app -> http://localhost:8000
   ```
4. Open the application on your laptop (`http://localhost:8000`).
5. Click the top-right button **"📱 Open on Phone"**.
6. A modal displays a dynamic, high-contrast QR code pointing to your active live URL.
7. Ask the professor or evaluator:
   > *"Sir/Ma'am, please scan this QR code with your phone camera to test live smart-meter forecasting and statutory Indian tariff estimation on your own device."*

---

## 5. Option 3: Local Campus Wi-Fi / Hotspot Access

If internet connectivity is restricted or classroom firewalls block external tunnels:
1. Connect your laptop and the evaluator's device (phone/tablet) to the same Wi-Fi network (or turn on your phone's personal hotspot and connect your laptop to it).
2. The server binds to `0.0.0.0:8000`, making it accessible across the subnet.
3. Your local IP address is displayed directly in the server console:
   ```
   http://10.201.14.32:8000
   ```
4. Evaluators enter `http://10.201.14.32:8000` into Chrome/Safari on their phone to interact with the full dashboard.

---

## 6. Option 4: Hugging Face Spaces (Academic ML Showcase)

Hugging Face Spaces is widely recognized by AI/ML professors.
1. Create a free account at [huggingface.co](https://huggingface.co).
2. Click **New Space** $\rightarrow$ Name: `carboncalc`.
3. Select **Docker** (Blank) $\rightarrow$ Free CPU tier (2 vCPU, 16 GB RAM).
4. Add the GitHub repository as a remote or push files:
   ```bash
   git remote add space https://huggingface.co/spaces/<username>/carboncalc
   git push space main
   ```
5. Hugging Face builds the Docker container and serves it with built-in HTTPS.

---

## 7. Verification Checklist Before Presenting to Evaluators

- [x] **FastAPI Health:** `curl http://localhost:8000/health` returns `status: healthy` and `champion_model: Ridge Regression`.
- [x] **OpenAPI Documentation:** Interactive Swagger docs live at `/docs`.
- [x] **Statutory Indian Citations:** Dedicated `/api/citations` endpoint and modal verifying Central Electricity Authority (0.716 kg/kWh) and Forest Survey of India standards.
- [x] **Responsive Mobile Layout:** Flexbox and grid tested across iOS Safari, Android Chrome, and desktop screens.
- [x] **Automated CI/CD:** GitHub Actions workflow passing 100% (32 unit, integration, and risk-gate tests + Docker build).

