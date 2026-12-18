# ODB Network Topologies and CIDR Rules

Design Oracle Database@Google Cloud connectivity using
`google_oracle_database_odb_network` and separate
`google_oracle_database_odb_subnet` resources, never OCI-native VCN resources.

## Mandatory Sizing and Subnet Rules

1. **Minimum `/28` prefix**: Every `google_oracle_database_odb_subnet` requires
   a CIDR prefix of `/28` (16 IPs) or larger (such as `/27` to `/24`). Prefix
   lengths smaller than `/28` (`/29`, `/30`) are rejected.
2. **Separate non-overlapping `CLIENT` and `BACKUP` subnets**: Never share one
   subnet for both client SQL traffic and RMAN backup traffic. Provision
   distinct, non-overlapping subnets that also do not overlap with the peered
   VPC CIDRs:
   - `purpose = "CLIENT_SUBNET"`: Required for Autonomous Database, Exadata VM Cluster, Exascale VM Cluster, and BaseDB.
   - `purpose = "BACKUP_SUBNET"`: Required alongside `CLIENT_SUBNET` for Exadata Dedicated (`cloud_vm_cluster`) and Exascale (`exadb_vm_cluster`).
3. **Exact HCL attribute spelling**: Use `odbnetwork` (no underscore) on `google_oracle_database_odb_subnet`, and `odb_network` on workload resources.
4. **No manual cross-cloud VPN/Interconnect required**:
   `google_oracle_database_odb_network` provisions four Google-managed Partner
   Interconnect VLAN attachments and a managed Cloud Router automatically (not
   VPC Network Peering, so `export_custom_routes` / `import_custom_routes` on
   peering do not apply).
5. **Always specify client connectivity DNS and routing requirements**: Whenever
   answering ODB network or subnet design questions (including CIDR sizing
   prompts), explicitly cover Private DNS forwarding/zones for
   `*.oraclevcn.com` in the linked VPC, plus Shared VPC host/service-project
   roles (`roles/oracledatabase.odbSubnetUser` in the host project) or Network
   Connectivity Center (NCC) hybrid spoke routing when clients connect across
   projects, spokes, or on-premises links.

Validate CIDRs deterministically before writing Terraform:

```bash
python3 scripts/validate_odb_onboarding.py cidrs \
  --vpc-cidr 10.40.0.0/16 \
  --client-cidr 10.41.1.0/24 \
  --backup-cidr 10.41.2.0/24
```

## Supported Network Topologies

| Topology | Placement | Routing & DNS Requirements |
| :--- | :--- | :--- |
| **Standalone Single-Project VPC** | VPC and Oracle Database@Google Cloud resources in one project | Private DNS forwarding for `*.oraclevcn.com` configured automatically into linked VPC |
| **Shared VPC** | Shared VPC, ODB network, and ODB subnets in **host project** (same project as linked billing account); database resources in service projects | Grant service-project DBAs `roles/oracledatabase.odbSubnetUser` in the **host project** (not `roles/compute.networkUser`); configure Cloud DNS forwarding in host VPC |
| **Hybrid Hub-and-Spoke (NCC)** | App spokes or on-prem over Cloud Interconnect / HA VPN + NCC | Attach the four Google-managed Partner Interconnect VLAN attachments as an NCC hybrid spoke with `--site-to-site-data-transfer` (do not attach the routing VPC as a VPC spoke to the same hub); add Cloud DNS peering zones from workload VPC spokes to the routing VPC and an inbound DNS server policy in the routing VPC for on-premises clients (customer-managed Cloud Router custom route advertisements apply to the non-NCC hybrid pattern) |

```mermaid
flowchart LR
    subgraph Hub["Hub / Shared VPC (Cloud DNS *.oraclevcn.com)"]
        App["App VMs / GKE / Cloud Interconnect + NCC"]
    end
    subgraph ODB["google_oracle_database_odb_network"]
        Client["CLIENT_SUBNET (>= /28)"]
        Backup["BACKUP_SUBNET (>= /28)"]
        DB["ADB / Exadata / Exascale / BaseDB"]
        Client --> DB
        Backup -. "RMAN" .-> DB
    end
    App <== "Private SQL / SCAN DNS" ==> Client
```

See [Configure VPC](https://docs.cloud.google.com/oracle/database/docs/configure-vpc.md) and [Create an ODB network](https://docs.cloud.google.com/oracle/database/docs/create-odb-network.md).
