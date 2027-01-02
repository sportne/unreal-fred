# R20G/H. Real-time 60 FPS pacing and separate fixed-step photography.
param([Parameter(Mandatory)][string]$Tag, [Parameter(Mandatory)][string]$PlanHash)
$ErrorActionPreference='Stop'
$root = Join-Path $HOME 'FredPlaytest'
$reference = $env:COMPUTERNAME -eq 'JACK-PC-02-2024' -and $Tag -cmatch '^fx((dx11q|base|vsm)[gp]|(batch|uncached|coarse|bias|clip|level|near|far)g)$'
$gtx = $env:COMPUTERNAME -eq 'JACK-PC-10-2022' -and $Tag -ceq 'fxh20p'
if ($PSScriptRoot -ne $root -or !($reference -or $gtx)){
    throw 'Wrong machine, folder or schedule'
}
if (Get-Process Fredericksburg,UnrealGame,UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
    throw 'Unreal busy'
}
Set-Location -LiteralPath $root
if ((Get-FileHash -LiteralPath "$Tag.json").Hash -ne $PlanHash) {throw 'Unexpected schedule'}
$plan = Get-Content -LiteralPath "$Tag.json" -Raw | ConvertFrom-Json
if ($plan.manifest -ne (Get-FileHash -LiteralPath 'package_files.json').Hash) {throw 'Manifest changed'}
$out = Join-Path $root $Tag
New-Item -ItemType Directory -Path $out | Out-Null
$exe = Join-Path $root 'Windows\Fredericksburg\Binaries\Win64\Fredericksburg.exe'
$csv = Join-Path $root "iso\Saved\Profiling\CSV\$Tag.csv"
if (Test-Path -LiteralPath $csv) {throw 'Existing capture'}
$events = $plan.compact.Replace('@OUT@',$out.Replace('\','/'))
$profile = Join-Path $root 'iso\Saved\Profiling'
if ($plan.rows) {
    $prior = @(Get-ChildItem -LiteralPath $profile -Filter 'VSMStats*.csv' -File -Recurse -ErrorAction SilentlyContinue | ForEach-Object {$_.FullName})
}
$flags = @('/Game/World/Regional/L_RegionalStream',"-UserDir=$root\iso",
    '-windowed','-RenderOffscreen',
    "-ResX=$($plan.width)","-ResY=$($plan.height)",'-ForceRes','-NoSound','-NoVSync',
    '-unattended','-NoSplash','-NoTraceServer','-UDPMESSAGING_TRANSPORT_ENABLE=false',
    '-NoWrite','-NoSaveConfig','-NoScreenMessages','-ExitAfterCsvProfiling') + @($plan.flags) + @(
    ('-ExecCmds="' + $plan.startup + '"'), ('-csvExecCmds="' + $events + '"'),"-abslog=$out\city.log")
if ($plan.paced) {
    if ($Tag -notmatch 'p$' -or $plan.startup -notmatch '(^|,)t\.MaxFPS 60(,|$)' -or $plan.commands -match 'shot -nosuffix') {throw 'Unexpected paced launch'}
} else {
    if ($Tag -notmatch 'g$' -or $plan.score.Count) {throw 'Use fixed steps for images only'}
    $flags += @('-usefixedtimestep','-fps=60')
}
if (($flags -join ' ').Length -gt 16200){throw 'Excessive command line'}
# Relative exec names resolve under ../../Binaries in ULocalPlayer.
# Only create fresh two-character files. Never overwrite an installed file.
$binaries = Join-Path $root 'Windows\Fredericksburg\Binaries'
$created = [Collections.Generic.List[string]]::new()
try {
    foreach ($entry in $plan.scripts.PSObject.Properties) {
        if ($entry.Name -cnotmatch '^[a-z0-9]{2}$') {throw 'Bad macro key'}
        $path = Join-Path $binaries $entry.Name
        $data = ($entry.Value -join "`r`n").Replace('@OUT@',$out.Replace('\','/')) + "`r`n"
        $stream = [IO.File]::Open($path, 'CreateNew', 'Write')
        $created.Add($path)
        try {
            $bytes = [Text.Encoding]::ASCII.GetBytes($data)
            $stream.Write($bytes,0,$bytes.Length)
        } finally { $stream.Dispose() }
    }
    $game = Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) -ArgumentList $flags -WindowStyle Hidden -PassThru
    if (!$game.WaitForExit(600000)) {throw "Timeout on $Tag, PID $($game.Id)"}
    if ($game.ExitCode -ne 0) {throw "Unreal exit code $($game.ExitCode) on $Tag"}
} finally {
    foreach ($item in $created) { Remove-Item -LiteralPath $item }
}
Copy-Item -LiteralPath $csv -Destination "$out\city.csv"
if ($plan.rows) {
    $stats = @(Get-ChildItem -LiteralPath $profile -Filter 'VSMStats*.csv' -File -Recurse | Where-Object {$_.FullName -notin $prior})
    if ($stats.Count -eq 1 -and (Select-String -LiteralPath "$out\city.log" -SimpleMatch -Pattern $stats[0].Name -Quiet)) {
        Copy-Item -LiteralPath $stats[0].FullName -Destination "$out\VSMStats.csv"
    }
}
"Verified $($plan.manifest)" | Set-Content -Encoding ASCII -LiteralPath "$out\verified.txt"
"$Tag complete"
