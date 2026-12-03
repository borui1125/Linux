
#!/bin/bash

set -euo pipefail
umask 077

if [[ $EUID -ne 0 ]]; then
    echo "Please run with sudo."
    exit 1
fi

SERVER_IP="${1:?Usage: generate-cert.sh SERVER_IP}"

python3 - "$SERVER_IP" <<'PY'
import ipaddress
import sys
ipaddress.IPv4Address(sys.argv[1])
PY

CA_DIR=/etc/mamba-tls
SSL_DIR=/etc/nginx/ssl

install -d -m 700 "$CA_DIR" "$SSL_DIR"

# Reuse valid certificates
if [[ -s "$SSL_DIR/server.crt" &&
      -s "$SSL_DIR/server.key" &&
      -s "$SSL_DIR/ca.crt" ]]; then

    if openssl verify \
        -CAfile "$SSL_DIR/ca.crt" \
        -verify_ip "$SERVER_IP" \
        -purpose sslserver \
        "$SSL_DIR/server.crt"; then
        echo "Existing TLS certificate is valid."
        exit 0
    fi
fi

# Create local CA if necessary
if [[ ! -e "$CA_DIR/ca.key" &&
      ! -e "$CA_DIR/ca.crt" ]]; then

    if [[ -e "$SSL_DIR/ca.crt" ||
          -e "$SSL_DIR/server.crt" ||
          -e "$SSL_DIR/server.key" ]]; then
        echo "Existing TLS files found."
        echo "Review existing CA before replacing certificates."
        exit 1
    fi

    openssl genrsa -aes256 \
        -out "$CA_DIR/ca.key" 2048

    openssl req -x509 -new \
        -key "$CA_DIR/ca.key" \
        -sha256 -days 3650 \
        -out "$CA_DIR/ca.crt" \
        -subj "/CN=Mamba-IoT Local CA" \
        -addext "basicConstraints=critical,CA:TRUE" \
        -addext "keyUsage=critical,keyCertSign,cRLSign"
fi

if [[ ! -s "$CA_DIR/ca.key" ||
      ! -s "$CA_DIR/ca.crt" ]]; then
    echo "Incomplete CA files. Please check $CA_DIR."
    exit 1
fi

# Generate server certificate
TEMP_DIR=$(mktemp -d)
trap 'rm -rf "$TEMP_DIR"' EXIT

openssl genrsa \
    -out "$TEMP_DIR/server.key" 2048

openssl req -new \
    -key "$TEMP_DIR/server.key" \
    -out "$TEMP_DIR/server.csr" \
    -subj "/CN=$SERVER_IP"

cat > "$TEMP_DIR/server.ext" <<EOF
basicConstraints=critical,CA:FALSE
subjectAltName=IP:$SERVER_IP
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
EOF

openssl x509 -req \
    -in "$TEMP_DIR/server.csr" \
    -CA "$CA_DIR/ca.crt" \
    -CAkey "$CA_DIR/ca.key" \
    -CAcreateserial \
    -out "$TEMP_DIR/server.crt" \
    -days 365 -sha256 \
    -extfile "$TEMP_DIR/server.ext"

openssl verify \
    -CAfile "$CA_DIR/ca.crt" \
    -verify_ip "$SERVER_IP" \
    -purpose sslserver \
    "$TEMP_DIR/server.crt"

# Install certificates
install -m 644 "$TEMP_DIR/server.crt" \
    "$SSL_DIR/server.crt"

install -m 600 "$TEMP_DIR/server.key" \
    "$SSL_DIR/server.key"

install -m 644 "$CA_DIR/ca.crt" \
    "$SSL_DIR/ca.crt"

echo "TLS certificate generated successfully."
echo "Server IP: $SERVER_IP"
echo "Root CA: $SSL_DIR/ca.crt"

