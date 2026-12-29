#Requires -Version 7.0
# With the editor closed, run region.ps1 plan, install or restore.
# After R8i, repeat with -Layer houses and then -Layer downtown.
# Restore requires the unmodified install and its saved original files, newest first.
param([ValidateSet('plan','install','restore')][string]$Mode = 'plan',
      [ValidateSet('R8i','houses','downtown')][string]$Layer = 'R8i')
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath "$PSScriptRoot/../../..").FullName
$project = 'R8i'
if ($Layer -ne 'R8i') {
    $Layer = $Layer.ToLowerInvariant()
    $project = 'R12C'
}
$recovery = Join-Path $root "Saved/$Layer-promotion"

function Get-RegionAudit([string]$step) {
    if ($Layer -eq 'R8i') {
        $output = python -B "$PSScriptRoot/region.py" $step --actions
    } else {
        $output = python -B "$PSScriptRoot/increment.py" $Layer $step --actions
    }
    if ($LASTEXITCODE -ne 0) { throw "Region audit failed at $step" }
    $output | ConvertFrom-Json -AsHashtable
}

function Test-RegionTransfer($files, $from, $to, $displaced) {
    foreach ($name in $files.Keys) {
        $source = [IO.Path]::GetFullPath((Join-Path $from $name))
        $target = [IO.Path]::GetFullPath((Join-Path $to $name))
        if (!$source.StartsWith("$from\Content\") -or !$target.StartsWith("$to\Content\")) {
            throw "Path outside Content: $name"
        }
        if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $files[$name]) {
            throw "Source mismatch: $source"
        }
        if ((Test-Path -LiteralPath $target) -and !$displaced.Contains($name)) {
            throw "Occupied: $target"
        }
    }
}

function Move-RegionFiles($files, $from, $to) {
    foreach ($name in $files.Keys) {
        $source = Join-Path $from $name
        $target = Join-Path $to $name
        if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $files[$name]) {
            throw "Changed after preflight: $source"
        }
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
        if (Test-Path -LiteralPath $target) { throw "Occupied: $target" }
        Move-Item -LiteralPath $source -Destination $target
    }
}

if ($Mode -eq 'restore') {
    $audit = Get-RegionAudit restore
    $out = Join-Path $recovery 'withdrawn'
    $inbox = Join-Path $recovery 'original'
    $verify = 'restored'
} else {
    $audit = Get-RegionAudit plan
    if ($Mode -eq 'plan') { $audit.summary; return }
    [void](New-Item -ItemType Directory -Path $recovery)
    if ($Layer -ne 'R8i') {
        $audit.incoming | ConvertTo-Json | Out-File -LiteralPath "$recovery/changes.json" -NoClobber
    }
    $out = Join-Path $recovery 'original'
    $inbox = Join-Path $recovery 'incoming'
    $verify = 'installed'
    # Stage only the delta. A failed copy leaves Content untouched.
    foreach ($name in $audit.incoming.Keys) {
        $target = Join-Path $inbox $name
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
        [IO.File]::Copy((Join-Path $root "Saved/regional-rollout/$project/region/$name"), $target, $false)
    }
}

Test-RegionTransfer $audit.retired $root $out @{}
Test-RegionTransfer $audit.incoming $inbox $root $audit.retired
Move-RegionFiles $audit.retired $root $out
Move-RegionFiles $audit.incoming $inbox $root
$after = Get-RegionAudit $verify
if ($audit.summary.settings -ne $after.summary.settings) {
    throw 'Root configuration or project descriptor changed during transfer'
}
$after.summary
