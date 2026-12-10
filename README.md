# CloudPilot — Automated Infrastructure & Deployment Platform

CloudPilot is an end-to-end DevOps automation platform that provisions AWS Free Tier infrastructure with **Terraform**, configures Linux hosts with **Ansible**, packages and runs containerized workloads with **Docker**, automates testing, builds, and deployments via **GitHub Actions**, and monitors service and host health with **Prometheus** and **Grafana**—complete with automated **health checks and rollback**.

---

## Architecture

```mermaid
flowchart LR
    Dev[Developer Push / PR] --> GH[GitHub Actions CI/CD]
    GH -->|Lint, Test, Validate| CI[CI Pipeline]
    GH -->|Build & Push Image| GHCR[GitHub Container Registry]
    GH -->|SSH / Ansible Deploy| EC2[AWS EC2 Free Tier]

    TF[Terraform] -->|Provisions VPC, SG, EIP, EC2| EC2
    TF -->|Generates| INV[Ansible Inventory]
    ANS[Ansible Playbooks] -->|Configures Docker, UFW, Stack| EC2

    subgraph EC2 [AWS EC2 Ubuntu Host]
        APP[CloudPilot API :8000]
        PROM[Prometheus :9090]
        GRAF[Grafana :3000]
        NODE[Node Exporter]
        CADV[cAdvisor]
        APP -->|/metrics| PROM
        NODE --> PROM
        CADV --> PROM
        PROM --> GRAF
    end
```

---

## Project Structure

```text
CloudPilot/
├── .github/workflows/
│   ├── ci.yml                # Python tests/lint, Hadolint, Terraform & Ansible validation
│   ├── cd.yml                # Docker build/push to GHCR, Trivy scan, EC2 deploy & rollback
│   └── terraform.yml         # Terraform plan on PR, apply/destroy via workflow_dispatch
├── ansible/
│   ├── ansible.cfg
│   ├── group_vars/cloudpilot_servers.yml
│   ├── inventory/hosts.ini.example
│   ├── playbooks/
│   │   ├── site.yml          # Full host bootstrap (common, docker, monitoring, app)
│   │   ├── deploy.yml        # Application deployment with health check & auto-rollback
│   │   └── rollback.yml      # Dedicated rollback playbook
│   └── roles/
│       ├── common/           # Baseline packages, directories, UFW firewall
│       ├── docker/           # Docker Engine & Compose plugin setup
│       ├── monitoring/       # Prometheus & Grafana configuration sync
│       └── app/              # App deployment + healthcheck/rollback scripts
├── app/
│   ├── Dockerfile            # Multi-stage build, non-root user, HEALTHCHECK
│   ├── requirements.txt
│   ├── src/app.py            # Flask API with /health, /ready, /api/info, /metrics
│   └── tests/test_app.py     # Unit tests for endpoints and Prometheus metrics
├── monitoring/
│   ├── prometheus/
│   │   ├── prometheus.yml    # Scrape targets: app, node-exporter, cadvisor
│   │   └── alert_rules.yml   # Availability, 5xx rate, CPU & memory alerts
│   └── grafana/
│       ├── dashboards/cloudpilot-overview.json
│       └── provisioning/     # Auto-configured Prometheus datasource & dashboards
├── scripts/
│   ├── deploy.sh             # Pulls tag, recreates container, verifies health, auto-rollbacks
│   ├── healthcheck.sh        # Retries /health and /ready probes
│   └── rollback.sh           # Restores previous healthy tag from .deploy_history
├── terraform/
│   ├── main.tf               # VPC, Subnet, IGW, SG, Key Pair, EC2 (t2.micro), EIP
│   ├── variables.tf
│   ├── outputs.tf
│   ├── providers.tf
│   ├── versions.tf
│   ├── terraform.tfvars.example
│   └── templates/            # EC2 user_data & dynamic Ansible inventory template
└── docker-compose.yml        # Full stack: app, prometheus, grafana, node-exporter, cadvisor
```

---

## Quick Start

### 1. Run Locally with Docker Compose
```bash
docker compose up -d --build
```
Endpoints:
- **CloudPilot API**: `http://localhost:8000` (`/health`, `/ready`, `/api/info`, `/metrics`)
- **Prometheus**: `http://localhost:9090`
- **Grafana**: `http://localhost:3000` (default: `admin` / `cloudpilot-admin`)

### 2. Run Unit Tests
```bash
pip install -r app/requirements.txt
pytest -v app/tests
```

### 3. Provision AWS Free Tier Infrastructure with Terraform
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your SSH key paths and allowed CIDRs
terraform init
terraform plan
terraform apply
```
Terraform automatically writes the EC2 Elastic IP into `ansible/inventory/hosts.ini`.

### 4. Configure Server & Deploy with Ansible
```bash
cd ansible
ansible-playbook playbooks/site.yml
```

### 5. Automated Health Checks & Rollback
- **Deploy with verification**: `scripts/deploy.sh <image_tag>` records the previous healthy tag in `.deploy_history`, starts the new container, and runs `scripts/healthcheck.sh` against `/health` and `/ready`. If checks fail, it automatically calls `scripts/rollback.sh` to restore the previous version.
- **Manual rollback**: Trigger the **CD - Build, Deploy & Rollback** GitHub Actions workflow with `action=rollback` (or run `ansible-playbook ansible/playbooks/rollback.yml`).

---

## GitHub Actions Secrets Required

Configure these in **Settings → Secrets and variables → Actions**:
- `AWS_ACCESS_KEY_ID` & `AWS_SECRET_ACCESS_KEY` (for `terraform.yml`)
- `EC2_HOST` (EC2 Elastic IP from `terraform output public_ip`)
- `EC2_USER` (`ubuntu`)
- `EC2_SSH_KEY` (private SSH key matching `aws_key_pair`)
