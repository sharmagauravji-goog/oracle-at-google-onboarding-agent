# Day-0 to Day-1 Onboarding Lifecycle

Guide users through Google Cloud prerequisites, Google Cloud Marketplace
procurement, OCI account linking, and My Oracle Support (MOS) registration
before provisioning ODB networks or databases.

## Prerequisites and API Enablement

Ensure all four prerequisites are verified before creating resources:

1. **Project and billing**: Confirm the project (`gcloud config set project {project_id}`) has an active Cloud Billing account attached.
2. **Authentication**: Authenticate via `gcloud auth login` (CLI), `gcloud auth application-default login` (Terraform / SDKs), or `GOOGLE_APPLICATION_CREDENTIALS`.
3. **Google Cloud CLI installation**: If `gcloud` is missing, direct the user to [Install the Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md) and wait for confirmation.
4. **Enable APIs** (enabling `oracledatabase.googleapis.com` also enables core
   Compute Engine, Cloud DNS, Network Connectivity Center (NCC), and Cloud OS
   Login dependencies; add `servicenetworking.googleapis.com` and
   `cloudkms.googleapis.com` for peering and CMEK):

```bash
CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:oracle-database-at-google-cloud-onboarding)" \
gcloud services enable \
  oracledatabase.googleapis.com \
  compute.googleapis.com \
  servicenetworking.googleapis.com \
  cloudkms.googleapis.com \
  --project={project_id}
```

For AI-assisted provisioning, consider the official [Oracle Database@Google Cloud remote MCP server](https://docs.cloud.google.com/oracle/database/docs/use-oracledatabase-mcp.md) (requires `roles/mcp.toolUser` and Secret Manager secrets for database passwords).

## Google Cloud Marketplace Procurement

Oracle Database@Google Cloud is procured through **Cloud Marketplace** and
billed on the customer's **Google Cloud invoice** — never claim Cloud
Marketplace-procured infrastructure is billed on a separate OCI invoice.

| Model | Best For | Required IAM Roles | Notes |
| :--- | :--- | :--- | :--- |
| **Private Offer** | Production Exadata, Exascale, BaseDB, committed ADB | `roles/billing.admin`, `roles/consumerprocurement.orderAdmin` | Draws down Google Cloud committed spend; supports BYOL and License Included |
| **Pay-As-You-Go (PAYG)** | Elastic ADB, Exascale PoCs, on-demand workloads | `roles/billing.admin`, `roles/consumerprocurement.orderAdmin` | Metered usage billed on Google Cloud invoice |

Accepting a Private Offer or subscribing to PAYG activates an `entitlement_id` on the billing account. See [Purchase and billing](https://docs.cloud.google.com/oracle/database/docs/purchase-and-billing.md) and [Google Cloud pricing](https://cloud.google.com/pricing).

## OCI Account and Tenancy Linking

Complete account linking before provisioning Terraform database resources
(`roles/oracledatabase.admin` plus procurement roles for initial setup):

1. Open the Google Cloud console -> **Oracle Database@Google Cloud** -> **Account setup**.
2. Choose **Create a new OCI account** (greenfield partner-linked tenancy with
   automatic `MulticloudLink` compartment) or **Link an existing OCI account**
   (authenticate in your OCI home region as an OCI Tenancy Administrator in
   `Administrators`).
3. Confirm the Cloud Marketplace entitlement status shows `ACTIVE` in the
   Google Cloud console (and that account setup is linked to the target billing
   account and project).

## My Oracle Support (MOS) and CSI Registration

Registering the **Customer Support Identifier (CSI)** in My Oracle Support is
required for collaborative Google Cloud + Oracle operational support:

1. Locate the **CSI number** in OCI Console (`Governance & Administration -> Tenancy Management -> Tenancy Details`) or the Oracle welcome email after OCI linking finishes.
2. Sign in to `https://support.oracle.com`, open **Settings -> My Account ->
   Request Access**, and enter the Oracle Database@Google Cloud CSI number
   (also link existing BYOL CSIs if bringing licenses).
3. Approve Customer User Administrator (CUA) access if not the first user on the CSI. See [Get support](https://docs.cloud.google.com/oracle/database/docs/get-support.md).

## Teardown Guidance

Before tearing down test or PoC environments, ask the user for explicit
confirmation, disable `deletion_protection = false` in Terraform, and run
`terraform destroy` rather than leaving idle billable clusters running.
