#!/bin/sh
set -eu

api_proxy_config=''
if [ -n "${VITE_API_BASE_URL:-}" ]; then
  api_proxy_config=$(cat <<EOF
  location /api/ {
    proxy_pass ${VITE_API_BASE_URL};
    proxy_http_version 1.1;
    proxy_ssl_server_name on;
    proxy_ssl_name \$proxy_host;
    proxy_set_header Host \$proxy_host;
    proxy_set_header X-Forwarded-Host \$host;
    proxy_set_header X-Forwarded-Proto \$scheme;
    proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
  }
EOF
)
fi

cat >/etc/nginx/conf.d/default.conf <<EOF
server {
  listen 80;
  server_name _;

  root /usr/share/nginx/html;
  index index.html;

${api_proxy_config}
  location / {
    try_files \$uri \$uri/ /index.html;
  }

  location = /runtime-config.js {
    add_header Cache-Control "no-store";
  }
}
EOF

cat >/usr/share/nginx/html/runtime-config.js <<EOF
window.__BANK_COMPLIANCE_CONFIG__ = {
  apiBaseUrl: "${VITE_BROWSER_API_BASE_URL:-${VITE_API_BASE_URL:-}}"
};
EOF