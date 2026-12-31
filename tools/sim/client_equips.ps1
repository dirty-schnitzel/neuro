# The equipment's own numbers from the client's files (PLAN-simulator, answer 3: "level, skill levels, attribute points, gear"): what an equip or a
# throwing star adds, as the client names it. Reads the COPY of the client's Data folder (tools/cwdata/load.ps1), writes one json a slot. A prototype of
# the plan session: the numbers move into `assets build` in the plan's own step.
#   $env:DOTNET_ReadyToRun=0; pwsh -NoProfile -File tools\sim\client_equips.ps1 -Slots Weapon,Glove -Out F:\dev\maple-corpus\work\simulator-plan\client
#   -Slots Stars: Item\Consume\0207.img (the throwing stars) and 0206.img (arrows)
param([string]$Slots = "Weapon", [string]$Out = "F:\dev\maple-corpus\work\simulator-plan\client", [string]$Data = "")
$ErrorActionPreference = 'Stop'
(Get-Process -Id $PID).PriorityClass = 'Idle'
. "$PSScriptRoot\..\cwdata\load.ps1"
if ($Data) { $D = $Data }                    # another copy of the Data folder (before a patch)
function Open-Bms($p) {
  $f = [MapleLib.WzLib.WzFile]::new($p, [MapleLib.WzLib.WzMapleVersion]::BMS)
  $st = $f.ParseWzFile($null)
  if ("$st" -ne 'Success') { throw "$p : $st" }
  $f
}
# every plain number or word of an `info` node (no pictures, no sub trees)
function Read-Info($info) {
  $e = [ordered]@{}
  foreach ($q in $info.WzProperties) {
    $k = $q.GetType().Name
    if ($k -match 'Int|Short|Long|Float|Double|String') { $e[$q.Name] = "$($q.Value)" }
  }
  $e
}
New-Item -ItemType Directory -Force $Out | Out-Null
foreach ($slot in $Slots -split ',') {
  $all = [ordered]@{}
  if ($slot -eq 'Stars') {
    foreach ($w in Get-ChildItem "$D\Item\Consume" -Filter 'Consume_*.wz') {
      foreach ($img in (Open-Bms $w.FullName).WzDirectory.WzImages | ? Name -in '0206.img', '0207.img') {
        foreach ($it in $img.WzProperties) {
          $info = $it.GetFromPath('info')
          if ($info) { $all[$it.Name] = Read-Info $info; $all[$it.Name]['_nodes'] = (@($it.WzProperties | % { $_.Name }) -join ' ') }
        }
      }
    }
  } else {
    foreach ($w in Get-ChildItem "$D\Character\$slot" -Filter "$($slot)_*.wz") {
      foreach ($img in (Open-Bms $w.FullName).WzDirectory.WzImages) {
        $info = $img.GetFromPath('info')
        if ($info) { $all[($img.Name -replace '\.img$', '')] = Read-Info $info }
        $img.UnparseImage()
      }
    }
  }
  $all | ConvertTo-Json -Depth 4 -Compress | Set-Content -Encoding utf8 "$Out\$slot.json"
  "$slot : $($all.Count)"
}
