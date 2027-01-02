# Chapter 24: AWS Networking

> **Status Notice:** Every AWS resource and network topology described in this chapter is **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**. It has been statically validated with Terraform, TFLint, Trivy, and Checkov in CI, and has **not** been provisioned in a live AWS account.

In Docker Compose, containers communicate over a single-host bridge network. In AWS, you must design your own isolated virtual network from scratch—deciding which resources are reachable from the internet, which stay private, how traffic flows between tiers, and how private containers reach AWS APIs without paying unnecessary hourly fees. This chapter teaches cloud networking from first principles and walks through [`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf) and [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf).

## AWS Accounts, Regions, Availability Zones, and VPCs

An **AWS Account** is an isolated billing and security boundary. Inside an account, AWS operates geographic **Regions** (such as `us-east-1`), and each Region contains multiple physically separated **Availability Zones (AZs)** with independent power and networking.

A **VPC (Virtual Private Cloud)** is your private, software-defined network inside a Region. In [`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf#L1-L6), `aws_vpc.main` (`[TERRAFORM SOURCE ONLY]`) reserves the **CIDR** block `10.40.0.0/16` (65,536 private IPv4 addresses) with `enable_dns_hostnames = true` and `enable_dns_support = true` so private DNS resolution works inside the VPC.

## Two-AZ Subnets, Route Tables, and Internet Gateways

[`infra/aws/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/main.tf#L1-L9) slices the first two available AZs (`local.azs`) and divides `10.40.0.0/16` into four `/24` **subnets** (256 IPs each):
- **Public Subnets (`10.40.0.0/24` and `10.40.1.0/24`):** Attached to `aws_route_table.public`, which sends `0.0.0.0/0` (default internet-bound traffic) to `aws_internet_gateway.main` (**IGW**). Notice `map_public_ip_on_launch = false` prevents accidental public IP assignment. When `var.public_alb` is `true`, the Application Load Balancer (ALB) sits here.
- **Private Subnets (`10.40.10.0/24` and `10.40.11.0/24`):** Attached to `aws_route_table.private`, which has **no** route to the Internet Gateway. Both ECS Fargate tasks (`assign_public_ip = false`) and RDS PostgreSQL (`publicly_accessible = false`) live here, and when `var.public_alb` is `false`, the internal ALB sits here too (`infra/aws/alb.tf`).

## Private Connectivity Without NAT (VPC Endpoints vs. NAT Gateway)

Private ECS tasks still need to pull Docker images from ECR, read secrets from Secrets Manager, and write logs to CloudWatch. Normally, private subnets reach AWS APIs through a **NAT Gateway**—which costs roughly `~$32/month` idle plus data fees.

Instead, `network.tf` (`[TERRAFORM SOURCE ONLY]`) disables NAT by default (`enable_nat_gateway = false`) and provisions five **VPC Endpoints**:
1. **Four Interface Endpoints (`ecr.api`, `ecr.dkr`, `logs`, `secretsmanager`):** Place private elastic network interfaces inside `aws_subnet.private` with `private_dns_enabled = true` so AWS API traffic never leaves the VPC.
2. **One S3 Gateway Endpoint:** Attached to `aws_route_table.private` at zero hourly cost so ECR can download container image layers stored in S3.

If an operator needs the monitor to probe *external* internet URLs (like `githubstatus.com`), setting `enable_nat_gateway = true` creates a single `aws_nat_gateway` in `public[0]` and adds `0.0.0.0/0` in `aws_route_table.private`. Using a single NAT saves cost over two NATs, with one trade-off: if `azs[0]` fails, outbound internet probing fails until recovered.

## Stateful Security Groups and Traffic Chaining (`ALB → ECS → RDS`)

A **Security Group** is a virtual, **stateful firewall** attached to network interfaces: if an inbound rule permits a request, the return response is automatically allowed without a separate outbound rule. [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf) enforces **least-privilege traffic chaining**:

```text
Internet / VPC Clients
   | (80/443)
   v
[ALB SG] ---> (:8088/:9090) ---> [ECS SG] ---> (:5432) ---> [RDS SG]
                                    |
                                    +---> (:443) ---> [VPC Endpoints SG]
```

- **`aws_security_group.alb`:** Allows inbound `80` and `443` from `0.0.0.0/0` (when `public_alb = true`) or VPC CIDR (when internal), and allows outbound `8088`/`9090` to VPC CIDR.
- **`aws_security_group.ecs`:** Allows inbound `8088` and `9090` **strictly from `aws_security_group.alb.id`**, outbound `5432` **strictly to `aws_security_group.rds.id`**, and outbound `443` to VPC CIDR (plus `0.0.0.0/0` only when `enable_nat_gateway` is `true`).
- **`aws_security_group.rds`:** Allows inbound `5432` **strictly from `aws_security_group.ecs.id`**. Neither the internet nor any other VPC resource can connect to PostgreSQL.

## What Terraform Static Checks Prove—and What They Do Not

Passing `terraform fmt`, `validate`, `tflint`, `trivy`, and `checkov` in CI proves the network definitions are syntactically valid and follow security rules. It does **not** prove live packet routing, VPC endpoint DNS resolution, or AZ failover (`[NOT DEPLOYED]`).

## Production Scenario (Source-Only): External Probe Timeouts With `enable_nat_gateway = false`

Suppose an operator deploys `infra/aws/` (`[TERRAFORM SOURCE ONLY]`) with default `enable_nat_gateway = false` and configures `SERVICES_JSON` to monitor `https://www.githubstatus.com/...`. Because private subnets have VPC endpoints for AWS services only and no `0.0.0.0/0` NAT route, ECS pulls the image and connects to RDS normally, but every external `githubstatus` probe times out after `2.0s` (`TimeoutError`). Enabling `enable_nat_gateway = true`—or probing only internal VPC targets—resolves the design mismatch.

---

## 1. Chapter Summary
[`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf) and [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf) (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) define a 2-AZ `10.40.0.0/16` VPC separating public subnets (IGW + optional public ALB) from private subnets (ECS Fargate + RDS PostgreSQL 16). Four VPC Interface Endpoints plus an S3 Gateway Endpoint provide private AWS API access without requiring a NAT Gateway by default, while stateful security groups strictly chain `ALB → ECS → RDS`.

## 2. Key Terms
- **VPC & CIDR (`10.40.0.0/16`):** Isolated virtual network and its IP address range.
- **Public vs. Private Subnet:** Subnets with a route to an Internet Gateway versus subnets isolated from direct internet access.
- **VPC Interface / Gateway Endpoints:** Private AWS service access inside the VPC without traversing the public internet or a NAT Gateway.
- **Security-Group Chaining:** Referencing upstream security group IDs (`alb` → `ecs` → `rds`) instead of wide CIDR blocks.

## 3. Architecture Decision
**Decision:** Disable `enable_nat_gateway` by default, use VPC Interface + S3 Gateway Endpoints for ECR/Logs/Secrets Manager, and chain security groups `ALB → ECS → RDS`.
**Why:** Eliminates idle NAT Gateway charges (~$32/mo) for internal-only deployments and enforces least-privilege network segmentation.

## 4. Failure Model (`[TERRAFORM SOURCE ONLY]`)
- **External HTTP targets probed with `enable_nat_gateway = false`:** Probes time out (`TimeoutError`) because private subnets have no `0.0.0.0/0` route.
- **Single-AZ failure when `enable_nat_gateway = true`:** A single NAT Gateway in `public[0]` creates a single point of failure for outbound internet probes.
- **Direct access attempt to RDS port `5432`:** Dropped by `aws_security_group.rds` unless originating from `aws_security_group.ecs.id`.

## 5. Production Exercise
Inspect [`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf) and [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf) and run static validation without AWS credentials:

```bash
terraform -chdir=infra/aws fmt -check -recursive && terraform -chdir=infra/aws init -backend=false && terraform -chdir=infra/aws validate
```

Verify how `aws_vpc_security_group_ingress_rule.rds_from_ecs` references `aws_security_group.ecs.id` rather than `aws_vpc.main.cidr_block`.

## 6. Interview Explanation
> *"In our source-only AWS Terraform, we built a 2-AZ `10.40.0.0/16` VPC where ECS Fargate and RDS sit in private subnets with no public IPs. Security groups chain strictly from ALB to ECS (`8088`/`9090`) to RDS (`5432`). To avoid idle NAT Gateway costs, private tasks pull ECR images, fetch secrets, and ship logs through VPC Interface and S3 Gateway Endpoints, with NAT Gateway kept as an optional flag if external internet probing is required."*

## 7. Review Questions
1. How do private ECS tasks pull ECR container images when `enable_nat_gateway = false`?
2. Why does `aws_security_group.rds` reference `aws_security_group.ecs.id` instead of `10.40.0.0/16`?
3. What happens if `public_alb = false` in `infra/aws/alb.tf`?

## 8. Next Chapter Link
Next: **Chapter 25: AWS Architecture** (`25-aws-architecture.md`), where we examine the ALB, ECS Fargate, RDS PostgreSQL 16, ECR, Secrets Manager, CloudWatch, SNS, and AWS Budgets in detail (`[TERRAFORM SOURCE ONLY]`).

## 9. Sources and Evidence
- **VPC, subnets, routes, NAT & endpoints:** [`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf), [`infra/aws/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/main.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Chained security groups:** [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **ALB, ECS & RDS subnet placement:** [`infra/aws/alb.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/alb.tf), [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf), [`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Static IaC CI checks:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`terraform-validation`, `tflint`, `trivy-terraform-scan`, `checkov-policy-scan`, run `53267281225`) `[CI-VERIFIED]`
- **Not verified:** Live AWS VPC packet routing, endpoint DNS resolution, and AZ failover (`[NOT DEPLOYED]`).
