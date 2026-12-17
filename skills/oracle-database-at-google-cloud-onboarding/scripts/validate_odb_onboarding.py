#!/usr/bin/env python3
"""Deterministic, read-only validator for Oracle Database@Google Cloud onboarding.

Validates:
1. ODB subnet CIDR sizing (/28 minimum prefix) and non-overlapping IP ranges.
2. Terraform HCL files against hashicorp/google schemas, secret-in-state guards,
   and deletion_protection posture.
3. Day-2 HCL diffs to flag immutable ForceNew replacements vs. safe scaling.
"""

from __future__ import annotations

import argparse
import dataclasses
import ipaddress
import json
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Any

_RESOURCE_HEADER_RE = re.compile(
    r'resource\s+"((?:google_oracle_database|oci)_[a-z0-9_]+)"\s+"([a-zA-Z0-9_-]+)"\s*\{'
)
_TFVARS_PW_RE = re.compile(
    r'(?i)^\s*[a-z0-9_]*(?:admin_password|db_password|password)[a-z0-9_]*\s*=\s*"[^"]+"'
)
_HCL_LITERAL_STR_RE = re.compile(r'^"(?!.*\$\{)[^"]*"$')
_HCL_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")
_HEREDOC_START_RE = re.compile(r"<<-?([A-Za-z_][A-Za-z0-9_-]*)\r?\n")
_NON_RESOURCE_BLOCK_RE = re.compile(
    r'\b(?:variable\s+"([A-Za-z0-9_-]+)"|(locals))\s*\{'
)
_HCL_SENSITIVE_ATTRS: frozenset[str] = frozenset({
    "admin_password",
    "tde_wallet_password",
})

_STATEFUL_RESOURCES: frozenset[str] = frozenset({
    "google_oracle_database_odb_network",
    "google_oracle_database_odb_subnet",
    "google_oracle_database_autonomous_database",
    "google_oracle_database_cloud_exadata_infrastructure",
    "google_oracle_database_cloud_vm_cluster",
    "google_oracle_database_exascale_db_storage_vault",
    "google_oracle_database_exadb_vm_cluster",
    "google_oracle_database_db_system",
})

_FORCE_NEW_PROPERTIES_RESOURCES: frozenset[str] = frozenset({
    "google_oracle_database_autonomous_database",
    "google_oracle_database_cloud_exadata_infrastructure",
    "google_oracle_database_cloud_vm_cluster",
    "google_oracle_database_exascale_db_storage_vault",
    "google_oracle_database_db_system",
})

_NESTED_PROPERTIES_ATTRS: dict[str, frozenset[str]] = {
    "google_oracle_database_autonomous_database": frozenset({
        "compute_count",
        "data_storage_size_tb",
        "data_storage_size_gb",
        "db_version",
        "db_workload",
        "license_type",
        "is_auto_scaling_enabled",
        "mtls_connection_required",
        "operations_insights_state",
        "backup_retention_period_days",
    }),
    "google_oracle_database_cloud_exadata_infrastructure": frozenset({
        "shape",
        "compute_count",
        "storage_count",
        "maintenance_window",
    }),
    "google_oracle_database_cloud_vm_cluster": frozenset({
        "gi_version",
        "cpu_core_count",
        "data_storage_size_tb",
        "db_node_storage_size_gb",
        "memory_size_gb",
        "license_type",
        "ssh_public_keys",
        "hostname_prefix",
        "diagnostics_data_collection_options",
    }),
    "google_oracle_database_exascale_db_storage_vault": frozenset({
        "additional_flash_cache_percent",
    }),
    "google_oracle_database_exadb_vm_cluster": frozenset({
        "grid_image_id",
        "shape_attribute",
        "node_count",
        "enabled_ecpu_count_per_node",
        "additional_ecpu_count_per_node",
        "exascale_db_storage_vault",
        "license_model",
        "ssh_public_keys",
        "hostname_prefix",
    }),
    "google_oracle_database_db_system": frozenset({
        "shape",
        "compute_count",
        "compute_model",
        "initial_data_storage_size_gb",
        "database_edition",
        "license_model",
        "node_count",
        "storage_management",
        "ssh_public_keys",
        "hostname_prefix",
    }),
}

_FORCE_NEW_ATTRS: dict[str, frozenset[str]] = {
    "google_oracle_database_odb_network": frozenset({
        "odb_network_id",
        "network",
        "location",
        "gcp_oracle_zone",
        "project",
    }),
    "google_oracle_database_odb_subnet": frozenset({
        "odb_subnet_id",
        "odbnetwork",
        "cidr_range",
        "purpose",
        "location",
        "project",
    }),
    "google_oracle_database_autonomous_database": frozenset({
        "autonomous_database_id",
        "database",
        "odb_network",
        "odb_subnet",
        "cidr",
        "admin_password",
        "compute_count",
        "data_storage_size_tb",
        "data_storage_size_gb",
        "db_version",
        "db_workload",
        "license_type",
        "is_auto_scaling_enabled",
        "mtls_connection_required",
        "operations_insights_state",
        "backup_retention_period_days",
        "location",
        "project",
    }),
    "google_oracle_database_cloud_exadata_infrastructure": frozenset({
        "cloud_exadata_infrastructure_id",
        "gcp_oracle_zone",
        "location",
        "project",
        "shape",
        "compute_count",
        "storage_count",
        "maintenance_window",
    }),
    "google_oracle_database_cloud_vm_cluster": frozenset({
        "cloud_vm_cluster_id",
        "exadata_infrastructure",
        "odb_network",
        "odb_subnet",
        "backup_odb_subnet",
        "gi_version",
        "cpu_core_count",
        "data_storage_size_tb",
        "db_node_storage_size_gb",
        "memory_size_gb",
        "license_type",
        "ssh_public_keys",
        "hostname_prefix",
        "diagnostics_data_collection_options",
        "diagnostics_events_enabled",
        "health_monitoring_enabled",
        "incident_logs_enabled",
        "location",
        "project",
    }),
    "google_oracle_database_exascale_db_storage_vault": frozenset({
        "exascale_db_storage_vault_id",
        "gcp_oracle_zone",
        "location",
        "project",
        "additional_flash_cache_percent",
        "exascale_db_storage_details",
    }),
    "google_oracle_database_exadb_vm_cluster": frozenset({
        "exadb_vm_cluster_id",
        "display_name",
        "odb_network",
        "odb_subnet",
        "backup_odb_subnet",
        "exascale_db_storage_vault",
        "grid_image_id",
        "shape_attribute",
        "hostname_prefix",
        "cluster_name",
        "license_model",
        "scan_listener_port_tcp",
        "enabled_ecpu_count_per_node",
        "additional_ecpu_count_per_node",
        "ssh_public_keys",
        "location",
        "project",
    }),
    "google_oracle_database_db_system": frozenset({
        "db_system_id",
        "gcp_oracle_zone",
        "odb_network",
        "odb_subnet",
        "admin_password",
        "tde_wallet_password",
        "shape",
        "compute_count",
        "compute_model",
        "initial_data_storage_size_gb",
        "database_edition",
        "license_model",
        "node_count",
        "storage_management",
        "ssh_public_keys",
        "hostname_prefix",
        "memory_size_gb",
        "data_collection_options",
        "location",
        "project",
    }),
}


@dataclasses.dataclass(frozen=True)
class ResourceBlock:
  """Parsed Terraform resource block with top-level and scalar attributes."""

  resource_type: str
  resource_name: str
  top_level_attrs: dict[str, str]
  all_scalar_attrs: dict[str, str]
  raw_body: str

  @property
  def address(self) -> str:
    """Returns the Terraform resource address."""
    return f"{self.resource_type}.{self.resource_name}"


def _advance_hcl_non_code(text: str, pos: int) -> int | None:
  """Advances past HCL comments, quoted strings, or heredocs starting at pos."""
  n = len(text)
  ch = text[pos]
  if ch == "#":
    nl = text.find("\n", pos + 1)
    return n if nl == -1 else nl + 1
  if ch == "/" and pos + 1 < n:
    nxt = text[pos + 1]
    if nxt == "/":
      nl = text.find("\n", pos + 2)
      return n if nl == -1 else nl + 1
    if nxt == "*":
      end = text.find("*/", pos + 2)
      return n if end == -1 else end + 2
  if ch == '"':
    pos += 1
    while pos < n:
      if text[pos] == "\\":
        pos += 2
        continue
      if text[pos] == '"':
        return pos + 1
      pos += 1
    return n
  if ch == "<" and pos + 1 < n and text[pos + 1] == "<":
    m = _HEREDOC_START_RE.match(text, pos)
    if m:
      marker = m.group(1)
      search_pos = m.end()
      end_match = re.search(
          rf"(?m)^[ \t]*{re.escape(marker)}[ \t]*\r?$", text[search_pos:]
      )
      return n if end_match is None else search_pos + end_match.end()
  return None


def _consume_hcl_expr(text: str, pos: int) -> tuple[str, int]:
  """Reads a complete HCL attribute expression, including multi-line values."""
  n = len(text)
  while pos < n and text[pos] in " \t":
    pos += 1
  if pos >= n:
    return "", pos

  start = pos
  if text[pos] in "{[(":
    closers = {"{": "}", "[": "]", "(": ")"}
    stack = [closers[text[pos]]]
    pos += 1
    while pos < n and stack:
      next_pos = _advance_hcl_non_code(text, pos)
      if next_pos is not None:
        pos = next_pos
        continue
      ch = text[pos]
      if ch in closers:
        stack.append(closers[ch])
      elif ch == stack[-1]:
        stack.pop()
      pos += 1
    return text[start:pos].strip(), pos

  if text[pos : pos + 2] == "<<":
    m = _HEREDOC_START_RE.match(text, pos)
    if m:
      next_pos = _advance_hcl_non_code(text, pos)
      end = n if next_pos is None else next_pos
      return text[start:end].strip(), end

  # Single-line scalar or expression; stop at newline or unquoted comment.
  end = pos
  while pos < n and text[pos] != "\n":
    ch = text[pos]
    if ch == "#" or (ch == "/" and pos + 1 < n and text[pos + 1] in "/*"):
      break
    if ch == '"':
      next_pos = _advance_hcl_non_code(text, pos)
      pos = n if next_pos is None else next_pos
      end = pos
      continue
    pos += 1
    end = pos
  expr = text[start:end].strip()
  while pos < n and text[pos] != "\n":
    pos += 1
  return expr, pos


def _parse_hcl_body_attrs(body: str) -> tuple[dict[str, str], dict[str, str]]:
  """Parses top-level and qualified nested-block attributes, skipping maps."""
  top_attrs: dict[str, str] = {}
  all_attrs: dict[str, str] = {}
  block_stack: list[str] = []
  pos = 0
  n = len(body)

  while pos < n:
    ch = body[pos]
    if ch in " \t\r\n":
      pos += 1
      continue
    next_pos = _advance_hcl_non_code(body, pos)
    if next_pos is not None:
      pos = next_pos
      continue
    if ch == "}":
      if block_stack:
        block_stack.pop()
      pos += 1
      continue

    m = _HCL_IDENT_RE.match(body, pos)
    if not m:
      pos += 1
      continue

    name = m.group(0)
    cursor = m.end()
    while cursor < n and body[cursor] in " \t":
      cursor += 1

    if cursor < n and body[cursor] == "=":
      expr, pos = _consume_hcl_expr(body, cursor + 1)
      qualified = ".".join([*block_stack, name]) if block_stack else name
      if not block_stack:
        top_attrs[name] = expr
      all_attrs[qualified] = expr
      continue

    # Nested block header: `<type> ["label"...] {`
    scan = cursor
    found_brace = False
    while scan < n and body[scan] != "\n":
      if body[scan] == "{":
        found_brace = True
        scan += 1
        break
      skip = _advance_hcl_non_code(body, scan)
      if skip is not None:
        scan = skip
        continue
      scan += 1
    if found_brace:
      block_stack.append(name)
      pos = scan
      continue

    pos = m.end()

  return top_attrs, all_attrs


def _extract_resource_blocks(
    hcl_text: str,
) -> tuple[list[ResourceBlock], list[str]]:
  """Extracts brace-balanced Terraform resource blocks and any parse errors."""
  blocks: list[ResourceBlock] = []
  parse_errors: list[str] = []
  for match in _RESOURCE_HEADER_RE.finditer(hcl_text):
    r_type, r_name = match.group(1), match.group(2)
    body_start = match.end()
    depth = 1
    pos = body_start
    while pos < len(hcl_text) and depth > 0:
      next_pos = _advance_hcl_non_code(hcl_text, pos)
      if next_pos is not None:
        pos = next_pos
        continue
      ch = hcl_text[pos]
      if ch == "{":
        depth += 1
      elif ch == "}":
        depth -= 1
      pos += 1
    if depth != 0:
      parse_errors.append(
          f"Unbalanced braces while parsing resource '{r_type}.{r_name}'."
      )
      continue

    body = hcl_text[body_start : pos - 1]
    top_attrs, all_attrs = _parse_hcl_body_attrs(body)
    blocks.append(
        ResourceBlock(
            resource_type=r_type,
            resource_name=r_name,
            top_level_attrs=top_attrs,
            all_scalar_attrs=all_attrs,
            raw_body=body,
        )
    )
  return blocks, parse_errors


def validate_cidrs(
    vpc_cidr: str,
    client_cidr: str,
    backup_cidr: str = "",
    require_backup: bool = False,
) -> tuple[int, dict[str, Any]]:
  """Validates ODB subnet prefix lengths (>= /28) and pairwise CIDR overlaps."""
  errors: list[str] = []
  parsed: dict[str, ipaddress.IPv4Network] = {}

  if require_backup and not backup_cidr.strip():
    errors.append("backup_cidr is required when --require-backup is set.")

  inputs = (
      ("vpc_cidr", vpc_cidr, True),
      ("client_cidr", client_cidr, True),
      ("backup_cidr", backup_cidr, False),
  )
  for label, raw, required in inputs:
    cleaned = raw.strip()
    if not cleaned:
      if required:
        errors.append(f"{label} is required.")
      continue
    try:
      net = ipaddress.IPv4Network(cleaned, strict=False)
    except ValueError as exc:
      errors.append(f"Invalid IPv4 CIDR for {label} ({cleaned!r}): {exc}")
      continue
    parsed[label] = net
    if label in {"client_cidr", "backup_cidr"} and net.prefixlen > 28:
      errors.append(
          f"{label} ({net}) uses /{net.prefixlen}, smaller than the /28"
          " minimum."
      )

  keys = list(parsed)
  for idx, left in enumerate(keys):
    for right in keys[idx + 1 :]:
      if parsed[left].overlaps(parsed[right]):
        errors.append(
            f"CIDR overlap detected between {left} ({parsed[left]}) "
            f"and {right} ({parsed[right]})."
        )

  payload = {
      "valid": not errors,
      "errors": errors,
      "networks": {
          k: {
              "cidr": str(net),
              "prefix_length": net.prefixlen,
              "total_addresses": net.num_addresses,
          }
          for k, net in parsed.items()
      },
  }
  return (0 if not errors else 2), payload


def _collect_tf_paths(target: pathlib.Path) -> list[pathlib.Path]:
  """Collects .tf and .tfvars files without descending into .terraform."""
  if target.is_file():
    return [target]
  return sorted(
      path
      for path in target.rglob("*")
      if path.is_file()
      and ".terraform" not in path.parts
      and path.suffix in {".tf", ".tfvars"}
  )


def _is_literal_secret(expr: str) -> bool:
  """Returns True for hardcoded string or heredoc password literals."""
  stripped = expr.strip()
  if stripped.startswith("<<"):
    return True
  return bool(_HCL_LITERAL_STR_RE.fullmatch(stripped))


def _check_variable_and_local_secrets(
    rel_path: str, hcl_text: str, errors: list[str]
) -> None:
  """Flags hardcoded password defaults in variable and locals blocks."""
  for match in _NON_RESOURCE_BLOCK_RE.finditer(hcl_text):
    var_name, is_locals = match.group(1), match.group(2)
    body_start = match.end()
    depth = 1
    pos = body_start
    while pos < len(hcl_text) and depth > 0:
      next_pos = _advance_hcl_non_code(hcl_text, pos)
      if next_pos is not None:
        pos = next_pos
        continue
      ch = hcl_text[pos]
      if ch == "{":
        depth += 1
      elif ch == "}":
        depth -= 1
      pos += 1
    if depth != 0:
      label = f'variable "{var_name}"' if var_name else "locals"
      errors.append(f"{rel_path}: Unbalanced braces while parsing {label}.")
      continue
    top_attrs, _ = _parse_hcl_body_attrs(hcl_text[body_start : pos - 1])
    if var_name and "password" in var_name.lower():
      default_val = top_attrs.get("default")
      if default_val is not None and _is_literal_secret(default_val):
        errors.append(
            f"{rel_path}: variable '{var_name}' hardcodes a literal default; "
            "inject it via TF_VAR_* or Secret Manager."
        )
    elif is_locals:
      for local_name, local_val in sorted(top_attrs.items()):
        if "password" in local_name.lower() and _is_literal_secret(local_val):
          errors.append(
              f"{rel_path}: locals.{local_name} hardcodes a literal password; "
              "inject it via TF_VAR_* or Secret Manager."
          )


def _check_tf_block(
    rel_path: str, block: ResourceBlock, errors: list[str], warnings: list[str]
) -> None:
  """Checks one Terraform resource block for schema and safety violations."""
  if block.resource_type.startswith("oci_"):
    errors.append(
        f"{rel_path}: Found OCI resource '{block.address}'; use "
        "hashicorp/google google_oracle_database_* resources instead."
    )
    return

  if (
      block.resource_type == "google_oracle_database_odb_subnet"
      and "odb_network" in block.top_level_attrs
  ):
    errors.append(
        f"{rel_path}: {block.address} uses 'odb_network';"
        " google_oracle_database_odb_subnet requires 'odbnetwork' (no"
        " underscore)."
    )

  nested_only = _NESTED_PROPERTIES_ATTRS.get(block.resource_type, frozenset())
  for attr in sorted(nested_only & set(block.top_level_attrs)):
    errors.append(
        f"{rel_path}: In {block.address}, '{attr}' is at the top level; "
        "nest it inside 'properties { ... }'."
    )

  for key, val in sorted(block.all_scalar_attrs.items()):
    pw_attr = key.rsplit(".", 1)[-1]
    if pw_attr in _HCL_SENSITIVE_ATTRS and _is_literal_secret(val):
      errors.append(
          f"{rel_path}: {block.address} hardcodes a literal '{pw_attr}'; "
          "inject it via TF_VAR_* or Secret Manager."
      )

  found_pw_attrs = sorted({
      key.rsplit(".", 1)[-1]
      for key in block.all_scalar_attrs
      if key.rsplit(".", 1)[-1] in _HCL_SENSITIVE_ATTRS
  })
  for pw_attr in found_pw_attrs:
    warnings.append(
        f"{rel_path}: {block.address} sets '{pw_attr}', which persists in"
        " Terraform state (hashicorp/google does not expose a write-only"
        " attribute); store state in an encrypted, access-controlled backend."
    )

  if (
      block.resource_type in _STATEFUL_RESOURCES
      and block.top_level_attrs.get("deletion_protection") != "true"
  ):
    warnings.append(
        f"{rel_path}: {block.address} does not set deletion_protection = true."
    )


def validate_hcl(
    target: pathlib.Path, run_fmt: bool = True
) -> tuple[int, dict[str, Any]]:
  """Validates Terraform files for ODB schema compliance and state security."""
  if not target.exists():
    return 1, {"valid": False, "error": f"Path not found: {target}"}

  files = _collect_tf_paths(target)
  if not files:
    return 1, {"valid": False, "error": f"No .tf or .tfvars files in {target}"}

  errors: list[str] = []
  warnings: list[str] = []
  checked: list[str] = []

  for path in files:
    rel = path.name if target.is_file() else str(path.relative_to(target))
    checked.append(rel)
    content = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix == ".tfvars":
      for lineno, line in enumerate(content.splitlines(), start=1):
        if _TFVARS_PW_RE.match(line):
          errors.append(
              f"{rel}:{lineno}: Hardcoded password in .tfvars; pass secrets "
              "via TF_VAR_* or ephemeral Secret Manager reads."
          )
      continue
    blocks, parse_errors = _extract_resource_blocks(content)
    for err in parse_errors:
      errors.append(f"{rel}: {err}")
    for block in blocks:
      _check_tf_block(rel, block, errors, warnings)
    _check_variable_and_local_secrets(rel, content, errors)

  fmt_status = "skipped"
  tf_bin = shutil.which("terraform") if run_fmt else None
  if tf_bin and target.is_dir():
    proc = subprocess.run(
        [tf_bin, "fmt", "-check", "-recursive", "-no-color"],
        cwd=str(target),
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    fmt_status = "passed" if proc.returncode == 0 else "needs_formatting"
    if proc.returncode != 0:
      warnings.append("Run 'terraform fmt' to normalize HCL formatting.")

  payload = {
      "valid": not errors,
      "checked_files": checked,
      "errors": errors,
      "warnings": warnings,
      "terraform_fmt": fmt_status,
  }
  return (0 if not errors else 2), payload


def validate_day2_diff(
    before_path: pathlib.Path, after_path: pathlib.Path
) -> tuple[int, dict[str, Any]]:
  """Detects removed resources and ForceNew changes between two HCL snapshots."""
  for path in (before_path, after_path):
    if not path.is_file():
      return 1, {"safe_day2_change": False, "error": f"File not found: {path}"}

  before_blocks, before_errs = _extract_resource_blocks(
      before_path.read_text(encoding="utf-8")
  )
  after_blocks, after_errs = _extract_resource_blocks(
      after_path.read_text(encoding="utf-8")
  )
  if before_errs or after_errs:
    return 1, {
        "safe_day2_change": False,
        "error": "; ".join(
            [f"{before_path.name}: {e}" for e in before_errs]
            + [f"{after_path.name}: {e}" for e in after_errs]
        ),
    }
  before_map = {b.address: b for b in before_blocks}
  after_map = {b.address: b for b in after_blocks}

  destructive: list[dict[str, Any]] = []
  safe_updates: list[dict[str, Any]] = []
  del_prot_warnings: list[str] = []

  for addr, before in before_map.items():
    if addr not in after_map:
      destructive.append({
          "resource": addr,
          "severity": "CRITICAL_DESTROY",
          "action": "destroy (resource block removed)",
      })
      continue
    after = after_map[addr]
    force_new = _FORCE_NEW_ATTRS.get(before.resource_type, frozenset())
    all_keys = sorted(
        set(before.all_scalar_attrs) | set(after.all_scalar_attrs)
    )
    for key in all_keys:
      old_v = before.all_scalar_attrs.get(key)
      new_v = after.all_scalar_attrs.get(key)
      if old_v == new_v:
        continue
      is_force_new = (
          key in force_new
          or (
              key.startswith("properties.")
              and before.resource_type in _FORCE_NEW_PROPERTIES_RESOURCES
          )
          or (
              key.startswith("properties.")
              and any(part in force_new for part in key.split(".")[1:])
          )
      )
      if key.rsplit(".", 1)[-1] in _HCL_SENSITIVE_ATTRS:
        disp_old = "<redacted>" if old_v is not None else None
        disp_new = "<redacted>" if new_v is not None else None
      else:
        disp_old, disp_new = old_v, new_v
      if is_force_new:
        destructive.append({
            "resource": addr,
            "attribute": key,
            "old_value": disp_old,
            "new_value": disp_new,
            "severity": "CRITICAL_FORCE_NEW_REPLACE",
            "action": "-/+ destroy and recreate",
        })
      else:
        safe_updates.append({
            "resource": addr,
            "attribute": key,
            "old_value": disp_old,
            "new_value": disp_new,
            "action": "~ update in-place",
        })
    if (
        after.resource_type in _STATEFUL_RESOURCES
        and after.top_level_attrs.get("deletion_protection") != "true"
    ):
      del_prot_warnings.append(
          f"{addr} lacks deletion_protection = true in proposed configuration."
      )

  payload = {
      "safe_day2_change": not destructive,
      "destructive_replacement_warnings": destructive,
      "safe_in_place_updates": safe_updates,
      "deletion_protection_warnings": del_prot_warnings,
  }
  return (0 if not destructive else 2), payload


def _build_parser() -> argparse.ArgumentParser:
  """Builds the CLI argument parser."""
  parser = argparse.ArgumentParser(
      description=(
          "Read-only validator for Oracle Database@Google Cloud onboarding."
      )
  )
  sub = parser.add_subparsers(dest="command", required=True)

  cidr_cmd = sub.add_parser(
      "cidrs",
      help="Validate VPC and ODB subnet CIDRs (/28 minimum, no overlap).",
  )
  cidr_cmd.add_argument("--vpc-cidr", required=True, help="Customer VPC CIDR.")
  cidr_cmd.add_argument(
      "--client-cidr", required=True, help="CLIENT_SUBNET CIDR."
  )
  cidr_cmd.add_argument(
      "--backup-cidr", default="", help="Optional BACKUP_SUBNET CIDR."
  )
  cidr_cmd.add_argument(
      "--require-backup",
      action="store_true",
      help="Fail if --backup-cidr is omitted (Exadata / Exascale).",
  )

  hcl_cmd = sub.add_parser(
      "hcl",
      help="Validate .tf/.tfvars files for schema, secret, and safety rules.",
  )
  group = hcl_cmd.add_mutually_exclusive_group()
  group.add_argument("--dir", type=pathlib.Path, help="Directory of .tf files.")
  group.add_argument(
      "--file", type=pathlib.Path, help="Single .tf or .tfvars file."
  )
  hcl_cmd.add_argument(
      "--skip-terraform-fmt",
      action="store_true",
      help=(
          "Skip invoking 'terraform fmt -check' even if terraform is installed."
      ),
  )

  diff_cmd = sub.add_parser(
      "day2-diff",
      help="Check before/after .tf snapshots for ForceNew replacement risks.",
  )
  diff_cmd.add_argument(
      "--before", type=pathlib.Path, required=True, help="Existing .tf file."
  )
  diff_cmd.add_argument(
      "--after", type=pathlib.Path, required=True, help="Proposed .tf file."
  )
  return parser


def main(argv: list[str] | None = None) -> int:
  """CLI entrypoint."""
  parser = _build_parser()
  args = parser.parse_args(argv)

  if args.command == "cidrs":
    code, result = validate_cidrs(
        vpc_cidr=args.vpc_cidr,
        client_cidr=args.client_cidr,
        backup_cidr=args.backup_cidr,
        require_backup=args.require_backup,
    )
  elif args.command == "hcl":
    target = args.file or args.dir or pathlib.Path(".")
    code, result = validate_hcl(target, run_fmt=not args.skip_terraform_fmt)
  else:
    code, result = validate_day2_diff(args.before, args.after)

  print(json.dumps(result, indent=2))
  if code == 1 and "error" in result:
    print(f"Error: {result['error']}", file=sys.stderr)
  return code


if __name__ == "__main__":
  raise SystemExit(main())
