# CivicPulse AI — Architecture Notes

Living document tracking decisions, active AWS resources, and cleanup status as we build phase by phase.

## Decisions
- **Backend stack:** Python + FastAPI (best alignment with AWS SDK `boto3`, Textract, Comprehend, SageMaker)
- **Deployment strategy:** Progressive — EC2 first, then S3/CloudFront, serverless (Lambda/API Gateway), databases (RDS/DynamoDB), event-driven (SQS/SNS/EventBridge/Step Functions), AI, streaming, analytics, and containers (Docker/ECR/ECS)
- **Default AWS Region:** `us-east-1` (N. Virginia — widest AI/ML service availability)
- **AI Scope:** *(TBD — course AI services only vs. course AI + GenAI/Bedrock extension)*

## Active AWS Resources (Cost & Cleanup Tracker)
| Phase | Service | Resource Name / ID | Region | Status | Cleanup Action |
|---|---|---|---|---|---|
| 0 | IAM / Budgets | IAM user + MFA (rotate exposed key!) | global | Active | Keep (rotate key) |
| 1 | EC2 + EBS + SG | `3.92.152.53` / `sg-0de53d9f948960fce` (`launch-wizard-3`) | `us-east-1` | Running (`civicpulse.service`) | Stop when idle; Terminate after EC2 phase |
| 2 | IAM Role + Policy | `CivicPulseEC2Role` / `CivicPulseS3AccessPolicy` | global | Attached to EC2 | Keep while EC2 needs S3 |
| 2 | S3 | `civicpulse-storage-arif-2026` | `us-east-1` | Active (private, versioned, SSE-S3, CORS enabled) | Empty & delete when project ends |
| 3 | RDS PostgreSQL | `civicpulse-db` (`db.t4g.micro`, `sg-075a9ba372716be57`) | `us-east-1a` | Active & verified (private, Free tier, SSL) | Delete when idle/project ends |
| 4 | S3 (frontend) | `civicpulse-frontend-arif-2026` | `us-east-1` | Uploaded (private; waiting for CloudFront verification) | Empty & delete when project ends |
| 4 | Nginx (EC2 :80) | `/var/www/civicpulse` + `/api/` proxy → `:8000` | `us-east-1` | Live at `http://3.92.152.53` | Replace/front with CloudFront later |
| 5 | SNS + SQS | `civicpulse-incident-alerts` → Email + `civicpulse-incident-jobs` | `us-east-1` | Verified live (email + raw delivery) | Keep (Free tier) |
| 5 | Lambda | `civicpulse-archive-to-s3` (Python 3.12, SQS trigger) | `us-east-1` | Verified live (`inc-9dc7655f.json` in S3!) | Keep (Free tier) |

## Deferred / Revisit Once Unlocked
- [ ] **CloudFront + OAC (S3 frontend hosting)** — blocked pending AWS Support account verification. Revisit: create distribution, attach OAC to `civicpulse-frontend-arif-2026`, add `/api/*` EC2 origin + CloudFront Function to strip `/api`, switch from `http://` to `https://`.
- [ ] **Security hardening pass** — replace `*FullAccess` policies on `CivicPulseEC2Role` and `civicpulse-archive-to-s3-role-pzmas6rs` with least-privilege inline policies, remove unused `AmazonSNSFullAccess` from Lambda, and delete exposed IAM access key.

## Phase Log
- [x] **Step 1:** Local scaffold & Git repository initialized
- [x] **Step 2:** Minimal FastAPI backend with `uv` (`pyproject.toml` + `uv.lock`)
- [x] **Step 3 (Phase 1):** Deployed on Amazon EC2 (`us-east-1`) running via `systemd`
- [x] **Phase 2:** Amazon S3 document storage (private bucket, versioning, SSE-S3, IAM Role, Pre-signed URLs verified)
- [x] **Phase 3:** Amazon RDS PostgreSQL (private VPC, SG→SG rule, SSL, `psycopg`, persistence verified across restarts)
- [x] **Phase 4:** CivicPulse AI Web Dashboard live on EC2 Nginx (`http://3.92.152.53`) + S3 CORS *(CloudFront deferred — see above)*
- [x] **Phase 5:** Event-Driven Serverless Fan-Out — SNS → Email + SQS → Lambda → S3 Data Lake (`datalake/raw/incidents/...`) verified live!
- [ ] **Phase 6:** Pick next — AI Document Intelligence (**Textract + Comprehend**), Auth (**Cognito**), or Analytics (**Glue + Athena** on your new S3 Data Lake!)
