# The equipment's own numbers from the client's files (PLAN-simulator D3): what an equip or a throwing star adds and asks for, as the client names it.
# Reads the COPY of the game's Data folder ($D in load.ps1), never the install. Writes <Out>\Character\equips.json only:
#   {"Cap": {"01002000": {"reqLevel": "5", "incPDD": "6", ...}, ...}, ..., "Stars": {"02070000": {...}}}: every plain number of each `info` node but 0
# Called by export.ps1 at its end; alone (after a patch, or to refresh only this part), ~10 s:
#   $env:DOTNET_ReadyToRun=0; pwsh -NoProfile -File tools\cwdata\export_equips.ps1
# then `python -m neuro assets build` -> assets/mcw/equips.json. Its prototype: tools/sim/client_equips.ps1.
param([string]$Out = 'C:\Users\Yoav\dev\cw-data\export')
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\load.ps1"

function Open-Bms($p) {
  $f = [MapleLib.WzLib.WzFile]::new($p, [MapleLib.WzLib.WzMapleVersion]::BMS)
  $st = $f.ParseWzFile($null)
  if ("$st" -ne 'Success') { throw "$p : $st" }
  $f
}
function Read-Info($info) {
  $e = [ordered]@{}
  foreach ($q in $info.WzProperties) {
    if ($q.GetType().Name -match 'Int|Short|Long|Float|Double|String' -and "$($q.Value)" -match '^-?\d+(\.\d+)?$' -and [double]"$($q.Value)" -ne 0) { $e[$q.Name] = "$($q.Value)" }
  }
  $e
}
$all = [ordered]@{}
foreach ($slot in 'Accessory', 'Cap', 'Cape', 'Coat', 'Glove', 'Longcoat', 'Pants', 'Ring', 'Shield', 'Shoes', 'Weapon') {
  $all[$slot] = [ordered]@{}
  foreach ($w in Get-ChildItem "$D\Character\$slot" -Filter "$($slot)_*.wz") {
    foreach ($img in (Open-Bms $w.FullName).WzDirectory.WzImages) {
      $info = $img.GetFromPath('info')
      if ($info) { $all[$slot][($img.Name -replace '\.img$', '')] = Read-Info $info }
      $img.UnparseImage()
    }
  }
}
$all['Stars'] = [ordered]@{}
foreach ($w in Get-ChildItem "$D\Item\Consume" -Filter 'Consume_*.wz') {
  foreach ($img in (Open-Bms $w.FullName).WzDirectory.WzImages | ? Name -eq '0207.img') {
    foreach ($it in $img.WzProperties) { $info = $it.GetFromPath('info'); if ($info) { $all['Stars'][$it.Name] = Read-Info $info } }
  }
}
New-Item -ItemType Directory -Force "$Out\Character" | Out-Null
$all | ConvertTo-Json -Depth 4 -Compress | Set-Content -Encoding utf8 "$Out\Character\equips.json"
"equips: $(($all.Values | % { $_.Count } | Measure-Object -Sum).Sum) in $($all.Count) slots"
