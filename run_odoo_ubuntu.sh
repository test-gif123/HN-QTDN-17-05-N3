#!/usr/bin/env bash
set -euo pipefail

cd /mnt/d/BtlHNQTDN/TTDN-17-05-N3

PORT="${ODOO_PORT:-7000}"
DB_NAME="${ODOO_DB:-trankhai}"
DB_HOST="${ODOO_DB_HOST:-127.0.0.1}"
DB_PORT="${ODOO_DB_PORT:-5431}"
DB_USER="${ODOO_DB_USER:-danganh1009}"
DB_PASSWORD="${ODOO_DB_PASSWORD:-haidang2004}"
DATA_DIR="${ODOO_DATA_DIR:-/mnt/d/BtlHNQTDN/TTDN-17-05-N3/.odoo-data}"

mkdir -p "$DATA_DIR"

if ss -ltn "( sport = :$PORT )" | grep -q ":$PORT"; then
  echo "Port $PORT dang duoc su dung trong Ubuntu."
  echo "Hay dung lenh sau de tim va dung tien trinh cu neu can:"
  echo "  ss -ltnp '( sport = :$PORT )'"
  exit 1
fi

WSL_IP="$(hostname -I | awk '{print $1}')"

echo "============================================================"
echo "Dang chay Odoo database: $DB_NAME"
echo "Thu muc project: /mnt/d/BtlHNQTDN/TTDN-17-05-N3"
echo "Port: $PORT"
echo ""
echo "Neu Chrome tren Windows KHONG mo duoc localhost, dung IP Ubuntu:"
echo "  http://$WSL_IP:$PORT/web"
echo ""
echo "Neu localhost forward cua WSL hoat dong, co the mo:"
echo "  http://localhost:$PORT/web"
echo "  http://127.0.0.1:$PORT/web"
echo ""
echo "Giu terminal nay mo. Bam Ctrl+C moi tat server."
echo "============================================================"

./venv/bin/python odoo-bin.py \
  -d "$DB_NAME" \
  --addons-path=addons \
  --db_host="$DB_HOST" \
  --db_port="$DB_PORT" \
  --db_user="$DB_USER" \
  --db_password="$DB_PASSWORD" \
  --http-interface=0.0.0.0 \
  --http-port="$PORT" \
  --data-dir="$DATA_DIR"
