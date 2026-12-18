# Day-2 Scaling and ForceNew Blast-Radius Safety

Distinguish safe online in-place scaling attributes from immutable `ForceNew`
attributes before modifying live production Terraform configurations.

## Safe Online Updates vs. Destructive `ForceNew` Attributes

| Resource | Safe In-Place Attributes | Immutable `ForceNew` Attributes (Destroy + Recreate!) |
| :--- | :--- | :--- |
| `google_oracle_database_odb_subnet` | `labels`, `deletion_protection` | `cidr_range`, `odbnetwork`, `purpose`, `odb_subnet_id`, `location`, `project` |
| `google_oracle_database_odb_network` | `labels`, `deletion_protection` | `odb_network_id`, `network`, `gcp_oracle_zone`, `location`, `project` |
| `google_oracle_database_autonomous_database` | `labels`, `deletion_protection` | `properties` (`compute_count`, `data_storage_size_tb`, `is_auto_scaling_enabled`, `license_type`, etc.), `admin_password`, `autonomous_database_id`, `database`, `odb_network`, `odb_subnet`, `cidr`, `location`, `project` |
| `google_oracle_database_cloud_exadata_infrastructure` | `labels`, `deletion_protection` | `properties` (`shape`, `compute_count`, `storage_count`, `maintenance_window`), `cloud_exadata_infrastructure_id`, `gcp_oracle_zone`, `location`, `project` |
| `google_oracle_database_cloud_vm_cluster` | `labels`, `deletion_protection` | `properties` (`cpu_core_count`, `data_storage_size_tb`, `db_node_storage_size_gb`, `memory_size_gb`, `ssh_public_keys`, `license_type`, `gi_version`, `hostname_prefix`, `diagnostics_data_collection_options`), `cloud_vm_cluster_id`, `exadata_infrastructure`, `odb_network`, `odb_subnet`, `backup_odb_subnet`, `location`, `project` |
| `google_oracle_database_exascale_db_storage_vault` | `labels`, `deletion_protection` | `properties` (`exascale_db_storage_details`, `additional_flash_cache_percent`), `exascale_db_storage_vault_id`, `gcp_oracle_zone`, `location`, `project` |
| `google_oracle_database_exadb_vm_cluster` | `labels`, `deletion_protection`, `properties.node_count`, `properties.data_collection_options` | `exadb_vm_cluster_id`, `odb_network`, `odb_subnet`, `backup_odb_subnet`, `exascale_db_storage_vault`, `grid_image_id`, `shape_attribute`, `hostname_prefix`, `enabled_ecpu_count_per_node`, `additional_ecpu_count_per_node`, `ssh_public_keys`, `location`, `project` |
| `google_oracle_database_db_system` | `labels`, `deletion_protection` | `properties` (`compute_count`, `memory_size_gb`, `node_count`, `ssh_public_keys`, `data_collection_options`, `shape`, `database_edition`, `db_system_options.storage_management`, `hostname_prefix`, `db_home.database.admin_password`, `db_home.database.tde_wallet_password`), `db_system_id`, `gcp_oracle_zone`, `odb_network`, `odb_subnet`, `location`, `project` |

## Mandatory Day-2 Procedure

1. **Always explicitly recommend verifying or enabling
   `deletion_protection = true`** on all stateful ODB networks, subnets,
   Exadata infrastructures, and database clusters before applying any Day-2
   change (state the recommendation directly rather than only describing how the
   flag behaves).
2. **Run the Day-2 diff validator** before running Terraform:
   ```bash
   python3 scripts/validate_odb_onboarding.py day2-diff --before current.tf --after proposed.tf
   ```
3. **Never apply `ForceNew` changes blindly in production**, and **never advise
   `terraform apply -auto-approve`** on subnet CIDR, cluster, or `properties`
   mutations. Always recommend inspecting `terraform plan` output carefully
   before applying any Day-2 change.
4. **Scale online outside Terraform when `hashicorp/google` marks fields
   `ForceNew`**:
   - In `hashicorp/google`, `properties` and all nested sizing attributes on
     `google_oracle_database_autonomous_database` and
     `google_oracle_database_cloud_vm_cluster` (including `cpu_core_count`,
     `compute_count`, `data_storage_size_tb`, `memory_size_gb`, and
     `ssh_public_keys`) are `ForceNew: true` and trigger destroy-and-recreate
     if edited in Terraform. Perform online scaling via the Google Cloud
     console, `gcloud`, or OCI Console instead, and add
     `lifecycle { ignore_changes = [properties[0].cpu_core_count] }` (or refresh
     state) so subsequent Terraform runs do not plan replacement.
   - To change an ODB subnet `cidr_range`, provision a new non-overlapping
     `google_oracle_database_odb_subnet` alongside the existing subnet, stand up
     the replacement cluster/database, and migrate workloads using **Oracle Data
     Guard** or **RMAN backup/restore** before retiring the old resource.
