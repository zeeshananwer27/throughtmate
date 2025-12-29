# ThoughtMate Docker Deployment

This folder contains the complete Docker setup for running ThoughtMate with all its components.

## 🚀 Quick Start

### Prerequisites
- Docker Desktop installed and running
- Docker Compose installed

### Starting the Application

1. **Navigate to this directory:**
   ```bash
   cd docker-deployment
   ```

2. **Start all services:**
   ```bash
   docker-compose up -d
   ```

3. **Initialize the database (first time only):**
   ```bash
   docker-compose exec backend python init_database.py
   ```

4. **Access the application:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - PostgreSQL: localhost:5433

### Stopping the Application

```bash
docker-compose down
```

To also remove volumes (database data):
```bash
docker-compose down -v
```

## 📦 Services

### PostgreSQL (pgvector)
- **Port:** 5433 (host) → 5432 (container)
- **Image:** pgvector/pgvector:0.8.1-pg18-trixie
- **Database:** thought_mate
- **User:** postgres
- **Password:** postgres

### Backend (FastAPI)
- **Port:** 8000
- **Framework:** FastAPI + SQLAlchemy
- **Hot Reload:** Enabled in development mode

### Frontend (Next.js)
- **Port:** 3000
- **Framework:** Next.js 16
- **React:** 19.2.0

## 🔧 Configuration

### Environment Variables
Edit the `.env` file to configure:
- Database connection strings
- OpenAI API key
- JWT secrets
- Application settings

### Database Connection
The services use Docker network hostnames:
- From backend to postgres: `postgres:5432`
- From host machine: `localhost:5433`

## 🛠️ Useful Commands

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f postgres
```

### Restart a Service
```bash
docker-compose restart backend
docker-compose restart frontend
```

### Rebuild a Service
```bash
docker-compose up -d --build backend
```

### Access Container Shell
```bash
# Backend
docker-compose exec backend bash

# Frontend
docker-compose exec frontend sh

# PostgreSQL
docker-compose exec postgres psql -U postgres -d thought_mate
```

### Run Database Migrations
```bash
docker-compose exec backend python init_database.py
```

### Check Service Health
```bash
docker-compose ps
```

## 📝 Notes

- The database data persists in a Docker volume named `postgres_data`
- Frontend and backend source code is mounted as volumes for hot reload
- Health checks are configured for all services
- PostgreSQL runs on port 5433 to avoid conflicts with local installations

## 🐛 Troubleshooting

### Container won't start
```bash
docker-compose logs <service-name>
```

### Database connection issues
1. Check if postgres is healthy: `docker-compose ps`
2. Verify connection strings in `.env`
3. Ensure postgres is fully started before backend

### Frontend can't connect to backend
1. Check if backend is running: `curl http://localhost:8000/health`
2. Verify NEXT_PUBLIC_API_URL is set correctly
3. Check browser console for CORS errors

### Reset Everything
```bash
docker-compose down -v
docker-compose up -d
docker-compose exec backend python init_database.py
```
