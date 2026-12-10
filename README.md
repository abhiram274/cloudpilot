# CloudPilot — Automated Infrastructure & Deployment Platform

CloudPilot is an end-to-end DevOps automation platform and CLI (`cloudpilot`) that provisions AWS Free Tier infrastructure with **Terraform**, configures Linux hosts with **Ansible**, packages and runs containerized workloads with **Docker**, automates testing, builds, and deployments via **GitHub Actions**, and monitors service and host health with **Prometheus** and **Grafana**—complete with automated **health checks and rollback**.

> **Detailed Documentation:** See [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md) for a complete, deep-dive technical guide covering every component, workflow, and operational detail.

---

## 1. What Is This Project?
CloudPilot is an **Automated Infrastructure & Deployment Platform** bundled with an installable Python CLI (`cloudpilot`). It combines Infrastructure as Code (Terraform), Configuration Management (Ansible), Containerization (Docker), CI/CD (GitHub Actions + GHCR), Observability (Prometheus + Grafana), and Automated Rollback into a single, repeatable workflow.

## 2. Why Was It Developed?
Developers and small teams waste significant time manually provisioning cloud servers, configuring Linux firewalls and runtimes over SSH, deploying containers by hand, and diagnosing broken releases without monitoring or quick rollback. CloudPilot eliminates those manual steps by turning server provisioning, configuration, deployment, health verification, and recovery into automated, version-controlled code.

## 3. For What Purpose Can It Be Used?
- **Automated Deployment Pipeline:** Take a containerized web service from `git push` to a live, health-checked AWS EC2 production host.
- **Reusable Starter Template ("Golden Path"):** Fork or clone this repository and swap `app/` for any Dockerized microservice to immediately inherit Terraform, Ansible, CI/CD, Prometheus/Grafana monitoring, and auto-rollback.
- **Lightweight Deployment CLI (`cloudpilot`):** Install `cloudpilot` on any machine to initialize project configs (`init`), provision AWS (`provision`), bootstrap servers (`bootstrap`), deploy tags (`deploy`), check live health (`status`), tail logs (`logs`), and roll back (`rollback`).
- **DevOps / Cloud Engineering Showcase:** Demonstrates end-to-end production automation on AWS Free Tier.

## 4. How Others Can Use It
1. **Use the `cloudpilot` CLI against any host/repo:**
   ```bash
   git clone https://github.com/abhiram274/cloudpilot.git
   cd cloudpilot
   pip install -e .
   cloudpilot init --name my-service --host <EC2_PUBLIC_IP> --image <YOUR_IMAGE>
   cloudpilot status
   ```
2. **Fork & Deploy Your Own App via GitHub Actions:**
   - Fork this repository and replace `app/` with your own Dockerized application (exposing `/health`, `/ready`, and optionally `/metrics`).
   - Add `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `EC2_SSH_PUBLIC_KEY`, `EC2_SSH_KEY`, and `EC2_USER=ubuntu` in **GitHub → Settings → Secrets and variables → Actions**.
   - Run **Terraform IaC (`apply`)** → save the output IP as `EC2_HOST` → run **CD (`bootstrap`)**.
   - Every future push to `main` will automatically test, build, scan, deploy, and verify health.

---

## Project Overview (STAR Pattern)

- **Situation:** Developers and small teams often spend hours manually clicking through cloud consoles to create servers, SSHing in to install runtimes and firewalls, copying code by hand, and struggling to detect or recover from broken deployments.
- **Task:** Build a repeatable, zero-manual-setup infrastructure and deployment platform on AWS Free Tier that automates server provisioning, OS configuration, containerization, CI/CD, observability, and safe rollbacks.
- **Action:**
  - Defined cloud networking, security groups, SSH keys, and Free Tier EC2 instances as code using **Terraform**.
  - Automated Ubuntu host hardening (UFW firewall), Docker installation, monitoring setup, and app deployment using **Ansible** roles and playbooks.
  - Packaged a Python Flask microservice (with `/health`, `/ready`, and `/metrics` endpoints) into a multi-stage, non-root **Docker** container.
  - Built **GitHub Actions** pipelines for linting/testing (`ci.yml`), Terraform IaC (`terraform.yml`), and GHCR image builds, Trivy vulnerability scans, SSH deployments, and manual/automatic rollbacks (`cd.yml`).
  - Deployed **Prometheus**, **Node Exporter**, **cAdvisor**, and **Grafana** with pre-provisioned dashboards and alert rules for real-time visibility.
- **Result:** A single `git push` or workflow trigger takes code from commit to a verified, monitored production deployment on AWS EC2—with automated `/health` + `/ready` checks and instant rollback to the last known healthy image tag if a release fails.

---

## Tech Stack & End-to-End Flow

| Technology | Role in CloudPilot | Why It's Used |
| :--- | :--- | :--- |
| **AWS EC2 / VPC (Free Tier)** | Cloud compute & networking | Hosts the live production workloads inside an isolated VPC with Security Group rules and a static Elastic IP. |
| **Terraform** | Infrastructure as Code (IaC) | Provisions the VPC, subnet, internet gateway, security group, key pair, and EC2 instance reproducibly from code. |
| **Ansible** | Configuration Management | Bootstraps the fresh Ubuntu EC2 host (UFW firewall, Docker Engine, Compose, monitoring configs, deploy scripts) without manual SSH setup. |
| **Docker & Docker Compose** | Containerization & Orchestration | Packages the Flask API consistently (multi-stage non-root image) and runs the app alongside Prometheus, Grafana, Node Exporter, and cAdvisor. |
| **GitHub Actions & GHCR** | CI/CD & Container Registry | Runs unit tests (`pytest`), linters (`ruff`, `hadolint`), IaC validation, Trivy security scans, pushes tagged images to GHCR, and triggers EC2 deploys/rollbacks. |
| **Linux (Ubuntu) + Bash** | Host OS & Deployment Scripts | Runs `deploy.sh`, `healthcheck.sh`, and `rollback.sh` to track `.deploy_history`, verify `/health` + `/ready`, and revert failed releases. |
| **Prometheus + Exporters** | Metrics & Alerting | Scrapes app metrics (`/metrics`), host CPU/RAM/disk (`node-exporter`), and container metrics (`cadvisor`), evaluating alert rules. |
| **Grafana** | Observability Dashboards | Auto-provisions Prometheus as a datasource and visualizes request rate, P95 latency, availability, CPU, and memory. |

### How They Work Together (Flow)
1. **Provision (`Terraform`):** `terraform.yml` creates the AWS VPC, Security Group, Key Pair, Elastic IP, and Free Tier EC2 instance.
2. **Bootstrap (`Ansible` + `Docker`):** `cd.yml` (`bootstrap`) builds/pushes the Docker image to GHCR, then runs Ansible (`site.yml`) on EC2 to install Docker, configure UFW, start Prometheus/Grafana/Node Exporter/cAdvisor, and run `deploy.sh`.
3. **Continuous Integration (`GitHub Actions`):** Every push/PR runs `ci.yml` (`ruff`, `pytest`, `hadolint`, `docker build`, `terraform validate`, `ansible-playbook --syntax-check`).
4. **Continuous Deployment & Rollback (`GitHub Actions` + `Bash`):** Pushing to `main` builds a new tagged image (`<git_sha>`), scans it with Trivy, and SSHs into EC2 to run `deploy.sh`, which records the previous tag, starts the new container, probes `/health` and `/ready`, and automatically runs `rollback.sh` if checks fail.
5. **Monitor (`Prometheus` + `Grafana`):** Prometheus continuously scrapes `/metrics`, Node Exporter, and cAdvisor, feeding live dashboards and alerts in Grafana.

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
│   ├── playbooks/
│   │   ├── group_vars/cloudpilot_servers.yml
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

## CloudPilot CLI (`cloudpilot`)

Install the lightweight, zero-dependency Python CLI directly from this repository so any developer can initialize, provision, deploy, inspect status, view logs, and roll back from any terminal:

```bash
pip install -e .
cloudpilot --help
```

Common commands:
```bash
# 1. Initialize cloudpilot.json in any project directory
cloudpilot init --name my-app --host 52.202.220.47 --image ghcr.io/your-org/your-app

# 2. Check live /health, /ready, and /api/info endpoints
cloudpilot status

# 3. Provision or destroy AWS infrastructure (wraps Terraform)
cloudpilot provision --apply

# 4. Bootstrap EC2 host (wraps Ansible)
cloudpilot bootstrap

# 5. Deploy a new image tag with health check + auto-rollback
cloudpilot deploy --tag v1.2.0

# 6. Roll back to previous healthy tag
cloudpilot rollback

# 7. Tail container logs on EC2
cloudpilot logs --tail 50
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
