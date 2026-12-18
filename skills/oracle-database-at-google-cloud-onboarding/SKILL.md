---
name: oracle-database-at-google-cloud-onboarding
description: >-
  Guides Day-0 through Day-2 onboarding for Oracle Database@Google Cloud
  (Autonomous Database, Exadata VM Clusters, Exascale, and BaseDB), covering
  Google Cloud Marketplace procurement, OCI tenancy linking, least-privilege IAM
  separation of duties, ODB networking, CMEK, Terraform schemas, and Day-2
  ForceNew safeguards. Use when onboarding, architecting, validating CIDRs, or
  writing Terraform for Oracle Database@Google Cloud. Don't use for choosing
  which Google Cloud database product to adopt (use cloud-databases-onboarding)
  or standalone OCI deployments without Google Cloud.
metadata:
  category: Databases
  version: "1.0.0"
  publisher: google
---

# Oracle Database@Google Cloud Onboarding

Guide enterprise customers from Day-0 Cloud Marketplace procurement through
Day-1 Terraform provisioning and Day-2 scaling on Oracle Database@Google Cloud
(`oracledatabase.googleapis.com`).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, read and
follow [Usage Attribution](references/attribution.md) so CLI and HTTP telemetry
stays properly tagged without leaking into generated Terraform templates.

## Prerequisites and Regional Defaults

Verify these requirements before running deployment or validation commands
because first-time failures typically trace back to unset projects, disabled
APIs, missing credentials, or unlinked billing:

1. **Project and billing**: Select a project
   (`gcloud config set project {project_id}`) linked to an active Cloud Billing
   account; see [Google Cloud pricing](https://cloud.google.com/pricing).
2. **Authentication**: Ensure `gcloud auth login` (CLI) or
   `gcloud auth application-default login` (Terraform) is configured; direct
   users without `gcloud` to
   [Install the Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md)
   instead of installing software automatically.
3. **Regional defaults**: Recommend a supported Oracle Database@Google Cloud
   region such as `us-east4` (or `us-west3` / `europe-west2`) and check
   availability at
   [Google Cloud locations](https://cloud.google.com/about/locations) and
   [Oracle Database@Google Cloud overview](https://docs.cloud.google.com/oracle/database/docs/overview.md).
4. **Teardown guard**: Ask for explicit user confirmation before setting
   `deletion_protection = false` or destroying cost-incurring clusters.

## Onboarding Workflow

Select only the reference guides needed for the user's stage so context stays
focused:

| Stage / Question | Reference Guide | Key Guardrails |
| :--- | :--- | :--- |
| Procurement, OCI linking, MOS/CSI | [Onboarding Lifecycle](references/onboarding-lifecycle.md) | Billing flows through Cloud Marketplace (not a separate OCI invoice); register CSI in MOS |
| Multi-team IAM and state split | [Separation of Duties](references/iam-separation-of-duties.md) | Isolate Network, Infra, and DBA state; never grant `roles/owner`, `roles/editor`, or `roles/compute.networkAdmin` to DBAs |
| VPC, ODB subnets, DNS, routing | [Networking Topologies](references/networking-topologies.md) | Minimum `/28` CIDR; separate non-overlapping `CLIENT_SUBNET` and `BACKUP_SUBNET`; configure `*.oraclevcn.com` DNS |
| `hashicorp/google` HCL authoring | [Terraform Schemas](references/terraform-schemas.md) | Never use `oci_*` resources; keep `odb_network`/`odb_subnet` top-level; nest sizing inside `properties {}`; pass `admin_password` via `TF_VAR_*` / Secret Manager with locked-down encrypted state |
| Cloud KMS CMEK, backups, logs | [CMEK, Backups, Monitoring](references/cmek-encryption-monitoring.md) | Grant `roles/cloudkms.cryptoKeyEncrypterDecrypter` and `roles/cloudkms.viewer` to the per-resource service agent on a multi-region symmetric key matching the macro-region |
| Scaling vs. CIDR/cluster changes | [Day-2 ForceNew Safety](references/day2-forcenew-safety.md) | Verify `deletion_protection = true` and `terraform plan`; `properties` scaling on `autonomous_database` and `cloud_vm_cluster` is `ForceNew` in Terraform (scale via Console/`gcloud` + `ignore_changes`) |

## Check-Before-Mutate Validation Loop

Run
[the deterministic onboarding validator](scripts/validate_odb_onboarding.py)
whenever designing CIDRs, generating Terraform, or evaluating Day-2 edits so
schema and blast-radius errors are caught before `terraform apply`:

1. **Validate network CIDRs** before drafting ODB subnet HCL (add
   `--require-backup` for Exadata Dedicated and Exascale):
   ```bash
   python3 scripts/validate_odb_onboarding.py cidrs \
     --vpc-cidr {vpc_cidr} \
     --client-cidr {client_subnet_cidr} \
     --backup-cidr {backup_subnet_cidr}
   ```
2. **Validate generated HCL** for `oci_*` hallucinations, `odbnetwork` vs.
   `odb_network` spelling, misplaced `properties {}` attributes, literal
   passwords, and `deletion_protection = true`:
   ```bash
   python3 scripts/validate_odb_onboarding.py hcl --dir {tf_dir}
   ```
3. **Validate Day-2 edits** before modifying live configurations:
   ```bash
   python3 scripts/validate_odb_onboarding.py day2-diff \
     --before {existing_tf_file} \
     --after {proposed_tf_file}
   ```
4. If any check exits non-zero, inspect the JSON errors on stdout, fix the
   configuration or CIDR plan, and re-run until `valid` / `safe_day2_change`
   returns `true`. Ask for explicit user approval before executing any `gcloud`
   or `terraform apply` command that mutates cloud resources.
