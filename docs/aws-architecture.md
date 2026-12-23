# AWS portfolio architecture

Primary provider: AWS, region `us-east-1`.

```mermaid
flowchart LR
  User[Operator] -->|HTTPS when certificate/domain supplied| ALB[Application Load Balancer]
  ALB --> ECS[ECS Fargate monitor]
  ECS --> RDS[(RDS PostgreSQL)]
  ECS --> Targets[Public/in-network HTTP-TCP targets]
  ECS --> SM[Secrets Manager]
  ECS --> CW[CloudWatch Logs/Metrics]
  ECR[ECR] --> ECS
```

The Terraform in `infra/aws` creates a VPC, public ECS subnets, private RDS
subnets, an Application Load Balancer, ECS Fargate, RDS PostgreSQL, ECR, Secrets
Manager, and CloudWatch Logs. The ALB is internal by default. A public ALB
requires `acm_certificate_arn` and DNS must be configured separately. Public
DNS/TLS, dedicated deployment identity, and an image URI are prerequisites for
deployment; this repository does not claim a live AWS deployment.

Local mode uses SQLite. Cloud mode uses `DATABASE_URL` and PostgreSQL.
