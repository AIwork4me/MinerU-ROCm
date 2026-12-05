$ErrorActionPreference = "SilentlyContinue"
$out = "C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00\raw"
# System log: driver/display/WHEA/critical since 2026-12-04 23:50 (pre-fault window through now)
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=[datetime]'2026-12-04 23:50:00'} |
  Where-Object { $_.ProviderName -match 'amd|atikmdag|amdkmdag|Display|WHEA|BugCheck|Kernel-PnP|Service Control Manager|EventLog| Application Popup' -or $_.Id -in @(4101,141,117,1001,6008,41,219) -or $_.Level -le 2 } |
  Select-Object TimeCreated, Id, ProviderName, LevelDisplayName, @{n='Message';e={($_.Message -replace "\s+"," ").Substring(0,[Math]::Min(400,$_.Message.Length))}} |
  ConvertTo-Json -Depth 3 | Out-File "$out\system_events.json" -Encoding utf8
# Application log errors same window
Get-WinEvent -FilterHashtable @{LogName='Application'; StartTime=[datetime]'2026-12-04 23:50:00'; Level=2} |
  Select-Object TimeCreated, Id, ProviderName, @{n='Message';e={($_.Message -replace "\s+"," ").Substring(0,[Math]::Min(400,$_.Message.Length))}} |
  ConvertTo-Json -Depth 3 | Out-File "$out\app_events_errors.json" -Encoding utf8
# Last boot time + uptime
$os = Get-CimInstance Win32_OperatingSystem
@{ last_boot = $os.LastBootUpTime; captured = (Get-Date); uptime_hours = [math]::Round(((Get-Date) - $os.LastBootUpTime).TotalHours,2) } |
  ConvertTo-Json | Out-File "$out\boot_state.json" -Encoding utf8
Write-Output "EVENTS_CAPTURED"
