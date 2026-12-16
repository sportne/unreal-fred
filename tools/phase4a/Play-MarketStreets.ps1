[CmdletBinding()]
param(
    [string]$EngineRoot,
    [switch]$Stock,
    [switch]$Balanced,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
if ($Stock -and $Balanced) { throw 'Choose either -Stock or -Balanced, not both.' }
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$project = Join-Path $root 'Fredericksburg.uproject'
$version = (Get-Content -Raw -LiteralPath $project | ConvertFrom-Json).EngineAssociation
if ($version -ne '5.9') { throw "Expected Unreal Engine 5.9, found $version." }
if (-not (Test-Path -LiteralPath (Join-Path $root 'Content\World\MarketStreets\L_MarketStreets.umap') -PathType Leaf)) {
    throw 'MarketStreets is missing from this project.'
}

# Launcher installs can also be registered by GUID under the current user.
function Get-MarketEngineRoots {
    $key = Get-Item -LiteralPath 'HKCU:\Software\Epic Games\Unreal Engine\Builds' -ErrorAction SilentlyContinue
    if ($key) { $key.GetValue($version) }
    $machine = Get-Item -LiteralPath "HKLM:\SOFTWARE\EpicGames\Unreal Engine\$version" -ErrorAction SilentlyContinue
    if ($machine) { $machine.GetValue('InstalledDirectory') }
    $manifest = Join-Path $env:ProgramData 'Epic\UnrealEngineLauncher\LauncherInstalled.dat'
    if (Test-Path -LiteralPath $manifest) {
        $apps = (Get-Content -Raw -LiteralPath $manifest | ConvertFrom-Json).InstallationList
        foreach ($app in $apps) {
            if ($app.AppName -eq "UE_$version") { $app.InstallLocation }
        }
    }
    if ($key) {
        foreach ($name in $key.GetValueNames()) {
            $path = $key.GetValue($name)
            if ($path -and (Split-Path -Path $path -Leaf) -eq "UE_$version") { $path }
        }
    }
}

$roots = if ($EngineRoot) { $EngineRoot } else { Get-MarketEngineRoots }
$editor = $null
foreach ($path in $roots) {
    if (-not $path) { continue }
    $exe = Join-Path $path 'Engine\Binaries\Win64\UnrealEditor.exe'
    $build = Join-Path $path 'Engine\Build\Build.version'
    if ((Test-Path -LiteralPath $exe -PathType Leaf) -and (Test-Path -LiteralPath $build -PathType Leaf)) {
        $info = Get-Content -Raw -LiteralPath $build | ConvertFrom-Json
        if ("$($info.MajorVersion).$($info.MinorVersion)" -eq $version) {
            $editor = (Resolve-Path -LiteralPath $exe).Path
            break
        }
    }
}
if (-not $editor) { throw 'Cannot find UE 5.9. Supply -EngineRoot pointing to the folder containing Engine.' }

$commands = @(
    'sg.ViewDistanceQuality 3', 'sg.AntiAliasingQuality 3', 'sg.ShadowQuality 3',
    'sg.GlobalIlluminationQuality 3', 'sg.ReflectionQuality 3', 'sg.PostProcessQuality 3',
    'sg.TextureQuality 3', 'sg.EffectsQuality 3', 'sg.FoliageQuality 3',
    'sg.ShadingQuality 3', 'sg.LandscapeQuality 3', 'r.AntiAliasingMethod 4',
    'r.ScreenPercentage 100', 'r.DynamicRes.OperationMode 0', 'r.VSync 0', 't.MaxFPS 0'
)
if ($Balanced) { $commands += 'r.TSR.History.ScreenPercentage 150' }
elseif (-not $Stock) { $commands += 'r.TSR.History.ScreenPercentage 100' }
$arguments = '"{0}" /Game/World/MarketStreets/L_MarketStreets -game -d3d11 -windowed -ResX=1920 -ResY=1080 -ForceRes -NoVSync -NoWrite -ExecCmds="{1}"' -f $project, ($commands -join ',')
if ($DryRun) {
    '"{0}" {1}' -f $editor, $arguments
    return
}
Start-Process -FilePath $editor -WorkingDirectory $root -ArgumentList $arguments
