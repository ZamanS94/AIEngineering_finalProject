Get-NetTCPConnection -State Listen -LocalPort 8080,8101,8102,8111,8112,8113,8114 -ErrorAction SilentlyContinue |
  Select-Object -ExpandProperty OwningProcess -Unique |
  Where-Object { $_ -gt 4 } |
  ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }