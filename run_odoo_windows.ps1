$ErrorActionPreference = "Stop"

Set-Location "D:\BtlHNQTDN\TTDN-17-05-N3"
New-Item -ItemType Directory -Force ".odoo-data" | Out-Null

.\.venv-win\Scripts\python.exe odoo-bin.py `
  -d trankhai `
  --addons-path=addons `
  --db_host=127.0.0.1 `
  --db_port=5431 `
  --db_user=danganh1009 `
  --db_password=haidang2004 `
  --http-port=7000 `
  --data-dir="D:\BtlHNQTDN\TTDN-17-05-N3\.odoo-data"
