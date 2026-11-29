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

Unplanned equipment downtime is one of the highest operational costs in manufacturing, energy, and industrial logistics. **Machine Doctor** is an end-to-end **Predictive Maintenance** platform that ingests real-time industrial sensor telemetry (air temperature, process temperature, rotational speed, torque, tool wear, and machine type) and predicts equipment failure probability before a breakdown occurs.

Rather than stopping at a Jupyter notebook, this project bridges **Machine Learning Engineering (MLOps)** and **Cloud Infrastructure Automation (DevOps / SRE / AIOps)**. Every stage—from model training and containerized API serving to cloud provisioning on Microsoft Azure, automated server configuration, CI/CD validation, real-time observability, and statistical anomaly detection—is fully automated and reproducible as code.

---

## System Architecture

```text
                       ┌──────────────────────────────────────┐
                       │         GitHub Actions CI/CD         │
                       │  Pytest • Docker Build • TF Validate │
                       └──────────────────┬───────────────────┘
                                          │
                 ┌────────────────────────┴────────────────────────┐
                 ▼                                                 ▼
      ┌────────────────────┐                            ┌────────────────────┐
      │   Terraform (IaC)  │                            │  Ansible Playbook  │
      │  Provisions Azure  │ ──── SSH Provisioning ───► │  Installs Docker & │
      │ VM, VNet, NSG, IP  │                            │  Deploys Compose   │
      └────────────────────┘                            └─────────┬──────────┘
                                                                  │
┌─────────────────────────────────────────────────────────────────▼───────────────┐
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

## Tech Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Machine Learning & API** | Python 3.12, XGBoost, Scikit-learn, Joblib, FastAPI, Pydantic, Uvicorn |
| **Containerization & Testing** | Docker (multi-stage build), Docker Compose, Pytest, HTTPX, Locust (load testing) |
| **Infrastructure as Code (IaC)** | Terraform (`hashicorp/azurerm`), Microsoft Azure (VM, VNet, Subnet, NSG, Public IP) |
| **Configuration Management** | Ansible (automated Docker Engine installation, file sync, and stack deployment) |
| **CI/CD Pipeline** | GitHub Actions (automated unit testing, container build verification, Terraform validation) |
| **Observability & AIOps** | Prometheus, Grafana (provisioned dashboards & datasources), Custom Python Rolling Z-Score Anomaly Detector |

---

## End-to-End Implementation Phases

### Phase 1–3: Predictive Maintenance Model, FastAPI Service & Containerization
* **Model Training (`training/train.py`):** Trained an XGBoost binary classifier on industrial sensor telemetry to predict machine failure (`0 = Normal`, `1 = Failure`) and output calibrated failure probabilities and risk levels (`low` / `high`).
* **Production REST API (`app/`):** Built a FastAPI inference service with strict Pydantic schema validation (`/predict`), a health probe (`/health`), and custom Prometheus instrumentation (`/metrics`) tracking request rate, p95 prediction latency, and class distribution.
* **Multi-Stage Docker Build (`docker/`):** Packaged the API into a lean non-root `python:3.12-slim` container orchestrated alongside Prometheus and Grafana via `docker-compose.yml`.

### Phase 4: Observability & Load Testing (Locust + Prometheus + Grafana)
* Automated Grafana datasource and dashboard provisioning via YAML/JSON (`monitoring/grafana/`).
* Stress-tested the containerized API using **Locust** (`tests/locustfile.py`), sustaining **~27 requests/second** and serving **1,729 predictions** with **~45–50 ms p95 latency**.

![Locust Load Test on Grafana](locust-loadtest.jpg)

### Phase 5: Cloud Infrastructure Provisioning with Terraform (Azure)
* Wrote declarative Terraform configurations (`infra/terraform/`) to provision an isolated Azure Resource Group, Virtual Network, Subnet, Network Security Group (opening ports `22`, `8000`, `3000`), Public IP, and an Ubuntu 24.04 LTS VM (`Standard_B2als_v2`, 2 vCPUs, 4 GB RAM) in `denmarkeast`.

![Terraform Apply Output](terraform-apply.jpg)

### Phase 6: Automated Deployment with Ansible
* Built an idempotent Ansible playbook (`infra/ansible/playbook.yml`) that connects over SSH, installs Docker Engine and the Compose plugin, transfers the application/model/monitoring stack, and launches all containers with zero manual server setup.

![Ansible Playbook Deployment](ansible-deploy.jpg)

* Verified the live Azure deployment at `http://9.205.31.67:8000/health` and generated live normal and high-stress failure traffic to confirm real-time telemetry flowing into the cloud-hosted Grafana dashboard (`375` predictions served live on Azure).

![Live Azure Grafana Dashboard](azure-grafana.jpg)

### Phase 7: Continuous Integration with GitHub Actions
* Implemented `.github/workflows/ci.yml` to automatically run on every push and pull request across three parallel jobs:
  1. **Run Pytest:** Validates API endpoints, schema enforcement, and inference responses.
  2. **Build Docker Image:** Verifies the multi-stage Dockerfile builds cleanly.
  3. **Validate Terraform:** Runs `terraform init -backend=false` and `terraform validate` to catch IaC syntax or schema regressions.

### Phase 8: AIOps Automated Anomaly Detection
* Built a lightweight **AIOps sidecar container** (`monitoring/aiops/detector.py`) that polls Prometheus every 10 seconds for `request_rate` and `p95_latency`, maintains a rolling statistical baseline (`WINDOW_SIZE=15`), and flags deviations exceeding **3 standard deviations (`z > 3σ`)**.
* When an anomaly is detected, the service automatically posts a structured alert annotation to Grafana's HTTP API (`POST /api/annotations`) while excluding anomalous points from the rolling window to prevent baseline pollution.
* Validated with a controlled baseline-to-spike experiment: after learning a steady baseline (`mean = 0.0303 req/s`), the detector caught a sudden traffic surge (`4.3092 req/s`, `z = 498.11σ`), posted `200 OK` alert annotations to Grafana, and recovered cleanly (`z = 0.60`) once traffic normalized.

![AIOps Anomaly Detection Experiment](aiops-anomaly.jpg.png)

---

## Engineering Challenges & Solutions

| Challenge | Root Cause | Resolution |
| :--- | :--- | :--- |
| **Azure Region & Capacity Blocks** | University Azure subscription enforced a 5-region policy and lacked cheap B-series VM capacity in `uksouth`, `switzerlandnorth`, and `norwayeast`. | Queried available SKUs and quota via Azure CLI, migrated IaC defaults to `denmarkeast` (`Standard_B2als_v2`), and locked them in `variables.tf`. |
| **Flaky Azure NSG API Responses** | Transient Azure control-plane race conditions caused Terraform `inconsistent result` / `already exists` errors during parallel creation. | Ran Terraform with `-parallelism=1` and verified clean state convergence (`No changes`) via `terraform plan`. |
| **Ansible Docker Socket Permission Denied** | Adding the `ubuntu` user to the `docker` group does not take effect within the same SSH session. | Executed the `docker compose up -d --build` task under Ansible's elevated `become: true` context for deterministic first-run deploys. |
| **GitHub Actions CI Build & Test Failures** | `models/*.joblib` was gitignored (breaking `Dockerfile` `COPY`), and `pytest` was missing from the CI runner environment. | Tracked the trained model artifact for reproducible builds and explicitly installed `pytest` and `httpx` in the CI workflow—bringing all 3 jobs green. |

---

## Quickstart

### 1. Run Locally with Docker Compose
```bash
git clone [https://github.com/boghdadii/Machine-doctor.git](https://github.com/boghdadii/Machine-doctor.git)
cd Machine-doctor
docker compose -f docker/docker-compose.yml up -d --build
```
* **FastAPI Swagger UI:** `http://localhost:8000/docs`
* **Prometheus:** `http://localhost:9090`
* **Grafana:** `http://localhost:3000` (default login: `admin` / `admin`)

### 2. Send a Test Prediction
```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "machine_type": "L",
    "air_temperature": 304.0,
    "process_temperature": 312.5,
    "rotational_speed": 1200,
    "torque": 68.0,
    "tool_wear": 230
  }'
```

### 3. Provision & Deploy to Azure
```bash
cd infra/terraform
terraform init
terraform apply -auto-approve

# Update infra/ansible/inventory.ini with the output IP, then deploy:
cd ../..
ansible-playbook -i infra/ansible/inventory.ini infra/ansible/playbook.yml

# Tear down when finished to preserve cloud credits:
cd infra/terraform && terraform destroy -auto-approve
```

---

## Repository Structure

```text
machine-doctor/
├── .github/workflows/ci.yml      # GitHub Actions CI (Pytest, Docker, Terraform)
├── app/                          # FastAPI inference API, Pydantic schemas, Prometheus metrics
├── docker/                       # Multi-stage Dockerfile & Docker Compose stack
├── infra/
│   ├── terraform/                # Azure IaC (VM, VNet, Subnet, NSG, Public IP)
│   └── ansible/                  # Automated Docker installation & stack deployment
├── models/                       # Trained XGBoost model artifact & evaluation metrics
├── monitoring/
│   ├── prometheus.yml            # Prometheus scrape configuration
│   ├── grafana/                  # Provisioned dashboards & datasources
│   └── aiops/                    # Rolling z-score anomaly detector sidecar
├── tests/                        # Pytest suite & Locust load test script
└── training/                     # Model training pipeline
```
