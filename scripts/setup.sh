#!/bin/bash
# ============================================================
# RetailFlow - Quick Setup Script
# ============================================================

set -e

echo "=================================================="
echo "  RetailFlow - E-Commerce Data Pipeline Setup"
echo "=================================================="

# Check prerequisites
echo ""
echo "Checking prerequisites..."

command -v docker >/dev/null 2>&1 || { echo "ERROR: Docker is required. Install from https://docs.docker.com/get-docker/"; exit 1; }
command -v docker compose >/dev/null 2>&1 || { echo "ERROR: Docker Compose is required."; exit 1; }

echo "  Docker: OK"
echo "  Docker Compose: OK"

# Create data directories
echo ""
echo "Creating data directories..."
mkdir -p data/raw data/processed

# Copy environment file
if [ ! -f .env ]; then
    cp .env.example .env
    echo "  Created .env from .env.example"
else
    echo "  .env already exists, skipping"
fi

# Start services
echo ""
echo "Starting Docker services..."
docker compose up -d --build

echo ""
echo "Waiting for PostgreSQL to be ready..."
sleep 10

# Check health
echo ""
echo "Checking service health..."
docker compose ps

echo ""
echo "=================================================="
echo "  Setup Complete!"
echo "=================================================="
echo ""
echo "  Services:"
echo "    Airflow UI:    http://localhost:8080  (admin/admin)"
echo "    Dashboard:     http://localhost:8501"
echo "    PostgreSQL:    localhost:5432"
echo ""
echo "  Next Steps:"
echo "    1. Open Airflow UI at http://localhost:8080"
echo "    2. Enable the 'retailflow_pipeline' DAG"
echo "    3. Trigger a manual run"
echo "    4. View results on the dashboard at http://localhost:8501"
echo ""
echo "  Useful Commands:"
echo "    docker compose logs -f    # View logs"
echo "    docker compose down       # Stop services"
echo "    docker compose restart    # Restart all"
echo ""
