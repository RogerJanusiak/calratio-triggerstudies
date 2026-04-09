#!/bin/bash
set -e

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CALRATIO_DIR="$(cd "$REPO_DIR/.." && pwd)"
CONFIG_FILE="$REPO_DIR/config.sh"

echo "=== calratioemulation setup ==="
echo ""

# Load existing values if config already exists
existing_token=""
existing_data_dir=""
if [[ -f "$CONFIG_FILE" ]]; then
    existing_token=$(grep '^export GITLAB_TOKEN=' "$CONFIG_FILE" | cut -d'"' -f2)
    existing_data_dir=$(grep '^export DATA_DIR=' "$CONFIG_FILE" | cut -d'"' -f2)
fi

# Prompt for GitLab token
if [[ -n "$existing_token" ]]; then
    echo "GitLab OAuth token [current: ${existing_token:0:8}...] (press Enter to keep):"
else
    echo "GitLab OAuth token for cloning the athena repository"
    echo "  (e.g. glpat-xxxxxxxxxxxxxxxxxxxx):"
fi
read -r input_token
if [[ -n "$input_token" ]]; then
    GITLAB_TOKEN="$input_token"
else
    GITLAB_TOKEN="$existing_token"
fi

echo ""

# Prompt for data directory
if [[ -n "$existing_data_dir" ]]; then
    echo "Base data directory [current: $existing_data_dir] (press Enter to keep):"
else
    echo "Base data directory for workflow outputs"
    echo "  (e.g. /data/$(whoami)/CalRatio/WorkingData/E2):"
fi
read -r input_data_dir
if [[ -n "$input_data_dir" ]]; then
    DATA_DIR="$input_data_dir"
else
    DATA_DIR="$existing_data_dir"
fi

echo ""

# Validate
if [[ -z "$GITLAB_TOKEN" ]]; then
    echo "ERROR: GitLab token cannot be empty." >&2
    exit 1
fi
if [[ -z "$DATA_DIR" ]]; then
    echo "ERROR: Data directory cannot be empty." >&2
    exit 1
fi

# Write config.sh
cat > "$CONFIG_FILE" << EOF
#!/bin/bash
# User configuration for calratioemulation.
# Run setup.sh to configure these values.
# Source this file before submitting Condor jobs:
#   source CondorWorkflows/config.sh && condor_submit CondorWorkflows/Sim/TriggerSimulation.sub

# Root directory of the calratioemulation repository
export CALRATIO_DIR="$CALRATIO_DIR"

# GitLab OAuth token for cloning the athena repository
export GITLAB_TOKEN="$GITLAB_TOKEN"

# Base data directory for storing workflow outputs (e.g. /data/username/CalRatio/WorkingData/E2)
export DATA_DIR="$DATA_DIR"
EOF

echo "Configuration saved to $CONFIG_FILE"
echo ""

# Create Condor log directories
mkdir -p "$REPO_DIR/Logs/aod_testing"
mkdir -p "$REPO_DIR/Logs/base_changes"
mkdir -p "$REPO_DIR/Logs/base_monitoring"
mkdir -p "$REPO_DIR/Logs/pileup_monitoring"

echo "Condor log directories created."
echo ""
echo "To submit Condor jobs, first load your config:"
echo "  source CondorWorkflows/config.sh"
echo "Then submit as usual:"
echo "  condor_submit CondorWorkflows/Sim/TriggerSimulation.sub"
