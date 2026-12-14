# The status bar's own pictures for the dashboard's palette (PLAN-dashboard, the look): every canvas of the UI
# images whose name starts with StatusBar (and the chat / menu ones next to them) from the COPY of the client's
# Data folder ($D of tools\cwdata\load.ps1). Reads the copy only; writes F:\dev\maple-corpus\work\dashboard-plan\look\export\
# (never cw-data\export). The pictures exported by tools\cwdata\export_slots.ps1 (QuickSlot.img) are not repeated.
#   $env:DOTNET_ReadyToRun=0; pwsh -NoProfile -File tools\dash\look\export_statusbar.ps1 [-List]
param([string]$Out = 'F:\dev\maple-corpus\work\dashboard-plan\look\export', [switch]$List)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\..\..\cwdata\load.ps1"

function Open-Bms($p) {
  $f = [MapleLib.WzLib.WzFile]::new($p, [MapleLib.WzLib.WzMapleVersion]::BMS)
  $st = $f.ParseWzFile($null)
  if ("$st" -ne 'Success') { throw "$p : $st" }
  $f
}
$script:canvasDirs = @{}
function Get-OutlinkTarget([string]$link) {   # the same as tools\cwdata\export_slots.ps1's
  $parts = $link -split '/'
  $k = [Array]::FindIndex($parts, [Predicate[string]] { param($s) $s.EndsWith('.img') })
  if ($k -lt 1) { throw "bad _outlink $link" }
  $dir = ($parts[0..($k - 1)] -join '\')
  if (-not $script:canvasDirs.ContainsKey($dir)) {
    $imgs = @{}
    foreach ($w in Get-ChildItem "$D\$dir" -Filter "$($parts[$k - 1])_*.wz") {
      foreach ($i in (Open-Bms $w.FullName).WzDirectory.WzImages) { $imgs[$i.Name] = $i }
    }
    $script:canvasDirs[$dir] = $imgs
  }
  $img = $script:canvasDirs[$dir][$parts[$k]]
  if (-not $img) { throw "_outlink $link : no image $($parts[$k]) in $D\$dir" }
  $img.GetFromPath(($parts[($k + 1)..($parts.Count - 1)] -join '/'))
}
function Save-Png($bmp, $path) {
  New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
  $bmp.Save($path, [Drawing.Imaging.ImageFormat]::Png)
  $bmp.Dispose()
}
$script:n = 0
$fails = [Collections.Generic.List[string]]::new()
function Export-Canvases($prop, $img, [string]$base) {
  foreach ($c in $prop.WzProperties) {
    $nm = ($c.Name -replace '[\/:*?"<>|]', '_').Trim()
    if ($c -is [MapleLib.WzLib.WzProperties.WzCanvasProperty]) {
      try {
        $cc = $c
        for ($hop = 0; $hop -lt 8; $hop++) {
          $in = $cc.GetProperty('_inlink'); $ol = $cc.GetProperty('_outlink')
          if ($in) { $cc = $img.GetFromPath($in.Value) } elseif ($ol) { $cc = Get-OutlinkTarget $ol.Value } else { break }
        }
        $o = $c.GetProperty('origin')
        Save-Png ($cc.GetBitmap()) "$base\$nm.png"
        if ($o) { Set-Content -Encoding utf8 "$base\$nm.origin.txt" "$($o.X) $($o.Y)" }
        $script:n++
      } catch { $fails.Add("$($img.Name) $base/$($c.Name): $_") }
    } elseif ($c.WzProperties) {
      Export-Canvases $c $img "$base\$nm"
    }
  }
}
foreach ($w in Get-ChildItem "$D\UI" -Filter 'UI_*.wz') {
  $ui = Open-Bms $w.FullName
  foreach ($img in $ui.WzDirectory.WzImages) {
    if ($List) { "$($w.Name) $($img.Name)"; continue }
    if ($img.Name -like 'StatusBar*') { Export-Canvases $img $img "$Out\$($img.Name)" }
  }
}
"exported $script:n pictures to $Out; $($fails.Count) failed"
$fails | Select-Object -First 20
