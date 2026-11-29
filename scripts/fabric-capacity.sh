#!/usr/bin/env bash
# Create, pause, resume and check the Fabric capacity for this project.
# COSTS MONEY while running: an F2 is $0.36 an hour in West US 2 (about $8.64 a day).
# Run `create` only once the spend is approved. Always `pause` when work stops.
#
#   ./fabric-capacity.sh status
#   ADMIN_UPN=admin@contoso.onmicrosoft.com ./fabric-capacity.sh create
#   ./fabric-capacity.sh pause | resume
set -euo pipefail

RG="${RG:-fabric-agent-rg}"
NAME="${NAME:-fabricagentcap}"
LOCATION="${LOCATION:-westus2}"
API="2023-11-01"
SUB="$(az account show --query id -o tsv)"
URL="https://management.azure.com/subscriptions/$SUB/resourceGroups/$RG/providers/Microsoft.Fabric/capacities/$NAME"

case "${1:-status}" in
  status)
    az rest --method get --url "$URL?api-version=$API" \
      --query "{name:name, sku:sku.name, state:properties.state, admins:properties.administration.members}" -o json \
      2>/dev/null || echo "No capacity named $NAME in $RG (nothing is running, nothing is billing)."
    ;;
  create)
    : "${ADMIN_UPN:?Set ADMIN_UPN to the sign-in name of the Fabric user}"
    az provider register --namespace Microsoft.Fabric --wait
    az group create --name "$RG" --location "$LOCATION" --output none
    az rest --method put --url "$URL?api-version=$API" --body "{
      \"location\": \"$LOCATION\",
      \"sku\": {\"name\": \"F2\", \"tier\": \"Fabric\"},
      \"properties\": {\"administration\": {\"members\": [\"$ADMIN_UPN\"]}}
    }" --query "{name:name, state:properties.state}" -o json
    echo "Created. It is RUNNING and billing until you run: $0 pause"
    ;;
  pause)  az rest --method post --url "$URL/suspend?api-version=$API" && echo "Pause requested." ;;
  resume) az rest --method post --url "$URL/resume?api-version=$API" && echo "Resume requested. Billing has started." ;;
  *) echo "usage: $0 status|create|pause|resume" >&2; exit 2 ;;
esac
