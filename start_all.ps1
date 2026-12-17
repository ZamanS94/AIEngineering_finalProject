$servers = @(
  @{name="mcp";      port=8080; cmd="python mcp_server/server.py"},
  @{name="physical"; port=8111; cmd="uvicorn root_agent.l1_manager.physical_agent.agent:a2a_app --port 8111"},
  @{name="cloud";    port=8112; cmd="uvicorn root_agent.l1_manager.cloud_agent.agent:a2a_app --port 8112"},
  @{name="power";    port=8113; cmd="uvicorn root_agent.l2_manager.power_agent.agent:a2a_app --port 8113"},
  @{name="resource"; port=8114; cmd="uvicorn root_agent.l2_manager.resource_agent.agent:a2a_app --port 8114"},
  @{name="l1";       port=8101; cmd="uvicorn root_agent.l1_manager.agent:a2a_app --port 8101"},
  @{name="l2";       port=8102; cmd="uvicorn root_agent.l2_manager.agent:a2a_app --port 8102"}
)
New-Item -ItemType Directory -Force logs | Out-Null

$busy = @()
foreach ($s in $servers) {
  if (Test-NetConnection localhost -Port $s.port -InformationLevel Quiet -WarningAction SilentlyContinue) { $busy += $s.port }
}
if ($busy.Count -gt 0) { Write-Host "Ports already in use: $busy. Run stop_all.ps1 first."; exit }

foreach ($s in $servers) {
  Start-Process powershell -ArgumentList "-NoExit","-Command","cd '$PWD'; ..\.venv\Scripts\Activate.ps1; `$env:PYTHONWARNINGS='ignore'; Start-Transcript -Path logs\$($s.name).log -Append | Out-Null; $($s.cmd)"
  $up = $false
  for ($i = 0; $i -lt 30 -and -not $up; $i++) {
    Start-Sleep 2
    $up = Test-NetConnection localhost -Port $s.port -InformationLevel Quiet -WarningAction SilentlyContinue
  }
  if ($up) { Write-Host "$($s.port) UP" } else { Write-Host "$($s.port) FAILED to start" }
}
Write-Host "Now run: adk run root_agent"
