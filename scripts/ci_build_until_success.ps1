# Keeps dispatching the iOS workflow until one run succeeds, then downloads
# the unsigned IPA into .\out\. Survives GitHub macOS capacity outages and the
# flaky network. Usage (repo root):
#   powershell -ExecutionPolicy Bypass -File scripts\ci_build_until_success.ps1
$ErrorActionPreference = "Continue"

$labels = @("macos-15-intel", "macos-15", "macos-26")
$maxRounds = 48
$artifact = "iPhoneBridge-unsigned-ipa"
$expected = "out\iPhoneBridge-unsigned.ipa"

function Get-Runs {
    for ($i = 0; $i -lt 8; $i++) {
        $raw = gh run list --limit 12 --json databaseId,status,conclusion,event,createdAt,headSha 2>$null
        if ($LASTEXITCODE -eq 0 -and $raw) {
            return @($raw | ConvertFrom-Json)
        }
        Start-Sleep -Seconds (3 + $i * 2)
    }
    return @()
}

function Get-RunView([int]$RunId) {
    for ($i = 0; $i -lt 6; $i++) {
        $raw = gh run view $RunId --json status,conclusion,jobs 2>$null
        if ($LASTEXITCODE -eq 0 -and $raw) {
            return ($raw | ConvertFrom-Json)
        }
        Start-Sleep -Seconds (3 + $i * 2)
    }
    return $null
}

function Get-Notes([int]$JobId) {
    for ($i = 0; $i -lt 4; $i++) {
        $raw = gh api "repos/sebastienclerjeune-a11/iphone-bridge/check-runs/$JobId/annotations" 2>$null
        if ($LASTEXITCODE -eq 0 -and $raw) { return $raw }
        Start-Sleep -Seconds 4
    }
    return ""
}

function Save-Ipa([int]$RunId) {
    for ($i = 0; $i -lt 10; $i++) {
        gh run download $RunId -n $artifact -D out 2>$null
        if (Test-Path $expected) {
            Write-Host "IPA descargado en $expected"
            return $true
        }
        Start-Sleep -Seconds 5
    }
    return $false
}

function Find-Success($runs) {
    foreach ($r in $runs) {
        if ($r.conclusion -eq "success") { return $r }
    }
    return $null
}

for ($round = 1; $round -le $maxRounds; $round++) {
    $runs = Get-Runs
    $ok = Find-Success $runs
    if ($ok) {
        Write-Host "$(Get-Date -Format HH:mm:ss) ya habia un build OK: $($ok.databaseId)"
        if (Save-Ipa $ok.databaseId) { exit 0 }
    }

    # Wait until no run is queued/running (GitHub cancels starved jobs ~15 min).
    while ($true) {
        $runs = Get-Runs
        $ok = Find-Success $runs
        if ($ok) {
            Write-Host "$(Get-Date -Format HH:mm:ss) build OK detectado: $($ok.databaseId)"
            if (Save-Ipa $ok.databaseId) { exit 0 }
        }
        $active = @($runs | Where-Object { $_.status -eq "queued" -or $_.status -eq "in_progress" })
        if ($active.Count -eq 0) { break }
        foreach ($a in $active) {
            Write-Host ("{0:HH:mm:ss} esperando: {1} {2}" -f (Get-Date), $a.databaseId, $a.status)
        }
        Start-Sleep -Seconds 30
    }

    $label = $labels[($round - 1) % $labels.Count]
    Write-Host "$(Get-Date -Format HH:mm:ss) ronda $round -> lanzando en $label"
    $dispatched = $false
    for ($i = 1; $i -le 5; $i++) {
        gh workflow run ios.yml -f runner=$label --ref main 2>$null
        if ($LASTEXITCODE -eq 0) { $dispatched = $true; break }
        Start-Sleep -Seconds (3 * $i)
    }
    if (-not $dispatched) {
        Write-Host "$(Get-Date -Format HH:mm:ss) no pude lanzar; reintento en 60s"
        Start-Sleep -Seconds 60
        continue
    }

    $since = (Get-Date).ToUniversalTime().AddSeconds(-15)
    $runId = $null
    for ($i = 0; $i -lt 10 -and -not $runId; $i++) {
        Start-Sleep -Seconds 6
        $runs = Get-Runs
        $fresh = $runs | Where-Object {
            $_.event -eq "workflow_dispatch" -and [datetime]$_.createdAt -gt $since
        } | Sort-Object { [datetime]$_.createdAt } -Descending | Select-Object -First 1
        if ($fresh) { $runId = [int]$fresh.databaseId }
    }
    if (-not $runId) {
        Write-Host "$(Get-Date -Format HH:mm:ss) no veo el run nuevo; sigo con la siguiente ronda"
        continue
    }
    Write-Host "$(Get-Date -Format HH:mm:ss) vigilando run $runId"

    while ($true) {
        $view = Get-RunView $runId
        if ($view) {
            $job = $view.jobs[0]
            $step = ($job.steps | Where-Object { $_.status -eq "in_progress" } | Select-Object -First 1).name
            Write-Host ("{0:HH:mm:ss} status={1} conclusion={2} runner={3} step={4}" -f (Get-Date), $view.status, $view.conclusion, $job.runner_name, $step)
            if ($view.status -eq "completed") {
                if ($view.conclusion -eq "success") {
                    if (Save-Ipa $runId) { exit 0 }
                }
                $notes = Get-Notes $job.id
                if ($notes -match "spending limit|payments have failed") {
                    Write-Host "$(Get-Date -Format HH:mm:ss) $label requiere facturacion; lo quito de la lista"
                    $labels = @($labels | Where-Object { $_ -ne $label })
                    if ($labels.Count -eq 0) { Write-Host "Sin runners gratuitos disponibles."; exit 2 }
                }
                break
            }
        }
        Start-Sleep -Seconds 30
    }
}

Write-Host "Se agotaron las rondas sin exito."
exit 1
