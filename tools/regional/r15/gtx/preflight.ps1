& {
    param([switch] $Reference4090, [string] $RunnerHash)
    $ErrorActionPreference = 'Stop'
    $root = Join-Path $HOME 'FredPlaytest'
    $machine = if ($Reference4090) {'JACK-PC-02-2024'} else {'JACK-PC-10-2022'}
    $gpu = if ($Reference4090) {'NVIDIA GeForce RTX 4090'} else {'NVIDIA GeForce GTX 1650 SUPER'}
    if ($env:COMPUTERNAME -ne $machine) {throw 'Wrong host'}
    $adapter = @(Get-CimInstance Win32_VideoController | Where-Object Name -eq $gpu)
    if ($adapter.Count -ne 1) {throw 'Wrong GPU'}
    # The paired reader checks that the recorded driver stays constant within a comparison.
    if ($Reference4090 -and (Get-CimInstance Win32_Processor).Name -notmatch '\bi9-14900KF\b') {throw 'Wrong reference CPU'}
    if (Get-Process UnrealGame,Fredericksburg,UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) {throw 'Unreal busy'}
    if ((Get-Item -LiteralPath $root -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Linked playtest path'}
    Set-Location -LiteralPath $root
    foreach ($tag in ('BATCHES' -split ',')) {
        if ((Test-Path -LiteralPath $tag) -or (Test-Path -LiteralPath "$tag.json")) {throw "Existing batch $tag"}
    }
    $expected = 'EXPECTED'
    if ($expected -eq 'empty') {
        if (Get-ChildItem -Force) {throw 'Supply --replace with the prior run label'}
    } else {
        if (Get-ChildItem -Recurse -Force -Attributes ReparsePoint) {throw 'Linked playtest files'}
        if ($RunnerHash -and (Get-FileHash bench.ps1).Hash -ne $RunnerHash) {throw 'Unexpected benchmark runner'}
        if ((Get-FileHash package_files.json).Hash -ne $expected) {throw 'Unexpected installed manifest'}
        $files = (Get-Content -LiteralPath package_files.json -Raw | ConvertFrom-Json).PSObject.Properties
        if ((Get-ChildItem Windows -Force -File -Recurse).Count -ne @($files).Count) {throw 'Unexpected file count'}
        foreach ($file in $files) {
            $path = Join-Path "$root\Windows" $file.Name
            if ((Get-FileHash -LiteralPath $path).Hash -ne $file.Value) {throw "Installed file changed $path"}
        }
    }
    'Ready'
}
