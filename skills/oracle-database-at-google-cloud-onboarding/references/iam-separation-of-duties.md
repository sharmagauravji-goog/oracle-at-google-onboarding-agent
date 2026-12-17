# Enterprise Separation of Duties (IAM & Isolated State)

Split enterprise Oracle Database@Google Cloud provisioning into separate IAM
boundaries and isolated Terraform state files so Network, Infrastructure, and
DBA teams operate with least privilege.

## Team Boundaries and Least-Privilege Roles

| Team | Owned Resources | Required IAM Roles | State Outputs / Inputs |
| :--- | :--- | :--- | :--- |
| **Procurement** | Marketplace Private Offer / PAYG order; initial OCI link | `roles/billing.admin`, `roles/consumerprocurement.orderAdmin`, `roles/oracledatabase.admin` (initial link) | Entitlement ID (console/billing) |
| **Network** | `google_oracle_database_odb_network`, `google_oracle_database_odb_subnet` (`CLIENT_SUBNET`, `BACKUP_SUBNET`) | `roles/oracledatabase.networkAdmin`, `roles/compute.networkAdmin` (or Shared VPC network user permissions) | Outputs `odb_network_name`, `client_odb_subnet_name`, `backup_odb_subnet_name` |
| **Infrastructure** | `google_oracle_database_cloud_exadata_infrastructure` or `google_oracle_database_exascale_db_storage_vault` | `roles/oracledatabase.cloudExadataInfrastructureAdmin`, `roles/oracledatabase.exascaleDbStorageVaultAdmin`, `roles/oracledatabase.viewer` | Outputs `exadata_infrastructure_name` or `exascale_vault_name` |
| **Database (DBA)** | `google_oracle_database_autonomous_database`, `google_oracle_database_cloud_vm_cluster`, `google_oracle_database_exadb_vm_cluster`, `google_oracle_database_db_system` | Workload role (`roles/oracledatabase.autonomousDatabaseAdmin`, `roles/oracledatabase.cloudVmClusterAdmin`, `roles/oracledatabase.exadbVmClusterAdmin`, or `roles/oracledatabase.dbSystemAdmin`) plus `*User` / `roles/oracledatabase.viewer` (for example `roles/oracledatabase.cloudExadataInfrastructureUser`, `roles/oracledatabase.odbSubnetUser`) | Consumes upstream IDs via `terraform_remote_state` outputs or input variables |

## Guardrails

- **Never grant `roles/owner`, `roles/editor`, or `roles/compute.networkAdmin`
  to the DBA team.** Downstream DBAs only need `roles/oracledatabase.viewer` to
  read pre-provisioned ODB networks, subnets, and Exadata infrastructure.
- **Maintain separate Terraform root modules and state backends** per team (for
  example, distinct GCS state prefixes `network/`, `infra/`, `database/`).
- **Pass resource names/IDs across layers via outputs and variables**
  (`var.existing_odb_network`, `var.existing_client_odb_subnet`,
  `var.existing_backup_odb_subnet`, `var.existing_exadata_infrastructure`) so
  downstream `terraform apply` runs never alter VPCs or ODB subnets.

For full predefined role definitions, see [IAM overview](https://docs.cloud.google.com/oracle/database/docs/iam-overview.md) and [IAM roles](https://docs.cloud.google.com/oracle/database/docs/iam-roles.md).
