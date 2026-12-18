# CMEK Encryption, Backups, and Observability

Configure Cloud Key Management Service (Cloud KMS) Customer-Managed Encryption
Keys (CMEK), isolated backup traffic, and native Cloud Monitoring for Oracle
Database@Google Cloud.

## Cloud KMS CMEK Configuration

Transparent Data Encryption (TDE) at rest and TLS 1.2+ / mTLS in transit are
always enabled by default. When configuring **Cloud KMS CMEK**, satisfy all four
rules:

1. **Multi-region macro-region key**: Create the Cloud KMS `KeyRing` and
   symmetric `CryptoKey` as a **multi-region** key matching the database's
   macro-region (for example, `us` for `us-east4` or `europe` for EU regions).
   Oracle Database@Google Cloud supports only multi-region symmetric keys and
   rejects single-region keys with `KMS_KEY_REGION_MISMATCH`.
2. **Per-resource service agent identity**: Provision the database or VM cluster
   first — Oracle Database@Google Cloud automatically creates a unique service
   agent per resource with no permissions by default. Do **not** bind the
   project-wide API service agent
   (`service-{project_number}@gcp-sa-oracledatabase.iam.gserviceaccount.com`) or
   the default Compute Engine service account
   (`-compute@developer.gserviceaccount.com`). Retrieve the per-resource
   Principal ID from:
   - **Autonomous Database**: Console -> **Oracle-managed service account**
     section (unique per database).
   - **Exadata Dedicated / Exascale VM Clusters**: Console -> **Identity
     Connector** section (ensure status is `Connected`; also exposed as
     `identity_connector.service_agent_email` in Terraform).
3. **IAM bindings on the CryptoKey**: Grant **both**
   `roles/cloudkms.cryptoKeyEncrypterDecrypter` and `roles/cloudkms.viewer` to
   that per-resource Principal ID:
   ```bash
   CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:oracle-database-at-google-cloud-onboarding)" \
   gcloud kms keys add-iam-policy-binding {key_name} \
     --keyring={keyring_name} \
     --location={macro_region} \
     --member="serviceAccount:{resource_service_agent_email}" \
     --role="roles/cloudkms.cryptoKeyEncrypterDecrypter" \
     --project={project_id}

   CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:oracle-database-at-google-cloud-onboarding)" \
   gcloud kms keys add-iam-policy-binding {key_name} \
     --keyring={keyring_name} \
     --location={macro_region} \
     --member="serviceAccount:{resource_service_agent_email}" \
     --role="roles/cloudkms.viewer" \
     --project={project_id}
   ```
4. **Attach the key in Console / API**: `hashicorp/google` does not expose a
   `kms_key` attribute on `google_oracle_database_autonomous_database`.
   - **Autonomous Database**: Open the database in the Google Cloud console ->
     **Encryption** -> **Manage** -> **Google Cloud customer-managed key** (or
     update via REST API). Rotation requires assigning a new Cloud KMS key
     (`cloudkms` key versioning is not supported).
   - **Exadata / Exascale VM Clusters**: Discover and register the key in the
     OCI Console after verifying the Identity Connector shows `Connected`.

See [CMEK overview](https://docs.cloud.google.com/oracle/database/docs/cmek.md)
and [Use CMEK](https://docs.cloud.google.com/oracle/database/docs/use-cmek.md).

## Backups and Monitoring

- **Autonomous Database**: Automated daily backups with 1-60 day retention
  (`backup_retention_period_days`) and PITR; set
  `operations_insights_state = "ENABLED"` inside `properties {}` for Operations
  Insights.
- **Exadata / Exascale / BaseDB**: Route RMAN backups over `BACKUP_SUBNET`
  (`purpose = "BACKUP_SUBNET"`) to OCI Object Storage, Autonomous Recovery
  Service, or Cloud Storage via Private Google Access. Enable diagnostics inside
  `properties {}` using `diagnostics_data_collection_options` on
  `google_oracle_database_cloud_vm_cluster`, or `data_collection_options` on
  `google_oracle_database_exadb_vm_cluster` and
  `google_oracle_database_db_system`.
- **Cloud Monitoring and Cloud Logging**: Metrics export automatically under
  `oracledatabase.googleapis.com/*`, and Admin Activity / Data Access events log
  to Cloud Logging
  (`https://docs.cloud.google.com/oracle/database/docs/view-audit-logs.md`).
