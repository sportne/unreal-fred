# Restricted to the stationary R18.5 comparison on the explicitly approved 4090.
param([Parameter(Mandatory)][string]$Tag, [Parameter(Mandatory)][string]$PlanHash)
$ErrorActionPreference='Stop'
$root = Join-Path $HOME 'FredPlaytest'
if ($env:COMPUTERNAME -ne 'JACK-PC-02-2024' -or $PSScriptRoot -ne $root -or $Tag -cnotmatch '^fx[0-9a-z]+$'){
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
$events = $plan.commands.Replace('@OUT@',$out.Replace('\','/'))
$flags = @('/Game/World/Regional/L_RegionalStream',"-UserDir=$root\iso",
    '-usefixedtimestep','-fps=30','-windowed','-RenderOffscreen',
    "-ResX=$($plan.width)","-ResY=$($plan.height)",'-ForceRes','-NoSound','-NoVSync',
    '-unattended','-NoSplash','-NoTraceServer','-UDPMESSAGING_TRANSPORT_ENABLE=false',
    '-NoWrite','-NoSaveConfig','-NoScreenMessages','-ExitAfterCsvProfiling') + @($plan.flags) + @(
    ('-ExecCmds="' + $plan.startup + '"'), ('-csvExecCmds="' + $events + '"'),"-abslog=$out\city.log")
if (($flags -join ' ').Length -gt 16200){throw 'Excessive command line'}
$game = Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) -ArgumentList $flags -WindowStyle Hidden -PassThru
if (!$game.WaitForExit(600000)) {throw "Timeout on $Tag, PID $($game.Id)"}
if ($game.ExitCode -ne 0) {throw "Unreal exit code $($game.ExitCode) on $Tag"}
Copy-Item -LiteralPath $csv -Destination "$out\city.csv"
"Verified $($plan.manifest)" | Set-Content -Encoding ASCII -LiteralPath "$out\verified.txt"
"$Tag complete"
