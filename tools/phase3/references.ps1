# Local reference only. Keep the packet and its page excerpts in ignored Saved.
# Source https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Agenda/_01122026-2110?packet=true
$ErrorActionPreference = 'Stop'
$cache = Join-Path $PSScriptRoot '..\..\Saved\phase3'
$packet = Join-Path $cache 'packet.pdf'
$renderer = (Get-Command pdftoppm -CommandType Application).Source
if ((Get-FileHash -LiteralPath $packet -Algorithm SHA256).Hash -ne
    'DFB7CFBE96D5E896F62DE38C3AE7E288B514F420D510404B1861C6336F8C49EA') {
    throw 'The city packet has changed. Verify its pagination and crop positions first.'
}

# Bounds on the rotated 1320 x 855 preview, rendered directly at triple size.
function Export-CarolineReference([string]$view, [int]$page, [int]$x, [int]$y, [int]$w, [int]$h) {
    $prefix = Join-Path $cache "reference-$view"
    & $renderer -f $page -l $page -singlefile -scale-to 3960 -png `
        -x ($x*3) -y ($y*3) -W ($w*3) -H ($h*3) $packet $prefix
    if ($LASTEXITCODE -ne 0) { throw "Rendering page $page failed for $view." }
}

Export-CarolineReference street   47  45 153 546 317
Export-CarolineReference doors    48  23  28 967 622
Export-CarolineReference uphill   46  45 350 1008 299
Export-CarolineReference front    47  31 100 590 466
Export-CarolineReference straight 44  29  56 530 288
Export-CarolineReference alley    46  22  31 1128 269
Export-CarolineReference back     44 614 399 396 245
Export-CarolineReference corner   46 583  35 491 263
Export-CarolineReference service  48 632 152 247 190
