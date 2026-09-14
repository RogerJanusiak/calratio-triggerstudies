#!/usr/bin/env python3
"""Resolve the parent HITS dataset for every sample in samples.py via AMI.

Rucio does not track derivation lineage (EVNT -> HITS -> RDO -> AOD -> DAOD),
only AMI does, so this has to run wherever AMI access is available — at
UChicago, that's `lsetup pyAMI` plus a valid voms proxy (the same one
submit_common.sh mints). This was NOT run yet from the Claude session that
wrote this script: the AMI MCP tool there needs an x509 identity linked in
the gateway (https://mcp-portal.af.uchicago.edu/identities#identity-card-x509)
which hadn't been done as of 2026-09-14, so none of the hits_ds values below
have been verified against AMI. Run this for real before trusting the output.

Usage:
    lsetup pyAMI
    voms-proxy-init -voms atlas   # or reuse $HOME/x509proxy from submit_common.sh
    python3 resolve_datasets.py [--out resolved_datasets.json]

Writes a JSON file: {daod_did: {"hits_ds": "<scope>:<name>", "n_hits_files": int}}
so the submit scripts don't need to re-query AMI on every run.
"""

import argparse
import json
import sys
from pathlib import Path

from samples import ALL_SAMPLES


def resolve_one(client, daod_name: str) -> str | None:
    """Return the parent HITS logicalDatasetName for a DAOD, or None."""
    import pyAMI.atlas.api as AtlasAPI

    prov = AtlasAPI.get_dataset_prov(client, daod_name)
    # pyAMI's get_dataset_prov returns a nested node/edge structure; the
    # exact shape has changed across pyAMI versions, so walk it defensively
    # rather than assuming one fixed key layout.
    nodes = prov.get("node", prov) if isinstance(prov, dict) else prov
    if isinstance(nodes, dict):
        nodes = list(nodes.values())

    hits_candidates = []
    for node in nodes:
        ldn = node.get("logicalDatasetName") or node.get("ldn")
        dtype = (node.get("dataType") or "").upper()
        if ldn and dtype == "HITS":
            hits_candidates.append(ldn)

    if not hits_candidates:
        return None
    if len(hits_candidates) > 1:
        print(
            f"  warning: {daod_name} has {len(hits_candidates)} HITS parents, "
            f"picking the first: {hits_candidates}",
            file=sys.stderr,
        )
    return hits_candidates[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="resolved_datasets.json")
    args = parser.parse_args()

    try:
        import pyAMI.client
        import pyAMI.atlas.api as AtlasAPI
    except ImportError:
        print(
            "pyAMI is not importable. Run 'lsetup pyAMI' first (and make sure "
            "you have an AMI-registered certificate + voms proxy).",
            file=sys.stderr,
        )
        sys.exit(1)

    client = pyAMI.client.Client("atlas")
    AtlasAPI.init()

    out_path = Path(args.out)
    results = {}
    if out_path.exists():
        results = json.loads(out_path.read_text())

    for sample in ALL_SAMPLES:
        did = sample.daod_did
        if did in results and results[did].get("hits_ds"):
            print(f"skip  (cached) {sample.kind:10s} {sample.label:20s} -> {results[did]['hits_ds']}")
            continue

        print(f"resolving {sample.kind:10s} {sample.label:20s} {sample.daod_name}")
        try:
            hits_ds = resolve_one(client, sample.daod_name)
        except Exception as exc:  # pyAMI raises its own exception types
            print(f"  ERROR resolving {sample.daod_name}: {exc}", file=sys.stderr)
            hits_ds = None

        if hits_ds is None:
            print(f"  ERROR: no HITS parent found for {sample.daod_name}", file=sys.stderr)
            results[did] = {"hits_ds": None}
        else:
            print(f"  -> {hits_ds}")
            results[did] = {"hits_ds": hits_ds}

        out_path.write_text(json.dumps(results, indent=2, sort_keys=True))

    n_missing = sum(1 for v in results.values() if not v.get("hits_ds"))
    print(f"\nWrote {out_path} ({len(results)} samples, {n_missing} unresolved).")
    if n_missing:
        print("Fix unresolved samples by hand (AMI web UI) before submitting.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
