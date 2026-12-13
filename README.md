# Anonymous Group Chat

A lightweight, real-time anonymous group chat application built with **FastAPI (WebSockets)** for the backend and **plain HTML/CSS/JS** for the frontend.

## Architecture

- **Frontend (`frontend/`)**: Static HTML/CSS/JS with a clean, formal light-mode interface. Designed to be hosted publicly on **Amazon S3** behind **CloudFront CDN** (with `error.html` for redirects/fallback).
- **Backend (`backend/`)**: FastAPI WebSocket server packaged in **Docker** and deployed on **Amazon EC2**.
  - Assigns each connected user an ephemeral anonymous handle (`Anon-XXXX`) with no login or persistent user data.
  - Broadcasts messages and join/leave events in real time to all connected participants.
  - Exposes `/health` for container/load-balancer health checks and `/ws` for WebSockets.
- **CI/CD (`Jenkinsfile` + `.github/workflows/ci.yml`)**:
  - Jenkins pipeline using **SCM polling** (`H/5 * * * *`) to run tests, build the Docker image, sync static assets to S3 (plus CloudFront invalidation), and deploy the container to EC2.

## Local Development

### Option 1: Python + Static Server
```bash
# Terminal 1: Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
python -m http.server 8080
```
Open `http://localhost:8080` in multiple browser tabs to test anonymous group chat.

### Option 2: Docker Compose
```bash
docker compose up --build
```
- Frontend: `http://localhost:8080`
- Backend health check: `http://localhost:8000/health`

## Running Tests
```bash
cd backend
pytest -v
```

## AWS Deployment Summary

1. **S3 + CloudFront (Frontend)**:
   - Enable static website hosting on your S3 bucket (`index.html` and `error.html`).
   - Point a CloudFront distribution to the S3 bucket (configure custom error responses to redirect `403`/`404` to `/index.html` or `/error.html` as needed).
   - Set `window.CHAT_CONFIG.wsUrl` in `frontend/config.js` (or via Jenkins `WS_PUBLIC_URL`) to your EC2/CDN WebSocket endpoint (`wss://<domain>/ws` or `ws://<ec2-ip>:8000/ws`).
2. **EC2 + Docker (Backend)**:
   - Open inbound TCP port `8000` (or `443` via Nginx/ALB TLS termination) in the EC2 Security Group.
   - Run the Docker container on EC2 (`docker run -d -p 8000:8000 anon-group-chat:latest`).
3. **Jenkins CI/CD**:
   - Create a Pipeline job pointing to your GitHub repository using `Jenkinsfile`.
   - Configure environment variables (`S3_BUCKET`, `CLOUDFRONT_DISTRIBUTION_ID`, `EC2_HOST`, `EC2_USER`, `WS_PUBLIC_URL`, `AWS_REGION`) and an SSH credential with ID `ec2-ssh-key`.
