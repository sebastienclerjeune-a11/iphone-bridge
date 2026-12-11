# Keeps several iOS builds queued until one succeeds, then downloads the
# unsigned IPA into .\out\.
#
# GitHub's free macOS runners are arm64 only (macos-15 / macos-26 / macos-latest)
# and are capacity constrained: a queued job gets cancelled after ~15 min if no
# machine is free. So instead of waiting for one job, this script keeps up to
# $parallel builds in the queue at once and retries forever.
#
# Usage (repo root):
#   powershell -ExecutionPolicy Bypass -File scripts\ci_build_until_success.ps1
$ErrorActionPreference = "Continue"

# Only free/standard arm64 labels. The "-intel"/"-large" ones are paid runners
# and fail with a billing error on this account; macos-14 is retired (cancelled
# instantly). GitHub has had long macOS arm64 capacity droughts, so keep more
# jobs than usual in the queue and rotate the labels.
$labels = @("macos-15", "macos-26", "macos-latest")
$parallel = 5
$artifact = "iPhoneBridge-unsigned-ipa"
$expected = "out\iPhoneBridge-unsigned.ipa"
$repo = "sebastienclerjeune-a11/iphone-bridge"

function Get-Runs {
    for ($i = 0; $i -lt 8; $i++) {
        $raw = gh run list --limit 25 --json databaseId,status,conclusion,event,createdAt,headSha 2>$null
        if ($LASTEXITCODE -eq 0 -and $raw) {
            return @($raw | ConvertFrom-Json)
        }
        Start-Sleep -Seconds (3 + $i * 2)
    }
    return @()
}

function Save-Ipa([int]$RunId) {
    for ($i = 0; $i -lt 12; $i++) {
        gh run download $RunId -n $artifact -D out 2>$null
        if (Test-Path $expected) {
            Write-Host "$(Get-Date -Format HH:mm:ss) IPA descargado en $expected (run $RunId)"
            return $true
        }
        Start-Sleep -Seconds 5
    }
    Write-Host "$(Get-Date -Format HH:mm:ss) el run $RunId dice success pero no pude bajar el artefacto"
    return $false
}

function Dispatch([string]$label) {
    for ($i = 1; $i -le 5; $i++) {
        gh workflow run ios.yml -f runner=$label --ref main 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "$(Get-Date -Format HH:mm:ss) lanzado en $label"
            return $true
        }
        Start-Sleep -Seconds (3 * $i)
    }
    Write-Host "$(Get-Date -Format HH:mm:ss) no pude lanzar en $label"
    return $false
}

$round = 0
while ($true) {
    $runs = Get-Runs

    # 1) Did any build already succeed? Grab its artifact.
    $ok = @($runs | Where-Object { $_.conclusion -eq "success" }) |
        Sort-Object { [datetime]$_.createdAt } -Descending | Select-Object -First 1
    if ($ok) {
        if (Save-Ipa ([int]$ok.databaseId)) { exit 0 }
    }

    # 2) Keep the queue full.
    $active = @($runs | Where-Object { $_.status -eq "queued" -or $_.status -eq "in_progress" })
    $activeIds = ($active | ForEach-Object { $_.databaseId }) -join ","
    if ($active.Count -lt $parallel) {
        $label = $labels[$round % $labels.Count]
        $round++
        Dispatch $label
        Start-Sleep -Seconds 6
    } else {
        Write-Host ("{0:HH:mm:ss} en cola: {1}" -f (Get-Date), $activeIds)
    }

    Start-Sleep -Seconds 40
}
