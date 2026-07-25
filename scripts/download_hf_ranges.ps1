# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Url,

    [Parameter(Mandatory = $true)]
    [string]$Destination,

    [Parameter(Mandatory = $true)]
    [long]$ExpectedBytes,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedSha256,

    [ValidateRange(1, 64)]
    [int]$Connections = 16,

    [switch]$KeepParts
)

$ErrorActionPreference = 'Stop'
$curl = 'C:\Windows\System32\curl.exe'
if (-not (Test-Path -LiteralPath $curl)) {
    throw "curl.exe not found at $curl"
}

$destinationPath = [System.IO.Path]::GetFullPath($Destination)
$destinationDir = Split-Path -Parent $destinationPath
New-Item -ItemType Directory -Force -Path $destinationDir | Out-Null

if (Test-Path -LiteralPath $destinationPath) {
    $existing = Get-Item -LiteralPath $destinationPath
    $existingHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $destinationPath).Hash
    if ($existing.Length -eq $ExpectedBytes -and
        $existingHash -ieq $ExpectedSha256) {
        Write-Output "ALREADY_VERIFIED $destinationPath"
        exit 0
    }
    throw "Destination exists but does not match the expected size and SHA256: $destinationPath"
}

$partsDir = Join-Path $destinationDir ((Split-Path -Leaf $destinationPath) + '.parts')
New-Item -ItemType Directory -Force -Path $partsDir | Out-Null

# Prove that the final redirected server honors Range before opening many
# connections. This prevents accidentally downloading the complete object once
# per part when a proxy strips the Range header.
$probe = Join-Path $partsDir 'range-probe.bin'
& $curl -L --fail --retry 3 --retry-all-errors --range '0-1023' `
    --output $probe --silent --show-error $Url
if ($LASTEXITCODE -ne 0) {
    throw "Range probe failed with curl exit code $LASTEXITCODE"
}
$probeLength = (Get-Item -LiteralPath $probe).Length
if ($probeLength -ne 1024) {
    throw "Server ignored the Range probe: expected 1024 bytes, got $probeLength"
}
Remove-Item -LiteralPath $probe -Force

$chunkBytes = [long][math]::Ceiling($ExpectedBytes / $Connections)
$items = @()

for ($index = 0; $index -lt $Connections; $index++) {
    $start = [long]$index * $chunkBytes
    $end = [long][math]::Min($ExpectedBytes - 1, $start + $chunkBytes - 1)
    $partPath = Join-Path $partsDir ('part-{0:D2}.bin' -f $index)
    $nextPath = Join-Path $partsDir ('part-{0:D2}.next' -f $index)
    $errorPath = Join-Path $partsDir ('part-{0:D2}.err' -f $index)
    $items += [pscustomobject]@{
        Index = $index
        Start = $start
        End = $end
        PartPath = $partPath
        NextPath = $nextPath
        ErrorPath = $errorPath
        Process = $null
    }
}

function Get-PartLength($item) {
    if (Test-Path -LiteralPath $item.PartPath) {
        return [long](Get-Item -LiteralPath $item.PartPath).Length
    }
    return [long]0
}

function Add-DownloadedBytes($item) {
    if (-not (Test-Path -LiteralPath $item.NextPath)) {
        return
    }
    $nextLength = [long](Get-Item -LiteralPath $item.NextPath).Length
    if ($nextLength -eq 0) {
        Remove-Item -LiteralPath $item.NextPath -Force
        return
    }
    $partLength = Get-PartLength $item
    $expectedPartBytes = [long]($item.End - $item.Start + 1)
    if ($partLength + $nextLength -gt $expectedPartBytes) {
        throw "Range $($item.Index) exceeded its expected size"
    }
    $outputPart = [System.IO.File]::Open(
        $item.PartPath,
        [System.IO.FileMode]::Append,
        [System.IO.FileAccess]::Write,
        [System.IO.FileShare]::None
    )
    try {
        $inputNext = [System.IO.File]::OpenRead($item.NextPath)
        try {
            $inputNext.CopyTo($outputPart)
        }
        finally {
            $inputNext.Dispose()
        }
    }
    finally {
        $outputPart.Dispose()
    }
    Remove-Item -LiteralPath $item.NextPath -Force
}

foreach ($item in $items) {
    $expectedPartBytes = [long]($item.End - $item.Start + 1)
    $partLength = Get-PartLength $item
    if ($partLength -gt $expectedPartBytes) {
        throw "Range $($item.Index) is oversized: expected at most $expectedPartBytes, got $partLength"
    }
    if (Test-Path -LiteralPath $item.NextPath) {
        Remove-Item -LiteralPath $item.NextPath -Force
    }
}

Write-Output "RANGE_DOWNLOAD_STARTED parts=$Connections bytes=$ExpectedBytes"
$round = 0
while ($true) {
    $incomplete = @($items | Where-Object {
        (Get-PartLength $_) -lt [long]($_.End - $_.Start + 1)
    })
    if ($incomplete.Count -eq 0) {
        break
    }
    $round++
    if ($round -gt 30) {
        throw "Range download did not finish after 30 resumable rounds"
    }

    foreach ($item in $incomplete) {
        $partLength = Get-PartLength $item
        $resumeStart = [long]$item.Start + $partLength
        $arguments = @(
            '-L', '--fail', '--connect-timeout', '30',
            '--range', "$resumeStart-$($item.End)",
            '--output', $item.NextPath, '--silent', '--show-error', $Url
        )
        $item.Process = Start-Process -FilePath $curl -ArgumentList $arguments `
            -RedirectStandardError $item.ErrorPath -WindowStyle Hidden -PassThru
    }

    do {
        Start-Sleep -Seconds 10
        $downloaded = [long]0
        foreach ($item in $items) {
            $downloaded += Get-PartLength $item
            if (Test-Path -LiteralPath $item.NextPath) {
                $downloaded += (Get-Item -LiteralPath $item.NextPath).Length
            }
        }
        $running = @($incomplete | Where-Object { -not $_.Process.HasExited }).Count
        $percent = [math]::Round(100 * $downloaded / $ExpectedBytes, 2)
        Write-Output "RANGE_PROGRESS bytes=$downloaded percent=$percent running=$running round=$round"
    } while ($running -gt 0)

    foreach ($item in $incomplete) {
        Add-DownloadedBytes $item
        if ($item.Process.ExitCode -ne 0) {
            Write-Output "RANGE_RETRY index=$($item.Index) exit=$($item.Process.ExitCode) round=$round"
            if (Test-Path -LiteralPath $item.ErrorPath) {
                Get-Content -LiteralPath $item.ErrorPath
            }
        }
    }
}

foreach ($item in $items) {
    $expectedPartBytes = $item.End - $item.Start + 1
    $actualPartBytes = (Get-Item -LiteralPath $item.PartPath).Length
    if ($actualPartBytes -ne $expectedPartBytes) {
        throw "Range $($item.Index) size mismatch: expected $expectedPartBytes, got $actualPartBytes"
    }
}

$output = [System.IO.File]::Open(
    $destinationPath,
    [System.IO.FileMode]::CreateNew,
    [System.IO.FileAccess]::Write,
    [System.IO.FileShare]::None
)
try {
    foreach ($item in ($items | Sort-Object Index)) {
        $input = [System.IO.File]::OpenRead($item.PartPath)
        try {
            $input.CopyTo($output)
        }
        finally {
            $input.Dispose()
        }
    }
}
finally {
    $output.Dispose()
}

$result = Get-Item -LiteralPath $destinationPath
$resultHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $destinationPath).Hash
if ($result.Length -ne $ExpectedBytes -or $resultHash -ine $ExpectedSha256) {
    throw "Assembled file failed integrity verification: bytes=$($result.Length) sha256=$resultHash"
}

Write-Output "DOWNLOAD_VERIFIED bytes=$($result.Length) sha256=$($resultHash.ToLowerInvariant())"

if (-not $KeepParts) {
    foreach ($item in $items) {
        Remove-Item -LiteralPath $item.PartPath -Force
        if (Test-Path -LiteralPath $item.ErrorPath) {
            Remove-Item -LiteralPath $item.ErrorPath -Force
        }
    }
    Remove-Item -LiteralPath $partsDir -Force
    Write-Output "PARTS_REMOVED $partsDir"
}
