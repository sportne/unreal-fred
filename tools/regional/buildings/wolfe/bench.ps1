# One packaged build in a single test directory. Run this script on the dedicated GTX.
param(
    [Parameter(Mandatory)] [ValidatePattern('^[a-z0-9]+$')] [string]$Label,
    [ValidateSet("all", "views", "flight")] [string]$Mode = "all",
    [ValidateRange(1, 10)] [int]$Repeats = 3,
    [string]$Manifest = "package_files.json",
    [string]$Poses = "views.json"
)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$project = Join-Path $root Windows
$exe = Join-Path $project "Engine\Binaries\Win64\UnrealGame.exe"
$views = Get-Content -LiteralPath (Join-Path $root $Poses) -Raw | ConvertFrom-Json
if ($views.realOnly -and $views.fieldOnly) { throw "Conflicting flight filters" }
if ($root -match '[ ,"]') { throw "Use a test directory without spaces or commas." }
$inventory = Get-Content -LiteralPath (Join-Path $root $Manifest) -Raw | ConvertFrom-Json
foreach ($file in $inventory.PSObject.Properties) {
    $path = Join-Path $project $file.Name
    if ((Get-FileHash -LiteralPath $path).Hash -ne $file.Value) { throw "Digest mismatch $($file.Name)" }
}
if ((Get-ChildItem -LiteralPath $project -Recurse -File).Count -ne @($inventory.PSObject.Properties).Count) {
    throw "Unexpected files in the test package"
}
if (Get-Process -Name UnrealGame,Fredericksburg,UnrealEditor -ErrorAction SilentlyContinue) { throw "Unreal busy" }
$out = Join-Path $root $Label
New-Item -Path $out -ItemType Directory -ErrorAction Stop | Out-Null
$base = '5:r.TSR.History.ScreenPercentage 100,6:r.Shadow.CSM.MaxCascades 2,7:r.Shadow.MaxCSMResolution 1024,9:r.AntiAliasingMethod 4,12:r.ScreenPercentage,14:r.ShadowQuality,17:t.MaxFPS,19:r.VSync,21:r.AntiAliasingMethod,22:r.TSR.History.ScreenPercentage,23:r.Shadow.CSM.MaxCascades,24:r.Shadow.MaxCSMResolution,28:FOV 78,33:Ghost'
function Invoke-WolfeRun([string]$Name, [int]$Count, [string]$Moves) {
    $tag = $Label + '_' + $Name
    $exec = "t.MaxFPS 0,t.IdleWhenNotForeground 0,r.VSync 0,r.ScreenPercentage 100,r.DynamicRes.OperationMode 0,r.GPUCsvStatsEnabled 1,sg.ViewDistanceQuality 3,sg.AntiAliasingQuality 3,sg.ShadowQuality 3,sg.GlobalIlluminationQuality 3,sg.ReflectionQuality 3,sg.PostProcessQuality 3,sg.TextureQuality 3,sg.EffectsQuality 3,sg.FoliageQuality 3,sg.ShadingQuality 3,sg.LandscapeQuality 3,csvprofile STARTFILE=$tag,csvprofile FRAMES=$Count"
    if ($views.runtime) { $exec = "CsvCategory LevelStreamingDetail enable," + $exec }
    $flags = @('..\..\..\Fredericksburg\Fredericksburg.uproject', "-UserDir=$root\iso",
        '-usefixedtimestep', '-fps=30', '-d3d11', '-windowed', '-RenderOffscreen',
        '-ResX=1920', '-ResY=1080', '-ForceRes', '-nosound', '-NoVSync', '-unattended',
        '-NoSplash', '-NoTraceServer', '-UDPMESSAGING_TRANSPORT_ENABLE=false', '-NoWrite',
        '-ExitAfterCsvProfiling', '-NoScreenMessages', ('-ExecCmds="' + $exec + '"'),
        ('-csvExecCmds="' + $Moves + '"'), "-abslog=$out\$Name.log")
    if (($flags -join ' ').Length -gt 16200) { throw 'Camera script too long' }
    $game = Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) -ArgumentList $flags -WindowStyle Hidden -PassThru
    if (!$game.WaitForExit(210000)) { throw "Timeout on $tag, PID $($game.Id)" }
    if ($game.ExitCode -ne 0) { throw "Unreal exit code $($game.ExitCode) on $tag" }
    $csv = "$root\iso\Saved\Profiling\CSV\$tag.csv"
    if ((Get-Content -LiteralPath $csv).Count -lt ($Count + 1)) { throw "Short capture $tag" }
    Copy-Item -LiteralPath $csv -Destination "$out\$Name.csv"
    "$tag complete ($Count frames)"
}
if ($Mode -ne 'flight') {
    $moves = $base
    $frame = 44
    foreach ($pose in $views.poses.PSObject.Properties) {
        $moves += ",$frame" + ":BugItGo $($pose.Value)"
        $frame += if ($frame -eq 44 -or $pose.Name -in 'Return','MS01','Field','Rejoin','FarGate','HomeAgain') { 180 } else { 57 }
        if ($views.runtime -and $pose.Name -in 'Odd','Field','Rejoin','FarGate','HomeAgain') {
            # Stream residency is diagnostic. Run it only during the untimed stills.
            $moves += ",$frame" + ":GetAll StaticMeshComponent StaticMesh"
            $frame += 10
            if ($views.settle -and $pose.Name -eq 'Rejoin') {
                # Test the normal purge interval separately from the regular profiles.
                $frame += 2100
                $moves += ",$frame" + ":GetAll StaticMeshComponent StaticMesh"
                $frame += 10
            }
        }
        $fileName = (Join-Path $out ($pose.Name + '.png')).Replace('\','/')
        $moves += ",$frame" + ":shot -nosuffix filename=$fileName"
        $frame += 4
    }
    Invoke-WolfeRun "views" ($frame + 10) $moves
    if ((Get-ChildItem -LiteralPath $out -Filter '*.png').Count -ne @($views.poses.PSObject.Properties).Count) { throw "Missing view" }
}
if ($Mode -ne 'views') {
    $plans = @()
    $k = 0
    foreach ($route in $views.paths) {
        $key = @("odd", "even", "pad", "sweep", "stream")[$k++]
        if (!$key -or $route.Count -ne 240) { throw 'Unexpected route' }
        if ($views.realOnly -and $key -in "pad","sweep") { continue }
        if ($views.fieldOnly -and $key -notin "pad","sweep") { continue }
        $moves = $base + ",44:BugItGo $($route[0])"
        $frame = 234
        foreach ($pose in $route) {
            $moves += ",$frame" + ":BugItGo $pose"
            $frame++
        }
        # Discard ten frames at either end for GPU latency and end effects.
        $plans += @{key=$key; moves=$moves; frames=($frame + 15); first=244; end=($frame - 10)}
    }
    $plans | ForEach-Object { @{key=$_.key; first=$_.first; end=$_.end} } |
        ConvertTo-Json | Set-Content -LiteralPath "$out\intervals.json" -Encoding ASCII
    for ($i = 1; $i -le $Repeats; $i++) {
        foreach ($plan in $plans) { Invoke-WolfeRun ($plan.key + $i) $plan.frames $plan.moves }
    }
}
