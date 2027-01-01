param([Parameter(Mandatory)][string] $Batch,[Parameter(Mandatory)][string] $ManifestHash,[switch] $Reference4090)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$machine = if ($Reference4090) {'JACK-PC-02-2024'} else {'JACK-PC-10-2022'}
$gpu = if ($Reference4090) {'NVIDIA GeForce RTX 4090'} else {'NVIDIA GeForce GTX 1650 SUPER'}
if ($root -ne "$HOME\FredPlaytest" -or $env:COMPUTERNAME -ne $machine -or $Batch -notmatch '^[a-z0-9]+$') {throw 'Wrong machine, folder or label'}
if (@(Get-CimInstance Win32_VideoController | Where-Object Name -eq $gpu).Count -ne 1) {throw 'Wrong GPU'}
Set-Location -LiteralPath $root
if (Get-Process -Name UnrealGame,Fredericksburg,UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) {throw 'Unreal busy'}
if ((Get-FileHash package_files.json).Hash -ne $ManifestHash) {throw 'Wrong manifest'}
$files=Get-Content -LiteralPath package_files.json -Raw | ConvertFrom-Json
if ((Get-ChildItem Windows -Recurse -File -Force).Count -ne @($files.PSObject.Properties).Count){throw 'File count differs'}
foreach($item in $files.PSObject.Properties){
    if((Get-FileHash -LiteralPath (Join-Path "$root\Windows" $item.Name)).Hash -ne $item.Value){throw "Mismatch $($item.Name)"}
}
$exe="$root\Windows\Fredericksburg\Binaries\Win64\Fredericksburg.exe"
$out="$root\$Batch"
New-Item -ItemType Directory -Path $out | Out-Null
"Verified $ManifestHash" | Tee-Object -FilePath "$out\verified.txt"
$routes=Get-Content -LiteralPath "$Batch.json" -Raw | ConvertFrom-Json
foreach($route in $routes.PSObject.Properties) {
    $name=$route.Name
    if ($name -notmatch '^[a-z0-9]+$'){throw 'Bad route label'}
    $tag=$Batch+'_'+$name
    $plan=$route.Value
    $count=$plan.frames
    $exec="t.MaxFPS 0,t.IdleWhenNotForeground 0,r.VSync 0,r.ScreenPercentage 100,r.DynamicRes.OperationMode 0,r.GPUCsvStatsEnabled 1,CsvCategory LevelStreamingDetail enable,sg.ViewDistanceQuality 3,sg.AntiAliasingQuality 3,sg.ShadowQuality 3,sg.GlobalIlluminationQuality 3,sg.ReflectionQuality 3,sg.PostProcessQuality 3,sg.TextureQuality 3,sg.EffectsQuality 3,sg.FoliageQuality 3,sg.ShadingQuality 3,sg.LandscapeQuality 3,csvprofile STARTFILE=$tag,csvprofile FRAMES=$count"
    $flags=@('/Game/World/Regional/L_RegionalStream',"-UserDir=$root\iso",
        '-usefixedtimestep','-fps=30','-d3d11','-windowed','-RenderOffscreen',
        '-ResX=1920','-ResY=1080','-ForceRes','-nosound','-NoVSync','-unattended',
        '-NoSplash','-NoTraceServer','-UDPMESSAGING_TRANSPORT_ENABLE=false','-NoWrite',
        '-ExitAfterCsvProfiling','-NoScreenMessages',('-ExecCmds="'+$exec+'"'),
        ('-csvExecCmds="'+$plan.commands+'"'),"-abslog=$out\$name.log")
    if ($plan.diag) {$flags+='-LogCmds="LogWorldPartition Verbose,LogLevelStreaming Verbose"'}
    if (($flags -join ' ').Length -gt 16200){throw "Commands too long for $name"}
    $csv="$root\iso\Saved\Profiling\CSV\$tag.csv"
    if(Test-Path -LiteralPath $csv){throw 'Existing capture'}
    if ($plan.macros){
        $dir="$root\Windows\Fredericksburg\Binaries\Fast90"
        New-Item -ItemType Directory -Path $dir | Out-Null
        foreach($macro in $plan.macros.PSObject.Properties){
            if($macro.Name -notmatch '^(90|270)_[0-9]+\.txt$'){throw 'Unexpected macro name'}
            [IO.File]::WriteAllText("$dir\$($macro.Name)",$macro.Value,[Text.Encoding]::ASCII)
        }
    }
    $game=Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) -ArgumentList $flags -WindowStyle Hidden -PassThru
    if (!$game.WaitForExit(300000)) {throw "Timeout on $tag, PID $($game.Id)"}
    if ($game.ExitCode -ne 0) {throw "Unreal exit code $($game.ExitCode) on $tag"}
    if ($plan.macros){
        foreach($macro in $plan.macros.PSObject.Properties){
            $file="$dir\$($macro.Name)"
            if ([IO.File]::ReadAllText($file) -cne $macro.Value){throw "Macro changed $file"}
            Remove-Item -LiteralPath $file
        }
        [IO.Directory]::Delete($dir)
    }
    Copy-Item -LiteralPath $csv -Destination "$out\$name.csv"
    "$tag complete ($count frames)"
}
