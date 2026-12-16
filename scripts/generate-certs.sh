#!/usr/bin/env bash
# ==============================================================================
# Offline Local Private CA & TLS Certificate Generation Utility
# Bitcoin Investigative Intelligence Platform | Release v1.0.0
# ==============================================================================
set -euo pipefail

# Disable MSYS path conversion on Windows/Git-Bash so OpenSSL -subj isn't mangled
export MSYS_NO_PATHCONV=1

CERTS_DIR="certs"
# Operational default validity period: 365 days (1 year) with documented rotation
DAYS_VALID="${3:-365}"
HOSTNAME="${1:-localhost}"
HOST_IP="${2:-127.0.0.1}"

mkdir -p "${CERTS_DIR}"

echo "=================================================================="
echo "Generating Offline Private CA and TLS Certificates"
echo "Target Host: ${HOSTNAME} | Target IP: ${HOST_IP}"
echo "Validity:    ${DAYS_VALID} days (Documented annual rotation)"
echo "Security:    Private keys (*.key) are strictly local and never packaged."
echo "=================================================================="

# 1. Generate Private Root CA Key and Certificate
if [[ ! -f "${CERTS_DIR}/ca.key" ]]; then
    echo "[1/4] Generating Private Root CA key (4096-bit RSA)..."
    openssl genrsa -out "${CERTS_DIR}/ca.key" 4096
    
    echo "[2/4] Generating Private Root CA self-signed certificate..."
    openssl req -x509 -new -nodes -key "${CERTS_DIR}/ca.key" -sha256 -days "${DAYS_VALID}" \
        -out "${CERTS_DIR}/ca.crt" \
        -subj "/C=IN/ST=Delhi/L=NewDelhi/O=BTC-Intel/OU=Forensics/CN=BTC-Intel-Offline-Root-CA"
else
    echo "[!] Existing Private CA found at ${CERTS_DIR}/ca.key. Reusing."
fi

# 2. Generate Server Private Key
echo "[3/4] Generating Server private key (2048-bit RSA)..."
openssl genrsa -out "${CERTS_DIR}/server.key" 2048

# 3. Create OpenSSL Configuration with Subject Alternative Names (SAN)
SAN_CONFIG="${CERTS_DIR}/openssl.cnf"
cat > "${SAN_CONFIG}" <<EOF
[req]
default_bits = 2048
prompt = no
default_md = sha256
distinguished_name = dn
req_extensions = req_ext

[dn]
C = IN
ST = Delhi
L = NewDelhi
O = BTC-Intel
OU = Forensics
CN = ${HOSTNAME}

[req_ext]
subjectAltName = @alt_names

[alt_names]
DNS.1 = ${HOSTNAME}
DNS.2 = localhost
IP.1 = ${HOST_IP}
IP.2 = 127.0.0.1
EOF

# 4. Generate CSR and Sign Server Certificate with Local CA
echo "[4/4] Signing Server Certificate with Private Root CA..."
openssl req -new -key "${CERTS_DIR}/server.key" -out "${CERTS_DIR}/server.csr" -config "${SAN_CONFIG}"

openssl x509 -req -in "${CERTS_DIR}/server.csr" \
    -CA "${CERTS_DIR}/ca.crt" -CAkey "${CERTS_DIR}/ca.key" -CAcreateserial \
    -out "${CERTS_DIR}/server.crt" -days "${DAYS_VALID}" -sha256 \
    -extfile "${SAN_CONFIG}" -extensions req_ext

# Clean up CSR and temp config; restrict permissions
rm -f "${CERTS_DIR}/server.csr" "${SAN_CONFIG}"
chmod 600 "${CERTS_DIR}/ca.key" "${CERTS_DIR}/server.key"
chmod 644 "${CERTS_DIR}/ca.crt" "${CERTS_DIR}/server.crt"

echo "=================================================================="
echo "TLS Certificates generated successfully in ${CERTS_DIR}/"
echo "  - Root CA Cert : ${CERTS_DIR}/ca.crt (Install in browser trust store if required)"
echo "  - Server Cert  : ${CERTS_DIR}/server.crt"
echo "  - Server Key   : ${CERTS_DIR}/server.key (Restricted: chmod 600, NEVER committed/packaged)"
echo "=================================================================="
