#!/usr/bin/env bash
set -euo pipefail

# generate_certs.sh
# Usage: ./generate_certs.sh [domain]
# Default domain: romain-legion.home
# This script creates a Root CA (if missing) and a domain certificate
# signed by that Root CA. Outputs are written next to this script.

DOMAIN=${1:-romain-legion.home}
OUT_DIR="$(cd "$(dirname "$0")" && pwd)"
CA_KEY="$OUT_DIR/rootCA.key.pem"
CA_CERT="$OUT_DIR/rootCA.crt.pem"
DOMAIN_KEY="$OUT_DIR/${DOMAIN}.key.pem"
DOMAIN_CSR="$OUT_DIR/${DOMAIN}.csr.pem"
DOMAIN_CRT="$OUT_DIR/${DOMAIN}.crt.pem"
DOMAIN_CHAIN="$OUT_DIR/${DOMAIN}.chain.pem"
DOMAIN_P12="$OUT_DIR/${DOMAIN}.p12"

echo "Generating certificates for $DOMAIN in $OUT_DIR"

if [ ! -f "$CA_KEY" ] || [ ! -f "$CA_CERT" ]; then
  echo "Creating Root CA (4096-bit key, 10 years)..."
  openssl genrsa -out "$CA_KEY" 4096
  openssl req -x509 -new -nodes -key "$CA_KEY" -sha256 -days 3650 \
    -subj "/C=FR/ST=Unknown/L=Unknown/O=FindingBirds/OU=Dev/CN=FindingBirds Root CA" \
    -out "$CA_CERT"
else
  echo "Root CA already exists, skipping creation."
fi

# temporary OpenSSL config to include SANs
EXTFILE=$(mktemp)
cat > "$EXTFILE" <<EOF
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
CN = $DOMAIN

[v3_req]
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = $DOMAIN
DNS.2 = www.$DOMAIN
IP.1 = 127.0.0.1
EOF

echo "Generating domain key and CSR..."
openssl genrsa -out "$DOMAIN_KEY" 2048
openssl req -new -key "$DOMAIN_KEY" -out "$DOMAIN_CSR" -config "$EXTFILE"

echo "Signing certificate with Root CA (valid 825 days)..."
openssl x509 -req -in "$DOMAIN_CSR" -CA "$CA_CERT" -CAkey "$CA_KEY" -CAcreateserial \
  -out "$DOMAIN_CRT" -days 825 -sha256 -extfile "$EXTFILE" -extensions v3_req

cat "$DOMAIN_CRT" "$CA_CERT" > "$DOMAIN_CHAIN"

echo "Creating PKCS#12 bundle (no password)..."
openssl pkcs12 -export -out "$DOMAIN_P12" -inkey "$DOMAIN_KEY" -in "$DOMAIN_CRT" -certfile "$CA_CERT" -passout pass:

echo "Done. Files created:"
ls -1 "$DOMAIN_KEY" "$DOMAIN_CRT" "$DOMAIN_CHAIN" "$DOMAIN_P12" "$CA_CERT" "$CA_KEY" 2>/dev/null || true

rm -f "$EXTFILE"

echo "Notes:"
echo "- Import $CA_CERT into your OS/browser trust store to trust the generated certificate."
echo "- Run: chmod +x $OUT_DIR/$(basename "$0") && $OUT_DIR/$(basename "$0")"
