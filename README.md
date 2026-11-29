# Machine Doctor — End-to-End Predictive Maintenance MLOps, DevOps & AIOps Platform

![CI Status](https://github.com/boghdadii/Machine-doctor/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Production-009688)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Terraform](https://img.shields.io/badge/Terraform-Azure_IaC-7B42BC)
![Ansible](https://img.shields.io/badge/Ansible-Automation-EE0000)
![Prometheus](https://img.shields.io/badge/Prometheus-Metrics-E6522C)
![Grafana](https://img.shields.io/badge/Grafana-Observability-F46800)

## Overview & Industry Context

Unplanned equipment downtime is one of the highest operational costs in manufacturing, energy, and industrial logistics. **Machine Doctor** is an end-to-end **Predictive Maintenance** platform that ingests simulated industrial sensor data (**AI4I 2020 dataset**: air temperature, process temperature, rotational speed, torque, tool wear, and machine type) and predicts equipment failure probability before a breakdown occurs.

Rather than stopping at a notebook, this project bridges **Machine Learning Engineering (MLOps)** and **Cloud Infrastructure Automation (DevOps / AIOps)**. Every stage—from model training and containerized API serving to cloud provisioning on Microsoft Azure, automated server configuration, CI validation with container vulnerability scanning, real-time observability, and statistical anomaly detection—is reproducible as code.

---

## System Architecture

```text
                       ┌──────────────────────────────────────────────┐
                       │              GitHub Actions CI               │
                       │  Pytest • Docker Build + Trivy • TF Validate │
                       └──────────────────────┬───────────────────────┘
                                              │
                 ┌────────────────────────────┴────────────────────────────┐
                 ▼                                                         ▼
      ┌────────────────────┐                                    ┌────────────────────┐
      │   Terraform (IaC)  │                                    │  Ansible Playbook  │
      │  Provisions Azure  │ ── generate_inventory.sh + SSH ──► │  Installs Docker & │
      │ VM, VNet, NSG, IP  │                                    │  Deploys Compose   │
      └────────────────────┘                                    └─────────┬──────────┘
                                                                          │
┌─────────────────────────────────────────────────────────────────────────▼───────┐
│                      Azure VM (Ubuntu 24.04 • Standard_B2als_v2)                │
│                                                                                 │
│  Sensor Telemetry ──► [ FastAPI + XGBoost (:8000) ]                             │
│                              │         │                                        │
│                        /predict     /metrics                                    │
│                                        ▼                                        │
│                             [ Prometheus (:9090) ] ◄── Polls every 10s          │
│                                   │          │                                  │
│                                   │          ▼                                  │
│                                   │   [ AIOps Anomaly Detector ]                │
│                                   │    (Rolling Z-Score > 3σ)                   │
│                                   │          │                                  │
│                                   ▼          ▼ POST /api/annotations            │
│                             [ Grafana Dashboard (:3000) ]                       │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Model Evaluation (AI4I 2020 Dataset)

Because industrial failure events are rare (~3.4% positive class in AI4I 2020), standard accuracy is misleading. Models were evaluated on **Precision, Recall, F1-Score, and PR-AUC** (`models/metrics.json`), with class-imbalance weighting applied during training to prioritize catching true failures (Recall):

| Model | Precision | Recall | F1-Score | PR-AUC | Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **XGBoost** | 0.6136 | **0.7941** | **0.6923** | **0.8140** | **Selected (Production)** |
| Random Forest | **0.6923** | 0.6618 | 0.6767 | 0.7556 | Baseline |

---

## Tech Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Machine Learning & API** | Python 3.12, XGBoost, Scikit-learn, Joblib, FastAPI, Pydantic, Uvicorn |
| **Containerization & Testing** | Docker (multi-stage build), Docker Compose, Pytest, HTTPX, Locust |
| **Infrastructure as Code (IaC)** | Terraform (`hashicorp/azurerm`), Microsoft Azure (VM, VNet, Subnet, NSG, Public IP) |
| **Configuration Management** | Ansible (automated Docker Engine installation, file sync, and stack deployment) |
| **CI & Security Scanning** | GitHub Actions (Pytest, Docker build, **Trivy** container vulnerability scan, Terraform validate) |
| **Observability & AIOps** | Prometheus, Grafana (provisioned dashboards & datasources), Custom Python Rolling Z-Score Anomaly Detector |

---

## End-to-End Implementation

### 1. Predictive Maintenance API, Containerization & Load Testing
* **Production REST API (`app/`):** FastAPI inference service with Pydantic schema validation (`/predict`), health probe (`/health`), and Prometheus instrumentation (`/metrics`) returning failure predictions, failure probabilities, and risk levels (`low` / `high`).
* **Load Testing (`tests/locustfile.py`):** Stress-tested the containerized stack with Locust, sustaining **~27 requests/second** and serving **1,729 predictions** at **~45–50 ms p95 latency**.

![Locust Load Test on Grafana](docs/images/locust-loadtest.jpg)

### 2. Cloud Provisioning with Terraform (Azure)
* Declarative Terraform configs (`infra/terraform/`) provision an Azure Resource Group, VNet, Subnet, NSG (ports `22`, `8000`, `3000`), Public IP, and Ubuntu 24.04 LTS VM (`Standard_B2als_v2`, 2 vCPUs, 4 GB RAM) in `denmarkeast`.

![Terraform Apply Output](docs/images/terraform-apply.jpg)

### 3. Automated Deployment with Ansible
* `infra/ansible/generate_inventory.sh` pulls the VM IP directly from `terraform output`, and `infra/ansible/playbook.yml` installs Docker Engine, syncs the application/monitoring stack, and launches all containers automatically.

![Ansible Playbook Deployment](docs/images/ansible-deploy.jpg)

* Verified the live Azure deployment and confirmed real-time telemetry flowing into the cloud-hosted Grafana dashboard (`375` predictions served live on Azure).

![Live Azure Grafana Dashboard](docs/images/azure-grafana.jpg)

### 4. Continuous Integration & Security Scanning (GitHub Actions)
* `.github/workflows/ci.yml` runs three parallel jobs on every push and PR:
  1. **Run Pytest:** Validates API endpoints, schema enforcement, and inference responses.
  2. **Build & Scan Docker Image:** Verifies the multi-stage Dockerfile build and runs an **Aqua Trivy** vulnerability scan (`CRITICAL,HIGH`).
  3. **Validate Terraform:** Runs `terraform init -backend=false` and `terraform validate`.

### 5. AIOps Automated Anomaly Detection
* Built a Python sidecar container (`monitoring/aiops/detector.py`) that polls Prometheus every 10 seconds for `request_rate` and `p95_latency`, maintains a rolling baseline (`WINDOW_SIZE=15`), and posts alert annotations to Grafana (`POST /api/annotations`) when traffic deviates by more than 3 standard deviations—excluding anomalous points from the window to avoid polluting the baseline.
* Validated with a controlled baseline-to-spike experiment: from a steady baseline of **0.03 req/s**, the detector caught a sudden traffic spike of **4.3 req/s**, posted `200 OK` alert annotations to Grafana, and recovered cleanly once traffic normalized.

![AIOps Anomaly Detection Experiment](docs/images/aiops-anomaly.png)

---

## Engineering Challenges & Solutions

| Challenge | Root Cause | Resolution |
| :--- | :--- | :--- |
| **Azure Region Policy & Capacity Blocks** | `uksouth` was blocked by the university subscription policy (`403`), while `switzerlandnorth` and `norwayeast` lacked available B-series VM capacity. | Queried available SKUs and quota via Azure CLI, migrated IaC defaults to `denmarkeast` (`Standard_B2als_v2`), and locked them in `variables.tf`. |
| **Flaky Azure NSG API Responses** | Transient Azure control-plane race conditions caused Terraform `inconsistent result` / `already exists` errors during parallel creation. | Ran Terraform with `-parallelism=1` and verified clean state convergence (`No changes`) via `terraform plan`. |
| **Ansible Docker Socket Permission Denied** | Adding the `ubuntu` user to the `docker` group does not apply within the same SSH session. | Executed the `docker compose up -d --build` task under Ansible's elevated `become: true` context for deterministic first-run deploys. |
| **GitHub Actions CI Build & Test Failures** | `models/*.joblib` was gitignored (breaking `Dockerfile` `COPY`), and `pytest` was missing from the CI runner environment. | Tracked the trained model artifact for reproducible builds and explicitly installed `pytest` and `httpx` in the CI workflow. |

---

## Security Notes
* The Azure VM provisioned during testing has been destroyed via `terraform destroy`.
* Grafana credentials are injected via environment variables (`GRAFANA_ADMIN_USER`, `GRAFANA_ADMIN_PASSWORD`) rather than hardcoded in Compose.
* For any persistent cloud deployment, restrict the NSG SSH rule (`AllowSSH`, port 22) in `infra/terraform/main.tf` from `*` to your own IP address (`/32`) and place Grafana behind HTTPS/reverse proxy.

---

## Quickstart

### 1. Run Locally with Docker Compose
```bash
git clone [https://github.com/boghdadii/Machine-doctor.git](https://github.com/boghdadii/Machine-doctor.git)
cd Machine-doctor
export GRAFANA_ADMIN_PASSWORD="your-secure-password"
docker compose -f docker/docker-compose.yml up -d --build
```
* **FastAPI Swagger UI:** `http://localhost:8000/docs`
* **Prometheus:** `http://localhost:9090`
* **Grafana:** `http://localhost:3000`

### 2. Provision & Deploy to Azure
```bash
cd infra/terraform
terraform init
terraform apply -auto-approve

# Auto-generate Ansible inventory from Terraform output and deploy:
cd ../..
./infra/ansible/generate_inventory.sh
ansible-playbook -i infra/ansible/inventory.ini infra/ansible/playbook.yml

# Tear down when finished to preserve cloud credits:
cd infra/terraform && terraform destroy -auto-approve
```
