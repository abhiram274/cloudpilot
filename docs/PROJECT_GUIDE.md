# CloudPilot — Detailed Technical & Project Guide

This document provides a complete walkthrough of **CloudPilot**, explaining its purpose, architecture, every module in the repository, deployment & rollback mechanics, observability stack, security model, and how others can adopt it.

---

## 1. Executive Summary

- **What it is:** An end-to-end Automated Infrastructure & Deployment Platform + installable Python CLI (`cloudpilot`).
- **Problem solved:** Replaces error-prone manual server setup, SSH configuration, ad-hoc Docker deployments, and blind releases with a fully automated, observable, self-healing pipeline on AWS Free Tier.
- **Core capabilities:**
  - Infrastructure provisioning via **Terraform** (`terraform/`)
  - Automated Linux & Docker host configuration via **Ansible** (`ansible/`)
  - Containerized workload packaging via **Docker** (`app/Dockerfile`, `docker-compose.yml`)
  - Automated CI/CD, vulnerability scanning, and GHCR publishing via **GitHub Actions** (`.github/workflows/`)
  - Real-time metrics, dashboards, and alerting via **Prometheus + Grafana + Node Exporter + cAdvisor** (`monitoring/`)
  - Automated `/health` + `/ready` verification and **automatic rollback** on failure (`scripts/`)
  - Zero-dependency **Python CLI** (`cli/`) for operating and inspecting deployments from any terminal.

---

## 2. System Architecture & Lifecycle

```mermaid
flowchart TB
    Dev[Developer / Operator] -->|git push / PR| GHA[GitHub Actions]
    Dev -->|cloudpilot CLI| EC2

    subgraph GHA [GitHub Actions Pipelines]
        CI[ci.yml: Ruff, Pytest, Hadolint, Terraform & Ansible Checks]
        TFW[terraform.yml: Plan / Apply / Destroy AWS]
        CD[cd.yml: Build, Trivy Scan, Push GHCR, Bootstrap / Deploy / Rollback]
    end

    TFW -->|Provisions VPC, SG, EIP, EC2| AWS[AWS Cloud us-east-1]
    CD -->|SSH + Ansible / deploy.sh| EC2[Ubuntu EC2 Host]

    subgraph EC2 [EC2 Runtime Stack]
        APP[cloudpilot-app :8000]
        PROM[Prometheus :9090]
        GRAF[Grafana :3000]
        NODE[Node Exporter :9100]
        CADV[cAdvisor :8080]
        APP -->|/metrics| PROM
        NODE --> PROM
        CADV --> PROM
        PROM --> GRAF
    end
```

---

## 3. Component-by-Component Breakdown

### 3.1 Sample Microservice (`app/`)
- **`app/src/app.py`**: Flask application exposing:
  - `GET /`: Service status, version, environment, and UTC timestamp.
  - `GET /health`: Liveness probe returning uptime and version.
  - `GET /ready`: Readiness probe (`200` when ready, `503` when not ready) and updates `cloudpilot_app_ready` gauge.
  - `GET /api/info`: Returns `service`, `version`, `git_sha`, `environment`, and `uptime_seconds`.
  - `GET /metrics`: Exposes Prometheus metrics (`cloudpilot_http_requests_total`, `cloudpilot_http_request_duration_seconds`, `cloudpilot_app_ready`).
- **`app/Dockerfile`**: Multi-stage Python 3.12-slim build. Installs dependencies in a builder stage, copies them into a minimal runtime image, runs as non-root `appuser` (UID `10001`), and includes a Docker `HEALTHCHECK`.
- **`app/tests/test_app.py`**: Pytest unit tests verifying all endpoints and Prometheus metrics output.

### 3.2 AWS Infrastructure (`terraform/`)
- **`terraform/main.tf`**:
  - Queries `data.aws_ec2_instance_types` with `free-tier-eligible = true` and `x86_64` to automatically choose `t3.micro` (or `t2.micro` / first eligible Free Tier type) for the target region/account.
  - Creates a dedicated **VPC** (`10.0.0.0/16`), **Public Subnet** (`10.0.1.0/24`), **Internet Gateway**, and **Route Table**.
  - Creates a **Security Group** (`cloudpilot-prod-sg`) opening ports `22` (SSH), `80` (HTTP), `8000` (API), `3000` (Grafana), and `9090` (Prometheus).
  - Imports the **EC2 Key Pair** from either `TF_VAR_ssh_public_key` (used in GitHub Actions) or `ssh_public_key_path` (used locally).
  - Provisions the **Ubuntu 22.04 EC2 instance** with an encrypted `gp3` EBS volume, IMDSv2 enforced (`http_tokens = "required"`), and `user_data` bootstrap.
  - Assigns a static **Elastic IP** and generates `ansible/inventory/hosts.ini` via `local_file`.

### 3.3 Server Configuration (`ansible/`)
- **`ansible/playbooks/site.yml`**: Full host bootstrap executing 4 roles:
  1. `common`: Installs baseline packages (`curl`, `jq`, `ufw`, `unattended-upgrades`), creates `/opt/cloudpilot`, and enables **UFW** firewall rules.
  2. `docker`: Adds Docker's official GPG key and apt repo, installs `docker-ce`, `containerd.io`, and `docker-compose-plugin`, enables the Docker daemon, and adds `ubuntu` to the `docker` group.
  3. `monitoring`: Syncs `monitoring/` configs and writes `.env.monitoring` with Grafana credentials.
  4. `app`: Copies `docker-compose.yml` and `scripts/`, logs in to GHCR, starts the monitoring stack (`--no-deps`), runs `scripts/deploy.sh`, and ensures `/opt/cloudpilot` is owned by `ubuntu` for subsequent CI/CD deploys.
- **`ansible/playbooks/deploy.yml`** & **`rollback.yml`**: Standalone playbooks for application deploys and rollbacks.

### 3.4 Monitoring & Alerting (`monitoring/` & `docker-compose.yml`)
- **Prometheus (`monitoring/prometheus/prometheus.yml`)**: Scrapes `cloudpilot-app:8000/metrics`, `node-exporter:9100`, `cadvisor:8080`, and `prometheus:9090` every 15 seconds.
- **Alert Rules (`monitoring/prometheus/alert_rules.yml`)**: Alerts on `CloudPilotAppDown`, `CloudPilotAppNotReady`, `HighHttpErrorRate` (>5% 5xx), `HighHostMemoryUsage` (>85%), and `HighHostCpuUsage` (>85%).
- **Grafana (`monitoring/grafana/`)**: Auto-provisions Prometheus as the default datasource and loads the **CloudPilot Infrastructure & App Overview** dashboard (App Availability, HTTP Request Rate, P95 Latency, Host CPU %, Host Memory %).

### 3.5 Health Checks & Automated Rollback (`scripts/`)
- **`scripts/deploy.sh <tag>`**:
  1. Reads `.current_tag` (if present) as `PREVIOUS_TAG`.
  2. Pulls the new image tag from GHCR and recreates `cloudpilot-app` via Docker Compose.
  3. Invokes `scripts/healthcheck.sh`, which polls `/health` and `/ready` up to 12 times (5s interval).
  4. **On success:** Appends `PREVIOUS_TAG` to `.deploy_history` and updates `.current_tag`.
  5. **On failure:** Automatically invokes `scripts/rollback.sh <PREVIOUS_TAG>` to restore the last healthy container and exits non-zero so CI/CD marks the deployment failed.
- **`scripts/rollback.sh [tag]`**: Restores the specified tag (or the latest entry in `.deploy_history`), recreates the container, and verifies `/health` and `/ready`.

### 3.6 CI/CD Pipelines (`.github/workflows/`)
- **`ci.yml`**: Runs on PRs and pushes to `main` — `ruff` lint, `pytest`, CLI `unittest`, `hadolint`, `docker build`, `terraform fmt/validate`, and `ansible-playbook --syntax-check`.
- **`terraform.yml`**: Runs `terraform plan` on PRs and `plan`/`apply`/`destroy` via `workflow_dispatch`.
- **`cd.yml`**:
  - Builds and pushes `<git_sha>` and `latest` images to `ghcr.io`.
  - Runs a **Trivy** vulnerability scan (`CRITICAL,HIGH`) via `ghcr.io/aquasecurity/trivy:latest`.
  - Supports 3 modes: `bootstrap` (first-time Ansible setup), `deploy` (automated on push to `main`), and `rollback` (`workflow_dispatch`).

### 3.7 CloudPilot CLI (`cli/` & `pyproject.toml`)
Installable via `pip install -e .` using only Python's standard library:
- `cloudpilot init`: Creates `cloudpilot.json` in any project directory.
- `cloudpilot status`: Queries live `/health`, `/ready`, and `/api/info`.
- `cloudpilot provision`: Wraps `terraform init/plan/apply/destroy`.
- `cloudpilot bootstrap`: Wraps `ansible-playbook playbooks/site.yml`.
- `cloudpilot deploy`: Runs `deploy.sh` over SSH (or `--local`).
- `cloudpilot rollback`: Runs `rollback.sh` over SSH.
- `cloudpilot logs`: Tails Docker Compose service logs over SSH.

---

## 4. Security & Production Hardening Checklist

1. **Restrict Security Group CIDRs:** Narrow `allowed_ssh_cidrs` (`22`) and `allowed_monitoring_cidrs` (`3000`, `9090`) in `terraform.tfvars` from `0.0.0.0/0` to your IP (`/32`).
2. **Change Grafana Password:** Set `GRAFANA_ADMIN_PASSWORD` in GitHub Actions Secrets instead of using the default `cloudpilot-admin`.
3. **Remote Terraform State (Optional):** Add an S3 + DynamoDB backend in `terraform/versions.tf` if multiple team members or CI runs need shared state for `terraform destroy`.
4. **TLS / Reverse Proxy (Optional):** Place Nginx or Caddy in front of port `8000` with Let's Encrypt HTTPS if exposing the API to public users.
