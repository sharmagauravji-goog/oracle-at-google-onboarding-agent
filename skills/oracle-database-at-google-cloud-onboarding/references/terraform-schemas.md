# Terraform (`hashicorp/google`) Resource Schemas and State Security

Use `hashicorp/google` (`>= 7.0.0`) `google_oracle_database_*` resources for all
infrastructure. Never generate `oci_core_vcn`, `oci_core_subnet`, or
`oci_database_autonomous_database` resources via the `oci` provider.

## Top-Level vs. Nested `properties {}` Placement

| Resource | Top-Level Arguments | Nested inside `properties {}` |
| :--- | :--- | :--- |
| `google_oracle_database_odb_network` | `location`, `network`, `odb_network_id`, `project`, `gcp_oracle_zone`, `deletion_protection` | None |
| `google_oracle_database_odb_subnet` | `cidr_range`, `location`, `odb_subnet_id`, `odbnetwork` (**no underscore**), `purpose`, `deletion_protection` | None |
| `google_oracle_database_autonomous_database` | `autonomous_database_id`, `location`, `database`, `odb_network`, `odb_subnet`, `cidr`, `deletion_protection`, `admin_password` | `compute_count`, `data_storage_size_tb`, `data_storage_size_gb`, `db_version`, `db_workload`, `license_type`, `is_auto_scaling_enabled`, `mtls_connection_required`, `operations_insights_state`, `backup_retention_period_days` |
| `google_oracle_database_cloud_exadata_infrastructure` | `cloud_exadata_infrastructure_id`, `location`, `gcp_oracle_zone`, `display_name`, `deletion_protection` | `shape`, `compute_count`, `storage_count`, `maintenance_window` |
| `google_oracle_database_cloud_vm_cluster` | `cloud_vm_cluster_id`, `exadata_infrastructure`, `location`, `odb_network`, `odb_subnet`, `backup_odb_subnet`, `deletion_protection` | `gi_version`, `cpu_core_count`, `data_storage_size_tb`, `db_node_storage_size_gb`, `memory_size_gb`, `license_type`, `ssh_public_keys`, `hostname_prefix`, `diagnostics_data_collection_options` (`diagnostics_events_enabled`, `health_monitoring_enabled`, `incident_logs_enabled`) |
| `google_oracle_database_exascale_db_storage_vault` | `exascale_db_storage_vault_id`, `display_name`, `location`, `gcp_oracle_zone`, `deletion_protection` | `exascale_db_storage_details`, `additional_flash_cache_percent`, `time_zone` |
| `google_oracle_database_exadb_vm_cluster` | `exadb_vm_cluster_id`, `display_name`, `location`, `odb_network`, `odb_subnet`, `backup_odb_subnet`, `deletion_protection` | `grid_image_id`, `shape_attribute`, `node_count`, `enabled_ecpu_count_per_node`, `exascale_db_storage_vault`, `license_model`, `ssh_public_keys`, `vm_file_system_storage` |
| `google_oracle_database_db_system` | `db_system_id`, `display_name`, `location`, `odb_network`, `odb_subnet`, `gcp_oracle_zone`, `deletion_protection` | `shape`, `compute_count`, `compute_model`, `initial_data_storage_size_gb`, `database_edition`, `license_model`, `node_count`, `db_system_options` (`storage_management`), `db_home` (`database.admin_password`, `database.tde_wallet_password`) |

## Preventing Plaintext Password Exposure

1. **Never hardcode a literal password** in `.tf` or `.tfvars` files.
2. **State persistence reality**: `hashicorp/google` exposes `admin_password`
   (it does not support write-only `admin_password_wo`), so the value is stored
   in `terraform.tfstate`. Explicitly warn users about this.
3. **Mitigate state exposure**: Inject `admin_password` at runtime via
   `TF_VAR_admin_password` or `data.google_secret_manager_secret_version`, and
   store state in an encrypted, IAM-restricted remote Cloud Storage backend with
   versioning and least-privilege access (never commit `.tfvars`).
4. **CMEK configuration**: `google_oracle_database_autonomous_database` does not
   expose a `properties.kms_key` attribute in `hashicorp/google`; enable CMEK
   via the Google Cloud console or the REST API (see
   [CMEK, Backups, and Monitoring](cmek-encryption-monitoring.md)).

```terraform
variable "admin_password" {
  type      = string
  sensitive = true
}

resource "google_oracle_database_autonomous_database" "orders" {
  project                = "my-project"
  location               = "us-east4"
  autonomous_database_id = "orders-adb-prod"
  database               = "ORDERS"
  odb_network            = var.existing_odb_network
  odb_subnet             = var.existing_client_odb_subnet
  deletion_protection    = true

  # Inject via TF_VAR_admin_password or Secret Manager and store state in an
  # encrypted, access-controlled Cloud Storage backend (admin_password persists
  # in state).
  admin_password = var.admin_password

  properties {
    compute_count            = 4
    data_storage_size_tb     = 1
    db_version               = "23ai"
    db_workload              = "OLTP"
    license_type             = "LICENSE_INCLUDED"
    is_auto_scaling_enabled  = true
    mtls_connection_required = true
  }
}
```

Run `python3 scripts/validate_odb_onboarding.py hcl --dir {tf_dir}` to detect
`oci_*` resources, `odb_network` typos on subnets, misplaced `properties {}`
attributes, literal passwords, and missing `deletion_protection = true`. See
[Terraform reference](https://docs.cloud.google.com/oracle/database/docs/terraform.md).
