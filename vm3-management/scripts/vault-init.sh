#!/bin/bash
# Wait for Vault to be ready
sleep 10

VAULT_ADDR="http://127.0.0.1:8200"
VAULT_TOKEN="myroot"

# Check if secret exists, if not recreate everything
SECRET=$(docker exec vault sh -c \
  "VAULT_ADDR=$VAULT_ADDR VAULT_TOKEN=$VAULT_TOKEN \
   vault kv get secret/database/postgres 2>/dev/null")

if [ -z "$SECRET" ]; then
  echo "Recreating Vault secrets..."

  # Enable KV
  docker exec vault sh -c \
    "VAULT_ADDR=$VAULT_ADDR VAULT_TOKEN=$VAULT_TOKEN \
     vault secrets enable -path=secret kv-v2 2>/dev/null"

  # Database secret
  docker exec vault sh -c \
    "VAULT_ADDR=$VAULT_ADDR VAULT_TOKEN=$VAULT_TOKEN \
     vault kv put secret/database/postgres \
     host=192.168.20.10 port=5432 \
     database=appdb username=appuser \
     password=CHANGE_ME"

  # App secret
  docker exec vault sh -c \
    "VAULT_ADDR=$VAULT_ADDR VAULT_TOKEN=$VAULT_TOKEN \
     vault kv put secret/app/flask \
     secret_key=flask-secret-2026 \
     environment=production version=1.0.0"

  # Policy
  docker exec vault sh -c \
    "VAULT_ADDR=$VAULT_ADDR VAULT_TOKEN=$VAULT_TOKEN \
     vault policy write flask-read-only - <<EOF
path \"secret/data/database/*\" {
  capabilities = [\"read\"]
}
path \"secret/data/app/*\" {
  capabilities = [\"read\"]
}
EOF"

fi

# Always create fresh token
TOKEN=$(docker exec vault sh -c \
  "VAULT_ADDR=$VAULT_ADDR VAULT_TOKEN=$VAULT_TOKEN \
   vault token create \
   -policy=flask-read-only \
   -display-name=flask-app \
   -ttl=768h \
   -format=json" | python3 -c \
   "import sys,json; print(json.load(sys.stdin)['auth']['client_token'])")

echo "Flask token: $TOKEN"
echo $TOKEN > ~/vault-flask-token.txt
echo "Vault initialized successfully at $(date)"
