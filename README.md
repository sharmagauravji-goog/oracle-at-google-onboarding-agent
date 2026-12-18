# Oracle@Google Onboarding Agent (`oracle-at-google-onboarding-agent`)

[![Open in Cloud Shell](https://gstatic.com/cloudssh/images/open-btn.svg)](https://ssh.cloud.google.com/cloudshell/editor?cloudshell_git_repo=https://github.com/sharmagauravji-goog/oracle-at-google-onboarding-agent.git&cloudshell_git_branch=main&cloudshell_tutorial=cloudshell_tutorial.md)

An LLM-powered **Oracle@Google Onboarding Agent** built on the official [`google-genai`](https://pypi.org/project/google-genai/) SDK that guides enterprise customers through the **entire Oracle Database@Google Cloud (`oracledatabase.googleapis.com`) onboarding journey**, answers deep architecture questions with anti-hallucination guardrails, generates **Mermaid & ASCII architecture diagrams**, produces **production-ready Day-1 & Day-2 Terraform (`hashicorp/google`)**, and integrates directly into customer IDEs (**VS Code, Cursor, Claude Desktop, Gemini CLI, and Antigravity IDE**) via a built-in **Model Context Protocol (`stdio` MCP) Server**.

---

## Key Capabilities of the Oracle@Google Onboarding Agent

### 1. End-to-End Onboarding Lifecycle & Enterprise Separation of Duties (Anti-Hallucination Grounded)
- **Prerequisites & IAM (`prerequisites_and_iam`)**: Google Cloud Billing Account, Organization Policies (`constraints/compute.vmExternalIpAccess`, Shared VPC constraints), API enablement (`oracledatabase.googleapis.com`, `compute.googleapis.com`, `servicenetworking.googleapis.com`, `cloudkms.googleapis.com`, `monitoring.googleapis.com`, `logging.googleapis.com`), and exact IAM roles (`roles/oracledatabase.admin`, `roles/compute.networkAdmin`, `roles/billing.admin`).
- **Enterprise Separation of Duties (`separation_of_duties`)**: Maps least-privilege IAM roles, owned Terraform resources, separate state file boundaries, and cross-team handoff outputs (`odb_network_name`, `client_odb_subnet_name`, `backup_odb_subnet_name`, `exadata_infrastructure_name`) across four enterprise teams:
  1. **Procurement / Billing Team (`team_role="procurement"`)**: `roles/billing.admin`, `roles/consumerprocurement.orderAdmin`, `roles/oracledatabase.admin` (for initial OCI account link).
  2. **Network Team (`team_role="network"`, `deployment_layer="network_only"`)**: `roles/oracledatabase.networkAdmin` + `roles/compute.networkAdmin`; provisions `google_oracle_database_odb_network` and `google_oracle_database_odb_subnet`.
  3. **Infrastructure Team (`team_role="infrastructure"`, `deployment_layer="infra_only"`)**: `roles/oracledatabase.cloudExadataInfrastructureAdmin` + `roles/oracledatabase.exascaleDbStorageVaultAdmin` + `roles/oracledatabase.viewer`; provisions `google_oracle_database_cloud_exadata_infrastructure` or `google_oracle_database_exascale_db_storage_vault`.
  4. **Database / DBA Team (`team_role="database"`, `deployment_layer="database_only"`)**: workload-specific admin role (`roles/oracledatabase.autonomousDatabaseAdmin`, `roles/oracledatabase.cloudVmClusterAdmin`, `roles/oracledatabase.exadbVmClusterAdmin`, or `roles/oracledatabase.dbSystemAdmin`) + `roles/oracledatabase.viewer`; provisions `google_oracle_database_autonomous_database`, `google_oracle_database_cloud_vm_cluster`, `google_oracle_database_exadb_vm_cluster`, or `google_oracle_database_db_system` consuming upstream network/infra variables without needing `roles/compute.networkAdmin`.
- **Google Cloud Marketplace Procurement (`marketplace_procurement`)**: Side-by-side comparison and step-by-step workflow for **Private Offer** (custom negotiated pricing, CUD drawdown, multi-year terms) vs. **Pay-As-You-Go (PAYG)** (on-demand ECPU/storage billing).
- **OCI Account Linking & Tenancy Federation (`account_linking_and_tenancy`)**: Provisioning a new OCI tenancy vs. linking an existing OCI tenancy in the Partner Portal, verifying active Cloud Marketplace entitlement and account setup in the Google Cloud console, and billing unification on the Google Cloud invoice.
- **My Oracle Support (MOS) & CSI Registration (`support_registration_mos`)**: How the **Customer Support Identifier (CSI)** is generated after OCI linking, associating the CSI in `support.oracle.com`, and joint Google Cloud + Oracle collaborative support routing (`gcloud beta support` <-> MOS SR severity handoff).

### 2. Deep Architecture Domain Grounding
- **ODB Networks & Enterprise Topologies (`odb_networks_and_topologies`)**:
  - `google_oracle_database_odb_network` and `google_oracle_database_odb_subnet` (`CLIENT_SUBNET` and `BACKUP_SUBNET`, minimum `/28` CIDR, non-overlapping IP math).
  - **Topology 1**: Single-Project Standalone VPC + ODB Network.
  - **Topology 2**: Enterprise Shared VPC (Host Project owns VPC/ODB Network; Service Projects host GKE/Compute Engine apps).
  - **Topology 3**: Hybrid / Multi-Region Hub-and-Spoke with **Network Connectivity Center (NCC)**, **Cloud Interconnect (Dedicated/Partner)**, or **HA VPN**, plus **Cloud DNS Private Zones** (`*.oraclevcn.com`) and Inbound/Outbound DNS Forwarding.
- **Backup & Recovery (`backup_and_recovery`)**:
  - Autonomous Database automated backups (1–60 days retention, PITR, Autonomous Data Guard).
  - Exadata VM Cluster / Exascale / BaseDB RMAN backups over `BACKUP_SUBNET` (`purpose = "BACKUP"`) to OCI Object Storage (in the partner region) or Google Cloud Storage (GCS), plus Active Data Guard.
- **Encryption & CMEK (`encryption_and_cmek`)**:
  - Default Oracle TDE at rest and mTLS/Native Network Encryption in transit.
  - **Google Cloud KMS (CMEK)** integration using a **multi-region** symmetric Cloud KMS key matching the macro-region (e.g., `us`, `europe`) and granting **both** `roles/cloudkms.cryptoKeyEncrypterDecrypter` and `roles/cloudkms.viewer` to the **unique per-resource service agent Principal ID** (Oracle-managed service account on Autonomous Database, or Identity Connector `identity_connector.service_agent_email` on Exadata/Exascale VM Clusters) — not the project-wide API service agent.
  - OCI Vault / KMS customer-managed keys.
- **Monitoring & Observability (`monitoring_and_observability`)**:
  - Native **Google Cloud Monitoring** (`oracledatabase.googleapis.com/*` metrics for CPU, storage, IOPS, sessions), **Cloud Logging** (`cloudaudit.googleapis.com/activity`), and **Oracle Operations Insights / Database Management / AWR**.

### 3. Interactive Topology Explorer, Live "Digital Twin" Overlays & Diagram Generator
Generates **Interactive HTML5 / Streamlit CCv2 SVG Topologies**, syntax-verified **Mermaid (`mermaid`)**, and **ASCII** diagrams via CLI, Web Studio, Chat, or IDE MCP Server:
- **Interactive SVG Topology Explorer**: Pan/zoom canvas, live node search, **Click-to-Inspect Resource Drawer** (exact `hashicorp/google` HCL, least-privilege IAM roles, usable `/28` CIDR IP capacity math), and layer toggles (**Separation-of-Duties Team Ownership** color-coding, **CMEK Layer**, **Data Guard DR Layer**, and **Animated DNS/SQL\*Net/RMAN Packet Flows**).
- **Live "Digital Twin" Readiness, 6-Phase Tracker & Day-2 Blast-Radius Overlays**: Dynamically badges diagram nodes as `LIVE VERIFIED` (Green), `WARNING` (Amber), or `BLOCKER` (Red) from live GCP API/IAM/VPC subnet probes (with 1-click copyable `gcloud` remediation commands), overlays **6-Phase Onboarding Progress Tracker** completion state (`COMPLETED`, `IN PROGRESS`, `BLOCKED`, `PENDING`), or overlays `~ SAFE ONLINE` vs. pulsing `-/+ FORCENEW RISK` badges from Day-2 Terraform diffs.
- **Bidirectional "Visual Blueprint-to-Terraform" Canvas**: Edit `project_id`, `region`, `gcp_oracle_zone`, `vpc_cidr`, `client_subnet_cidr`, `backup_subnet_cidr`, `workload_type`, `deployment_layer`, `compute_count`, and `storage_size_tb` inside the diagram with real-time `/28` + RFC1918 overlap validation and 1-click **Sync Blueprint & Generate Golden Terraform** into `./output/`.
- **7 Supported Topologies**:
  - `end_to_end_onboarding`: Complete 6-stage onboarding journey (Prerequisites -> Marketplace Private Offer/PAYG -> OCI Linking -> MOS/CSI Support -> ODB Network -> Terraform Provisioning).
  - `networking_standalone_vpc`: Single-Project VPC connected to `google_oracle_database_odb_network` (`CLIENT_SUBNET` + `BACKUP_SUBNET`).
  - `networking_shared_vpc`: Enterprise Shared VPC Host Project + App Service Projects connected to ODB Network.
  - `networking_hub_and_spoke_ha_dr`: Hybrid On-Premises + Cloud Interconnect/HA VPN + NCC Transit Hub + Private DNS (`*.oraclevcn.com`) + ODB Network + Data Guard DR.
  - `backup_and_recovery`: RMAN over `BACKUP_SUBNET`, Autonomous Backups, PITR, and Cross-Zone/Region Data Guard.
  - `encryption_cmek`: Multi-region Google Cloud KMS CMEK key hierarchy, per-resource service agent IAM bindings (`cryptoKeyEncrypterDecrypter` + `viewer`), and Oracle TDE encryption.
  - `monitoring_observability`: Dual-plane telemetry across Cloud Monitoring, Cloud Audit Logs, and Oracle AWR/Operations Insights.

### 4. Interactive Onboarding Workflows (Wizard, 6-Phase Tracker, Day-2 Simulator & Live Guardrail Telemetry)
- **Guided Architecture Discovery & Sizing Wizard (`recommend_odb_architecture_wizard` / `run_odb_architecture_wizard`)**:
  - Evaluates workload profile (`autonomous_ai_lakehouse`, `oltp_mission_critical`, `consolidated_erp_rac`, `elastic_rac_cloud_native`, `single_instance_dev_test`), HA/DR tier (`regional_ha`, `multi_zone_or_cross_region_dr`, `standard_single_zone`), ECPU/storage requirements, network governance (`standalone_vpc`, `shared_vpc`, `hub_and_spoke`), encryption (`google_managed`, `gcp_cmek`, `oci_vault`), and Separation-of-Duties mode (`full_stack` vs. `enterprise_layered`).
  - Recommends the optimal Oracle Database@Google Cloud service (`adb`, `exadata_dedicated`, `exascale`, `basedb`), exact `hashicorp/google` resource type, non-overlapping `/24` + `/27` CIDR plan, interactive topology spec, and optional 1-click Golden Terraform bundle in `./output`.
- **Stateful 6-Phase Onboarding Progress Tracker (`manage_onboarding_progress_tracker`)**:
  - Persists onboarding progress across Phases 1–6 inside `./output/onboarding_progress.json` (strictly workspace-sandboxed):
    1. **Phase 1**: GCP Project, Billing & IAM Bootstrap
    2. **Phase 2**: Google Cloud Marketplace Subscription (Private Offer / PAYG)
    3. **Phase 3**: OCI Account Linking & Tenancy Federation
    4. **Phase 4**: My Oracle Support (MOS) & CSI Registration
    5. **Phase 5**: ODB Network & Subnet Provisioning (`CLIENT_SUBNET` & `BACKUP_SUBNET`)
    6. **Phase 6**: Day-1 Workload Provisioning & Day-2 Guardrail Verification
  - Supports `action="auto_verify"` to probe live GCP project APIs, IAM bindings, live VPC subnet overlaps, and workspace `.tf` files to automatically advance phases and project `digital_twin_node_overlays` onto the Interactive Topology Canvas.
- **Interactive Day-2 What-If & `ForceNew` Blast-Radius Simulator (`simulate_day2_scaling_what_if`)**:
  - Checks proposed Day-2 changes against `hashicorp/google` `ForceNew: true` rules (including `properties` sizing fields on `autonomous_database` and `cloud_vm_cluster`, `cidr_range`, `gcp_oracle_zone`, `db_name`, and `odb_network`). For resources where sizing fields are `ForceNew`, scale online via Console/`gcloud` with `lifecycle { ignore_changes = [...] }`.
  - Computes downtime impact (`~ SAFE IN-PLACE` for `labels`/`deletion_protection`/Exascale `node_count` vs. `CRITICAL DESTRUCTIVE REPLACEMENT`), renders a Day-2 Blast-Radius Interactive Topology Spec, and blocks writing `day2_simulated_update.tf` if any `ForceNew` replacement is triggered or `deletion_protection = false`.
- **Live 5-Layer Guardrail & Tool-Execution Telemetry (`get_guardrail_telemetry_report`)**:
  - Streams real-time lifecycle events (`tool_start`, `tool_complete`, `guardrail_verify`, `auto_repair`) during agent turns and produces a structured **5-Layer Anti-Hallucination Guardrail Scorecard** across Web Studio, CLI, and IDE MCP clients.

### 5. Production Terraform Generation (Monolithic & Layered Separation of Duties) + 5-Layer Anti-Hallucination Guardrails
- **Golden Baseline Templates (`generate_golden_odb_terraform`)** for Autonomous Database 23ai (`adb`), Exadata Dedicated (`exadata_dedicated`), Exascale (`exascale`), and BaseDB (`basedb`), supporting both:
  - **`deployment_layer="full_stack"` (Default)**: Complete single-bundle deployment (`networking.tf` + `workload.tf`).
  - **`deployment_layer="network_only"` (Network Team)**: Generates only `networking.tf` (`google_oracle_database_odb_network` + `google_oracle_database_odb_subnet`) with handoff outputs and zero database passwords in state.
  - **`deployment_layer="infra_only"` (Infrastructure Team)**: Generates only `google_oracle_database_cloud_exadata_infrastructure` or `google_oracle_database_exascale_db_storage_vault` with handoff outputs.
  - **`deployment_layer="database_only"` (Database Team)**: Generates only `workload.tf` consuming `var.existing_odb_network`, `var.existing_client_odb_subnet`, `var.existing_backup_odb_subnet`, and `var.existing_exadata_infrastructure`.
- **Exact `hashicorp/google` Schema Verification (`EXACT_ODB_RESOURCE_SCHEMAS`)** catching misplaced top-level vs. nested `properties {}` attributes and hallucinated arguments (`odb_network` vs `odbnetwork`, `diagnostics_data_collection_options` vs `data_collection_options`, literal `admin_password` in HCL). Note: `hashicorp/google` stores `admin_password` in Terraform state (no `admin_password_wo`), so inject secrets via `TF_VAR_*`/Secret Manager and use encrypted, access-controlled remote state.
- **Pre-Flight Network CIDR (`/28` minimum) + Secret Leak Guard + Strict Workspace Path Containment**.
- **Compiler Auto-Repair Loop (`validate_terraform_hcl`)** and **Day-2 `ForceNew` Destructive Replacement Guard**.

### 6. IDE Model Context Protocol (`stdio` MCP) Server
Exposes all **14 agent tools** over JSON-RPC 2.0 `stdio` (`odb-mcp-server` or `odb-onboarding-agent mcp-serve`) for **Antigravity IDE**, **VS Code**, **Cursor**, **Claude Code**, **Claude Desktop**, and **Gemini CLI** with 5 strict engineering guardrails:
1. **Never Exposes `terraform apply` or `terraform destroy`**: Only read-only onboarding guides, architecture wizard, progress tracker, diagram generation, golden HCL generation, fast schema validation, and non-destructive Day-2 workspace simulation/inspection are exposed.
2. **Strict `stdio` Stream Isolation**: Redirects `sys.stdout` to `sys.stderr` during tool execution so accidental `print()` statements or library warnings never corrupt the JSON-RPC stream.
3. **Workspace Path Containment**: `generate_golden_terraform`, `manage_onboarding_progress_tracker`, `simulate_day2_scaling_what_if`, and `inspect_day2_workspace` reject any path outside `ODB_WORKSPACE_ROOT` (preventing `../` traversal or `/etc`, `/tmp`, `~/.ssh` access).
4. **IDE Timeout Protection (`<50ms`)**: Uses fast validation mode (`fast_mode=True`) and returns concise summaries pointing to `./output/<bundle>` instead of streaming multi-kilobyte HCL payloads or blocking on slow `terraform init` downloads.
5. **Configurable Model IDs via Environment Variables**: Set `ODB_AGENT_MODEL` or `GEMINI_MODEL` to any current or future Gemini model ID so you are never locked into a retired preview model.

---

## Option 1: One-Click Google Cloud Shell (Recommended — Zero Setup)

Google Cloud Shell comes pre-authenticated with `gcloud`, `$GOOGLE_CLOUD_PROJECT`, Vertex AI ADC, and `terraform`—so the Interactive Topology Studio, Guided Architecture Wizard, 6-Phase Progress Tracker, Day-2 Simulator, Live Digital Twin GCP Readiness Overlays, and 1-click Blueprint-to-Terraform sync work immediately with zero API keys.

Click **Open in Cloud Shell** above or run:

```bash
git clone https://github.com/sharmagauravji-goog/oracle-at-google-onboarding-agent.git
cd oracle-at-google-onboarding-agent
./scripts/cloudshell_quickstart.sh
source .venv/bin/activate
```

### How Interactive Tools Work in Google Cloud Shell (3 Modes)

#### Mode A: Full Interactive Topology & Digital Twin Studio via Cloud Shell "Web Preview" *(Recommended)*
Launch the Web Studio (auto-detects `CLOUD_SHELL=true`, binds safely to `127.0.0.1:8080`, and applies Cloud Shell's authenticated `*.cloudshell.dev` reverse-proxy flags so WebSockets and Custom Components v2 stream cleanly):

```bash
odb-onboarding-agent studio --cloud-shell
```

*(Equivalent manual Streamlit command in Cloud Shell:)*
```bash
streamlit run ai_agent/web.py \
  --server.address=127.0.0.1 \
  --server.port=8080 \
  --server.enableCORS=false \
  --server.enableXsrfProtection=false \
  --browser.gatherUsageStats=false
```

Then click **Web Preview** (top-right of Cloud Shell) → **Preview on port 8080** to access all 7 interactive studio tabs:
- **Tab 1 — Onboarding Agent Chat**: Multi-turn chat with live streaming tool telemetry (`st.status`), 5-Layer Guardrail Scorecard, and inline interactive diagrams.
- **Tab 2 — Guided Architecture & Sizing Wizard**: Interactive workload/HA/network/CMEK selector with recommended ODB service, CIDR layout, interactive topology preview, and 1-click Golden Terraform bundle generation.
- **Tab 3 — 6-Phase Progress Tracker & Digital Twin Studio**: Auto-verify live GCP project readiness, update Phases 1–6 in `./output/onboarding_progress.json`, and overlay live readiness or 6-Phase progress directly on the Interactive Topology Canvas.
- **Tab 4 — Day-2 What-If Simulator & `ForceNew` Guard**: Drag ECPU/storage sliders vs. immutable `ForceNew` attributes (`cidr_range`, `gcp_oracle_zone`) to visualize blast radius on the Interactive Topology Canvas before touching production state.

#### Mode B: Standalone Zero-CDN Interactive HTML5 Diagram (`cloudshell download` or Static Preview)
Export any topology, wizard recommendation, or Day-2 simulation blast radius as a self-contained `.html` file (with pan/zoom, HCL/IAM inspector, layer toggles, and live `/28` CIDR validation):

```bash
odb-onboarding-agent diagram \
  --type end_to_end_onboarding \
  --format interactive_html \
  --save-to ./output/diagrams/onboarding.html

# Download to your laptop browser in one command:
cloudshell download ./output/diagrams/onboarding.html

# Or serve inside Cloud Shell Web Preview on port 8080:
python3 -m http.server 8080 --bind 127.0.0.1 --directory ./output/diagrams
```

#### Mode C: Pure Cloud Shell Terminal CLI (Wizard, Tracker, Day-2 Simulator, Diagrams & Chat)
If staying strictly inside the Cloud Shell `bash` terminal without opening Web Preview:

```bash
# 1. Verify environment & Vertex AI ADC connection
odb-onboarding-agent doctor --ping-llm

# 2. Run the Guided Architecture Discovery & Sizing Wizard (interactive prompts or CLI flags)
odb-onboarding-agent wizard --interactive --generate-bundle --save-html
odb-onboarding-agent wizard \
  --workload-profile consolidated_erp_rac \
  --ha-dr-tier multi_zone_or_cross_region_dr \
  --network-model hub_and_spoke \
  --encryption gcp_cmek \
  --generate-bundle

# 3. Track & Auto-Verify Your 6-Phase Onboarding Progress
odb-onboarding-agent tracker --action auto_verify --project-id "$GOOGLE_CLOUD_PROJECT" --region us-east4
odb-onboarding-agent tracker --action update_phase --phase 2 --status completed --notes "Subscribed via Marketplace Private Offer"
odb-onboarding-agent tracker --action status

# 4. Simulate Day-2 Scaling vs. ForceNew Replacement Risks
odb-onboarding-agent simulate-day2 \
  --workload adb \
  --current-compute 4 \
  --proposed-compute 16 \
  --current-storage-tb 1 \
  --proposed-storage-tb 4 \
  --save-html

# 5. Query the Onboarding & Architecture Knowledge Base
odb-onboarding-agent onboarding-guide --topic overview
odb-onboarding-agent onboarding-guide --topic marketplace_procurement

# 6. Render Rich ASCII & Mermaid Diagrams in Terminal
odb-onboarding-agent diagram --type end_to_end_onboarding --save-to ./output/diagrams/onboarding.md

# 7. Start Interactive Multi-Turn Onboarding & Architecture Chat (with Live Guardrail Scorecard)
odb-onboarding-agent chat
```

> **Backwards Compatibility Note**: Both `odb-onboarding-agent` and `odb-ai-agent` CLI entrypoints are installed and supported.

---

## Option 2: Connect to Antigravity, Cursor, Claude Code, VS Code, or Gemini CLI via MCP Server

### Integrating with Antigravity IDE (Step-by-Step)

Follow these steps to register the **Oracle@Google Onboarding Agent** MCP server in **Antigravity**:

#### Step 1: Install the Package & MCP Binary Locally
Clone the repository and install the package into a virtual environment so the `odb-mcp-server` executable is created:

```bash
git clone https://github.com/sharmagauravji-goog/oracle-at-google-onboarding-agent.git
cd oracle-at-google-onboarding-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt && pip install -e .

# Verify the exact absolute path to the MCP server entrypoint
realpath .venv/bin/odb-mcp-server
```

#### Step 2: Add `odb-onboarding` to Antigravity's `mcp_config.json`
You can configure the MCP server via the Antigravity UI or by editing the configuration file directly:

- **Via Antigravity UI**: In the Antigravity Agent side pane, click **Additional Options (`...`)** at the top right → **MCP Servers** → **Manage MCP Servers** (or **View raw config**) to open `mcp_config.json`.
- **Via Config File Directly**: Open `~/.gemini/config/mcp_config.json` (or `~/.gemini/antigravity/mcp_config.json` depending on your environment).

Add the `odb-onboarding` entry under `"mcpServers"` (replace `/ABSOLUTE/PATH/TO/...` with the output of `realpath .venv/bin/odb-mcp-server` and your target workspace directory):

> **Why `odb-onboarding`?** Antigravity prefixes every MCP tool as `mcp_<server>_<tool>` and drops tools exceeding **64 characters**. Keeping the server key short (`odb-onboarding`, 14 chars) leaves 45 characters for tool names so all **14 tools** load cleanly (a longer key such as `oracle-google-onboarding-agent` drops `verify_live_onboarding_and_iam_readiness`, `manage_onboarding_progress_tracker`, and `get_guardrail_telemetry_report`).

```json
{
  "mcpServers": {
    "odb-onboarding": {
      "command": "/ABSOLUTE/PATH/TO/oracle-at-google-onboarding-agent/.venv/bin/odb-mcp-server",
      "args": [],
      "env": {
        "ODB_WORKSPACE_ROOT": "/ABSOLUTE/PATH/TO/YOUR/TERRAFORM_WORKSPACE",
        "ODB_AGENT_MODEL": "gemini-3.8-flash",
        "ODB_FAST_VALIDATION": "1"
      }
    }
  }
}
```

> **Alternative Command**: You can also invoke the CLI entrypoint directly by setting `"command": "/ABSOLUTE/PATH/TO/oracle-at-google-onboarding-agent/.venv/bin/odb-onboarding-agent"` and `"args": ["mcp-serve"]`.

#### Step 3: Refresh & Verify Tool Discovery in Antigravity
1. Save `mcp_config.json`.
2. In the Antigravity Agent pane, navigate to **Additional Options (`...`) > MCP Servers** and click **Refresh** (or start a new conversation).
3. Confirm that **`odb-onboarding`** shows a green connected status and lists all **14 tools** (`get_odb_onboarding_guide`, `evaluate_onboarding_readiness`, `verify_live_onboarding_and_iam_readiness`, `run_odb_architecture_wizard`, `manage_onboarding_progress_tracker`, `simulate_day2_scaling_what_if`, `get_guardrail_telemetry_report`, `generate_odb_diagram`, `generate_golden_terraform`, `validate_odb_network_cidrs`, `validate_odb_terraform_hcl`, `inspect_day2_workspace`, `analyze_day2_terraform_diff`, and `list_odb_provider_resources`).
4. *(Optional)* To sanity-check the `stdio` server from your terminal before connecting:
   ```bash
   echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | .venv/bin/odb-mcp-server
   ```

#### Step 4: Invoke the MCP Tools from Antigravity, Cursor, or Claude Code Chat
Once connected, your IDE agent automatically discovers and invokes the MCP tools when you ask questions such as:
- *"Use `run_odb_architecture_wizard` to recommend an Oracle@Google architecture for a mission-critical ERP RAC workload with cross-region DR, Shared VPC, and CMEK, and generate the Golden Terraform bundle."*
- *"Use `manage_onboarding_progress_tracker` with `action='auto_verify'` for project `my-odb-prod` in `us-east4` to check our 6-phase onboarding progress."*
- *"Use `simulate_day2_scaling_what_if` to check what happens if we scale our Autonomous Database from 4 to 16 ECPUs vs. changing `client_subnet_cidr`."*
- *"Use `get_guardrail_telemetry_report` to run a 5-Layer Anti-Hallucination Guardrail audit on `./output`."*
- *"Generate a hub-and-spoke HA/DR architecture diagram for Oracle Database@Google Cloud using `generate_odb_diagram` with `save_interactive_html=true`."*

---

### VS Code (`.vscode/mcp.json`) or Cursor (`.cursor/mcp.json`)
Create `.vscode/mcp.json` (or `.cursor/mcp.json`) in your project workspace:

```json
{
  "servers": {
    "odb-onboarding": {
      "type": "stdio",
      "command": "/ABSOLUTE/PATH/TO/oracle-at-google-onboarding-agent/.venv/bin/odb-mcp-server",
      "args": [],
      "env": {
        "ODB_WORKSPACE_ROOT": "${workspaceFolder}",
        "ODB_AGENT_MODEL": "gemini-3.8-flash",
        "ODB_FAST_VALIDATION": "1"
      }
    }
  }
}
```

### Claude Code CLI (`claude mcp add`)
Register the `stdio` MCP server directly in **Claude Code**:

```bash
claude mcp add odb-onboarding \
  -e ODB_WORKSPACE_ROOT="$(pwd)" \
  -e ODB_AGENT_MODEL="gemini-3.8-flash" \
  -e ODB_FAST_VALIDATION="1" \
  -- /ABSOLUTE/PATH/TO/oracle-at-google-onboarding-agent/.venv/bin/odb-mcp-server
```

### Claude Desktop (`claude_desktop_config.json`) / Gemini CLI (`settings.json`)
```json
{
  "mcpServers": {
    "odb-onboarding": {
      "command": "/ABSOLUTE/PATH/TO/oracle-at-google-onboarding-agent/.venv/bin/odb-mcp-server",
      "args": [],
      "env": {
        "ODB_WORKSPACE_ROOT": "/ABSOLUTE/PATH/TO/YOUR/TERRAFORM_WORKSPACE",
        "ODB_AGENT_MODEL": "gemini-3.8-flash",
        "ODB_FAST_VALIDATION": "1"
      }
    }
  }
}
```

### All 14 MCP Tools Exposed to Your IDE
| MCP Tool | Purpose | Safety Guardrail |
| :--- | :--- | :--- |
| `get_odb_onboarding_guide` | Grounded answers on Prerequisites, Marketplace (Private Offer vs PAYG), OCI Linking, MOS/CSI Support, ODB Networks, Backup, CMEK, Monitoring | Read-only knowledge base |
| `evaluate_onboarding_readiness` | Evaluates customer onboarding readiness (0–100 score + missing checklist items & `gcloud` bootstrap commands) | Read-only evaluator |
| `verify_live_onboarding_and_iam_readiness` | Queries live GCP project APIs (`oracledatabase.googleapis.com`), active IAM roles (`roles/oracledatabase.admin`), and Marketplace/OCI link readiness | Read-only live GCP pre-flight check |
| `run_odb_architecture_wizard` | Guided Architecture Discovery & Sizing Wizard recommending `adb`, `exadata_dedicated`, `exascale`, or `basedb`, CIDR layout, interactive topology spec, and optional Golden Terraform bundle | Workspace path sandboxed, `/28` CIDR verified |
| `manage_onboarding_progress_tracker` | Stateful 6-Phase Onboarding Progress Tracker (`status`, `update_phase`, `auto_verify`, `reset`) persisted in `./output/onboarding_progress.json` with Digital Twin node overlays | Workspace path sandboxed |
| `simulate_day2_scaling_what_if` | Interactive Day-2 What-If Scaling & `ForceNew` Simulator comparing online ECPU/storage scaling vs. destructive `ForceNew` mutations with blast-radius topology spec | Blocks writing HCL if `ForceNew` risk or `deletion_protection=false` |
| `get_guardrail_telemetry_report` | Runs a 5-Layer Anti-Hallucination Guardrail audit across workspace `.tf` files and/or HCL snippet and returns a structured `guardrail_scorecard` | Workspace path sandboxed, read-only |
| `generate_odb_diagram` | Generates Interactive SVG Topology specs/standalone HTML5 (`save_interactive_html=true`), Mermaid (`mermaid`), and ASCII diagrams | Workspace path sandboxed + CSP nonce |
| `generate_golden_terraform` | Generates verified Day-1 Golden Terraform (`networking.tf`, `workload.tf`, `variables.tf`, `outputs.tf`, `versions.tf`) in `./output/<bundle>` | Fast validation (`<50ms`), concise summary, workspace sandboxed |
| `validate_odb_terraform_hcl` | Validates HCL against `EXACT_ODB_RESOURCE_SCHEMAS`, `/28` subnet rules, and secret-leak rules | Fast validation (`<50ms`), read-only |
| `validate_odb_network_cidrs` | Validates VPC, `CLIENT_SUBNET`, and `BACKUP_SUBNET` CIDR math (`/28` minimum, non-overlapping) | Read-only |
| `inspect_day2_workspace` | Audits `.tf` files in workspace for `deletion_protection` and `ForceNew` risks | Workspace path sandboxed, read-only |
| `analyze_day2_terraform_diff` | Compares Before vs. After HCL to block accidental database destruction (`ForceNew`) | Read-only |
| `list_odb_provider_resources` | Lists all `google_oracle_database_*` resources in `hashicorp/google` and exact `top_level` vs `properties {}` schemas | Read-only |

---

## Option 3: Launch the Interactive Streamlit Web Studio

```bash
# Local workstation (binds safely to http://127.0.0.1:8502)
odb-onboarding-agent studio

# Or in Google Cloud Shell Web Preview (binds to 127.0.0.1:8080 with proxy compatibility flags)
odb-onboarding-agent studio --cloud-shell
```

---

## Option 4: Install as an Agent Skill (`agentskills.io` / `google/skills`)

This repository also bundles the standalone `agentskills.io` skill under `skills/oracle-database-at-google-cloud-onboarding/` (synced with the 1P Cloud skill staged in `google/skills` via cl/1046096443):

```bash
# Canonical public distribution (available after the 1P skill CL submits to github.com/google/skills):
npx skills add google/skills

# Or copy/reference the vendored skill directly from this repository:
ls skills/oracle-database-at-google-cloud-onboarding/SKILL.md
```

---

## Running Automated Tests

```bash
.venv/bin/pytest -v
```
