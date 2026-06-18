#!/usr/bin/env bash
set -euo pipefail

PORT="${ODOO_PORT:-7000}"
WSL_IP="$(hostname -I | awk '{print $1}')"

echo "Kiem tra Odoo trong Ubuntu..."

python3 - <<PY
import sys
import urllib.request

port = "$PORT"
urls = [
    f"http://127.0.0.1:{port}/web/login",
    f"http://$WSL_IP:{port}/web/login",
]

ok = False
for url in urls:
    try:
        with urllib.request.urlopen(url, timeout=5) as res:
            print(f"OK {res.status}: {url}")
            ok = True
    except Exception as exc:
        print(f"LOI: {url} -> {exc}")

if not ok:
    print("")
    print("Odoo chua chay hoac dang chay sai port.")
    print("Hay mo terminal Ubuntu va chay:")
    print("  cd /mnt/d/BtlHNQTDN/TTDN-17-05-N3")
    print("  bash run_odoo_ubuntu.sh")
    sys.exit(1)
PY

echo ""
echo "Neu Chrome Windows khong mo duoc localhost, hay mo dung URL nay:"
echo "  http://$WSL_IP:$PORT/web"
