<#
.SYNOPSIS
    SentinelAI Triage - Live Windows 11 Agent (PowerShell, Auto-Discovery)
.DESCRIPTION
    1. Automatically discovers the live SentinelAI server (works across pfSense,
       VMware vmnet8/vmnet1, mDNS AHB.local, and Wi-Fi/LAN without manual routing).
    2. Immediately registers this Windows 11 machine in Machine Inventory (/gm/feeds).
    3. Sends a heartbeat every 1 second and auto-rediscovers the server on failover.
    4. Streams live Windows Event Logs (Security, System, Application) every 5 seconds.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File "C:\Scripts\windows11_agent.ps1" -SendTestAlert

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File "C:\Scripts\windows11_agent.ps1" -ServerUrl "http://172.16.0.1:8080" -Dept "SOC"
#>

param(
    [Parameter(Mandatory = $false)]
    [string]$ServerUrl = "",

    [Parameter(Mandatory = $false)]
    [string]$ApiKey = "wazuh-suricata-agent-key-demo",

    [Parameter(Mandatory = $false)]
    [string]$DisplayName = "",

    [Parameter(Mandatory = $false)]
    [string]$Dept = "Endpoints",

    [Parameter(Mandatory = $false)]
    [int]$PollSeconds = 5,

    [Parameter(Mandatory = $false)]
    [int]$HeartbeatSeconds = 1,

    [Parameter(Mandatory = $false)]
    [string[]]$CandidateUrls = @(
        "http://172.16.0.1:8080",
        "http://172.16.1.1:8080",
        "http://AHB.local:8080",
        "http://192.168.10.22:8080",
        "http://192.168.100.173:8080"
    ),

    [Parameter(Mandatory = $false)]
    [switch]$SendTestAlert
)

$ErrorActionPreference = "Continue"

# -- Host Info -----------------------------------------------------------------
$Hostname = $env:COMPUTERNAME
if ([string]::IsNullOrWhiteSpace($DisplayName)) {
    $DisplayName = "Windows 11 ($Hostname)"
}
$AgentId = "sentinel-win11-$($Hostname.ToLower())"

try {
    $os = Get-CimInstance -ClassName Win32_OperatingSystem -ErrorAction Stop
    $dispVer = (Get-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion" -Name DisplayVersion -ErrorAction SilentlyContinue).DisplayVersion
    $caption = ($os.Caption -replace '^Microsoft\s+', '').Trim()
    if ($dispVer) {
        $OsVersion = "$caption $dispVer"
    } else {
        $OsVersion = "$caption ($($os.Version))"
    }
} catch {
    $OsVersion = "Windows 11"
}

function Get-LocalIPv4 {
    try {
        $ip = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop |
            Where-Object {
                $_.IPAddress -ne "127.0.0.1" -and
                $_.IPAddress -notlike "169.254.*" -and
                $_.PrefixOrigin -ne "WellKnown"
            } |
            Sort-Object -Property InterfaceMetric |
            Select-Object -First 1 -ExpandProperty IPAddress
        if ($ip) { return $ip }
    } catch {}
    return "127.0.0.1"
}

function Test-IPv4([string]$Value) {
    if ([string]::IsNullOrWhiteSpace($Value)) { return $false }
    return ($Value -match '^(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)$')
}

function Find-SentinelServer {
    param([string]$Preferred = "")

    $urls = @()
    if (-not [string]::IsNullOrWhiteSpace($Preferred)) {
        $urls += $Preferred.TrimEnd("/")
    }
    foreach ($u in $CandidateUrls) {
        $clean = $u.TrimEnd("/")
        if ($urls -notcontains $clean) {
            $urls += $clean
        }
    }

    foreach ($url in $urls) {
        try {
            $health = Invoke-RestMethod -Uri "$url/health" -Method Get -TimeoutSec 2 -ErrorAction Stop
            if ($health.service -eq "sentinelai-triage") {
                return $url
            }
        } catch {}
    }
    return $null
}

$LocalIp = Get-LocalIPv4
$Headers = @{
    "Content-Type" = "application/json"
    "X-API-Key"    = $ApiKey
}

$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)

$ActiveUrl = Find-SentinelServer -Preferred $ServerUrl
if (-not $ActiveUrl) {
    if (-not [string]::IsNullOrWhiteSpace($ServerUrl)) {
        $ActiveUrl = $ServerUrl.TrimEnd("/")
    } else {
        $ActiveUrl = $CandidateUrls[0].TrimEnd("/")
    }
    Write-Host "[!] Auto-discovery could not reach any server yet; starting with $ActiveUrl and retrying..." -ForegroundColor Yellow
}

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "  SentinelAI Triage - Windows 11 Live Agent" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "  Server       : $ActiveUrl (auto-discovery ON)"
Write-Host "  Hostname     : $Hostname"
Write-Host "  Display Name : $DisplayName"
Write-Host "  OS           : windows_11"
Write-Host "  Version      : $OsVersion"
Write-Host "  IP           : $LocalIp"
Write-Host "  Agent        : $AgentId"
Write-Host "  Dept         : $Dept"
Write-Host "  Admin        : $IsAdmin"
if (-not $IsAdmin) {
    Write-Host "  [!] Not running as Admin - Security log skipped (System & App active)." -ForegroundColor Yellow
}
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""

$script:FailCount = 0

function Send-Heartbeat {
    param([switch]$ShowDetails)

    $script:LocalIp = Get-LocalIPv4
    $body = @{
        hostname     = $Hostname
        display_name = $DisplayName
        os_type      = "windows_11"
        os_version   = $OsVersion
        ip_address   = $script:LocalIp
        agent_id     = $AgentId
        department   = $Dept
    } | ConvertTo-Json -Compress

    try {
        $resp = Invoke-RestMethod -Uri "$script:ActiveUrl/api/ingest/heartbeat" -Method Post -Headers $Headers -Body $body -TimeoutSec 2
        $script:FailCount = 0
        Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Heartbeat OK ($script:ActiveUrl) -> $($resp.hostname) [$($resp.status.ToUpper())]" -ForegroundColor Green
        if ($ShowDetails) {
            Write-Host ("    Hostname={0} | Display Name={1} | OS={2} | Version={3} | IP={4} | Agent={5} | Dept={6} | Status={7} | Last Seen={8}" -f `
                $resp.hostname, $resp.display_name, $resp.os_type, $resp.os_version, $resp.ip_address, $resp.agent_id, $resp.department, $resp.status, $resp.last_seen) -ForegroundColor Gray
        }
    } catch {
        $script:FailCount++
        Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Heartbeat FAILED ($script:FailCount): $($_.Exception.Message)" -ForegroundColor Red
        if ($script:FailCount -ge 3) {
            Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Re-discovering SentinelAI server..." -ForegroundColor Yellow
            $found = Find-SentinelServer -Preferred $ServerUrl
            if ($found) {
                $script:ActiveUrl = $found
                $script:FailCount = 0
                Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Switched to $script:ActiveUrl" -ForegroundColor Cyan
            }
        }
    }
}

function Send-Alert {
    param(
        [string]$ExternalId,
        [string]$EventType,
        [string]$Severity,
        [string]$SourceIp,
        [hashtable]$Payload
    )

    $safeEventType = ($EventType -replace '[\r\n\t]+', ' ').Trim()
    if ($safeEventType.Length -gt 120) { $safeEventType = $safeEventType.Substring(0, 120) }
    if ([string]::IsNullOrWhiteSpace($safeEventType)) { $safeEventType = "Windows Event" }

    $safeExternalId = ($ExternalId -replace '[^A-Za-z0-9._:-]', '-')
    if ($safeExternalId.Length -gt 120) { $safeExternalId = $safeExternalId.Substring(0, 120) }

    $alert = @{
        external_id   = $safeExternalId
        source_engine = "wazuh"
        event_type    = $safeEventType
        severity      = $Severity
        hostname      = $Hostname
        raw_payload   = $Payload
    }

    if (Test-IPv4 $SourceIp) {
        $alert.source_ip = $SourceIp
    } elseif (Test-IPv4 $LocalIp) {
        $alert.source_ip = $LocalIp
    }

    $json = $alert | ConvertTo-Json -Depth 4 -Compress
    try {
        $resp = Invoke-RestMethod -Uri "$script:ActiveUrl/api/ingest/alerts" -Method Post -Headers $Headers -Body $json -TimeoutSec 5
        Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Alert #$($resp.id) [$Severity] $safeEventType" -ForegroundColor Magenta
    } catch {
        Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Alert FAILED ($safeEventType): $($_.Exception.Message)" -ForegroundColor Red
    }
}

$EventMap = @{
    # Critical (routes straight to L2)
    1102 = @{ sev = "critical"; label = "Windows Security Audit Log Cleared" }
    4697 = @{ sev = "critical"; label = "Windows Service Installed (Security)" }
    4720 = @{ sev = "critical"; label = "Local User Account Created" }
    4724 = @{ sev = "critical"; label = "Password Reset Attempt" }
    4732 = @{ sev = "critical"; label = "Member Added to Privileged Local Group" }
    # High
    4625 = @{ sev = "high"; label = "Windows Failed Logon" }
    4672 = @{ sev = "high"; label = "Special Privileges Assigned to Logon" }
    4740 = @{ sev = "high"; label = "User Account Locked Out" }
    7045 = @{ sev = "high"; label = "New Windows Service Installed" }
    # Medium
    4648 = @{ sev = "medium"; label = "Logon Using Explicit Credentials" }
    4624 = @{ sev = "medium"; label = "Windows Successful Logon" }
}

function Convert-WinEventToAlert($evt, [string]$LogName) {
    $id = [int]$evt.Id
    $sev = "low"
    $label = "Win $LogName Event $id"

    if ($EventMap.ContainsKey($id)) {
        $sev = $EventMap[$id].sev
        $label = $EventMap[$id].label
    } elseif ($evt.Level -eq 1) {
        $sev = "critical"
        $label = "Critical $LogName Event ($($evt.ProviderName))"
    } elseif ($evt.Level -eq 2) {
        $sev = "medium"
        $label = "Error in $LogName ($($evt.ProviderName))"
    } elseif ($evt.Level -eq 3) {
        $sev = "low"
        $label = "Warning in $LogName ($($evt.ProviderName))"
    } else {
        return $null
    }

    $srcIp = $LocalIp
    if ($evt.Message -match 'Source Network Address:\s*(\d{1,3}(?:\.\d{1,3}){3})') {
        $srcIp = $Matches[1]
    }

    $msg = ($evt.Message -replace '\s+', ' ').Trim()
    if ($msg.Length -gt 500) { $msg = $msg.Substring(0, 500) + "..." }

    return @{
        external_id = "win11-$Hostname-$LogName-$($evt.RecordId)"
        event_type  = $label
        severity    = $sev
        source_ip   = $srcIp
        raw_payload = @{
            log_name    = $LogName
            event_id    = $id
            provider    = "$($evt.ProviderName)"
            level       = "$($evt.LevelDisplayName)"
            record_id   = [int64]$evt.RecordId
            time_utc    = $evt.TimeCreated.ToUniversalTime().ToString("o")
            description = $msg
        }
    }
}

# -- Startup -------------------------------------------------------------------
Send-Heartbeat -ShowDetails

if ($SendTestAlert) {
    Send-Alert `
        -ExternalId "win11-$Hostname-connect-$([DateTimeOffset]::UtcNow.ToUnixTimeSeconds())" `
        -EventType "Windows 11 Agent Connected" `
        -Severity "low" `
        -SourceIp $LocalIp `
        -Payload @{
            agent_id    = $AgentId
            os_version  = $OsVersion
            description = "Live connectivity test from Windows 11 host $Hostname"
        }
}

$lastCheck = (Get-Date).AddMinutes(-1)
$lastHeartbeat = Get-Date
$lastPoll = (Get-Date).AddSeconds(-$PollSeconds)
$LogsToWatch = @("System", "Application")
if ($IsAdmin) {
    $LogsToWatch = @("Security", "System", "Application")
}

Write-Host "[*] Heartbeat every ${HeartbeatSeconds}s | Event logs every ${PollSeconds}s: $($LogsToWatch -join ', ') (Ctrl+C to stop)" -ForegroundColor Cyan

# -- Main Loop -----------------------------------------------------------------
while ($true) {
    Start-Sleep -Seconds 1

    if (((Get-Date) - $lastHeartbeat).TotalSeconds -ge $HeartbeatSeconds) {
        Send-Heartbeat
        $lastHeartbeat = Get-Date
    }

    if (((Get-Date) - $lastPoll).TotalSeconds -lt $PollSeconds) {
        continue
    }
    $lastPoll = Get-Date

    $pollStart = Get-Date
    foreach ($logName in $LogsToWatch) {
        try {
            $filter = @{
                LogName   = $logName
                StartTime = $lastCheck
            }
            if ($logName -ne "Security") {
                $filter.Level = 1, 2, 3
            } else {
                $filter.Id = @(1102, 4625, 4648, 4672, 4697, 4720, 4724, 4732, 4740)
            }

            $events = Get-WinEvent -FilterHashtable $filter -MaxEvents 25 -ErrorAction Stop
            foreach ($evt in $events) {
                $mapped = Convert-WinEventToAlert -evt $evt -LogName $logName
                if ($null -ne $mapped) {
                    Send-Alert `
                        -ExternalId $mapped.external_id `
                        -EventType $mapped.event_type `
                        -Severity $mapped.severity `
                        -SourceIp $mapped.source_ip `
                        -Payload $mapped.raw_payload
                }
            }
        } catch {
            if ($_.Exception.Message -notmatch "No events were found") {
                Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Log '$logName' poll warning: $($_.Exception.Message)" -ForegroundColor DarkYellow
            }
        }
    }

    try {
        $svcEvents = Get-WinEvent -FilterHashtable @{
            LogName   = "System"
            Id        = 7045
            StartTime = $lastCheck
        } -MaxEvents 10 -ErrorAction Stop
        foreach ($evt in $svcEvents) {
            $mapped = Convert-WinEventToAlert -evt $evt -LogName "System"
            if ($null -ne $mapped) {
                Send-Alert `
                    -ExternalId $mapped.external_id `
                    -EventType $mapped.event_type `
                    -Severity $mapped.severity `
                    -SourceIp $mapped.source_ip `
                    -Payload $mapped.raw_payload
            }
        }
    } catch {}

    $lastCheck = $pollStart
}
