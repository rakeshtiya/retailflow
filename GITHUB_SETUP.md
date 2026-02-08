# GitHub + VS Code Setup Guide

## Step 1: Configure Git in VS Code

Open your terminal (in VS Code: Ctrl+` or Terminal > New Terminal):

```bash
# Set your identity
git config --global user.name "Rakesh Tiya"
git config --global user.email "rakesh.tiya@gmail.com"
```

## Step 2: Create the GitHub Repository

Option A - Using GitHub CLI (recommended):
```bash
# Install gh CLI: https://cli.github.com/
gh auth login
cd retailflow
git init
git add .
git commit -m "Initial commit: RetailFlow end-to-end data pipeline"
gh repo create retailflow --public --source=. --push
```

Option B - Using GitHub Web:
1. Go to https://github.com/new
2. Name: `retailflow`
3. Description: "End-to-end e-commerce data pipeline: Python, dbt, Airflow, Docker, PostgreSQL"
4. Set to **Public**
5. Do NOT initialize with README (we already have one)
6. Click "Create Repository"

Then push locally:
```bash
cd retailflow
git init
git add .
git commit -m "Initial commit: RetailFlow end-to-end data pipeline"
git branch -M main
git remote add origin https://github.com/rakeshtiya/retailflow.git
git push -u origin main
```

## Step 3: Verify Everything

1. Visit your repo at `https://github.com/rakeshtiya/retailflow`
2. Check that the README renders properly
3. Verify all folders are present (dags/, src/, dbt_retail/, etc.)
4. Check that `.gitignore` is working (no data/raw/*.csv files committed)

## Step 4: VS Code Extensions (Recommended)

Install these VS Code extensions for the best development experience:
- **Python** (ms-python.python)
- **Docker** (ms-azuretools.vscode-docker)
- **GitLens** (eamodio.gitlens)
- **dbt Power User** (innoverio.vscode-dbt-power-user)
- **SQL Tools** (mtxr.sqltools)

## Running the Project

```bash
# Start everything with Docker
docker compose up -d --build

# Access the services:
# Airflow UI:  http://localhost:8080 (admin/admin)
# Dashboard:   http://localhost:8501
# PostgreSQL:  localhost:5432

# Trigger the pipeline in Airflow UI, then check the dashboard!
```
