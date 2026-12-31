# What the simulator's picture needs of the client and export.ps1 does not write (PLAN-simulator step 2): characters part by part, stars, skills' effects, numbers.
#   $env:DOTNET_ReadyToRun=0; pwsh -NoProfile -File tools\cwdata\export_look.ps1 [-Ids 01002000,...]      then: python -m neuro assets look
# Reads the COPY of the client's Data folder (load.ps1; never the install). Writes to <Out>\Look, for every image:
#   <path>.json              its whole tree: a canvas {"$c": [w, h, "png/..."], origin, map, z, delay ...}, a link {"$u": path}, a vector [x, y]
#   png\<path>\<node>.png    its pictures, _inlink / _outlink followed, as stored (facing left)
# and export.json: pictures and bytes an image, what failed. By default: what the characters' [look] tables name (profiles/), every star, every skill of assets/mcw/skills.json,
# the damage numbers, the tombstone, the afterimages of the claws. -Ids: more items.
param([string]$Out = 'C:\Users\Yoav\dev\cw-data\export', [string]$Ids = '', [string]$Afterimages = 'swordOL,hit')
$ErrorActionPreference = 'Stop'
(Get-Process -Id $PID).PriorityClass = 'Idle'
. "$PSScriptRoot\load.ps1"
$repo = Resolve-Path "$PSScriptRoot\..\.."
$look = "$Out\Look"

function Open-Bms($p) {
  $f = [MapleLib.WzLib.WzFile]::new($p, [MapleLib.WzLib.WzMapleVersion]::BMS)
  $st = $f.ParseWzFile($null)
  if ("$st" -ne 'Success') { throw "$p : $st" }
  $f
}
$script:files = @{}
function Get-Images([string]$dir) {                       # Data\<dir>\<leaf>_NNN.wz -> name -> image
  if (-not $script:files.ContainsKey($dir)) {
    $h = @{}
    foreach ($w in Get-ChildItem "$D\$dir" -Filter "$(Split-Path $dir -Leaf)_*.wz") {
      foreach ($i in (Open-Bms $w.FullName).WzDirectory.WzImages) { $h[$i.Name] = $i }
    }
    $script:files[$dir] = $h
  }
  $script:files[$dir]
}
$fails = [Collections.Generic.List[string]]::new()
function Get-Bitmap($c, $img) {
  for ($hop = 0; $hop -lt 8; $hop++) {
    $in = $c.GetProperty('_inlink'); $o = $c.GetProperty('_outlink')
    if ($in) { $c = $img.GetFromPath($in.Value) }
    elseif ($o) {
      $s = $o.Value -split '/'
      $k = [Array]::FindIndex($s, [Predicate[string]] { param($x) $x.EndsWith('.img') })
      $img = (Get-Images ($s[0..($k - 1)] -join '\'))[$s[$k]]
      if (-not $img) { throw "no image: $($o.Value)" }
      $c = $img.GetFromPath(($s[($k + 1)..($s.Count - 1)] -join '/'))
    }
    else {
      $b = $c.GetBitmap()
      if (-not $b) { throw "no bitmap, format $($c.PngProperty.Format)" }
      return $b
    }
    if (-not $c) { throw 'broken link' }
  }
  throw 'link loop'
}
function Read-Node($p, $img, [string]$path, [string]$rel) {
  $e = [ordered]@{}
  foreach ($q in $p.WzProperties) {
    $n = "$($q.Name)"; $t = $q.GetType().Name
    if ($n -in '_outlink', '_inlink', '_hash') { continue }
    if ($t -eq 'WzVectorProperty') { $e[$n] = @([int]$q.X.Value, [int]$q.Y.Value) }
    elseif ($t -eq 'WzUOLProperty') { $e[$n] = @{ '$u' = "$($q.Value)" } }
    elseif ($t -match 'Int|Short|Long') { $e[$n] = [long]$q.Value }
    elseif ($t -match 'Float|Double') { $e[$n] = [double]$q.Value }
    elseif ($t -eq 'WzStringProperty') { $e[$n] = "$($q.Value)" }
    elseif ($t -eq 'WzCanvasProperty') {
      $s = Read-Node $q $img "$path$n." $rel
      try {
        $b = Get-Bitmap $q $img
        $f = "png/$rel/$path$n.png"; $full = "$look\$($f -replace '/', '\')"
        [void][IO.Directory]::CreateDirectory((Split-Path $full))
        $b.Save($full, [Drawing.Imaging.ImageFormat]::Png)
        $s['$c'] = @([int]$b.Width, [int]$b.Height, $f)
        $script:nPng++; $script:bytes += (Get-Item $full).Length
        $b.Dispose()
      } catch { $fails.Add("$rel $path$n : $_") }
      $e[$n] = $s
    }
    elseif ($q.WzProperties) { $e[$n] = Read-Node $q $img "$path$n." $rel }
    else { $e[$n] = $null }
  }
  $e
}
$report = [ordered]@{}
function Export-Node($p, $img, [string]$rel) {
  $script:nPng = 0; $script:bytes = 0
  $full = "$look\$($rel -replace '/', '\').json"
  [void][IO.Directory]::CreateDirectory((Split-Path $full))
  $j = Read-Node $p $img '' $rel | ConvertTo-Json -Depth 40 -Compress
  [IO.File]::WriteAllText($full, $j)
  $report[$rel] = @{ png = $script:nPng; png_bytes = $script:bytes; json_bytes = $j.Length }
}
function Slot-Of([string]$id) {                           # the folder of Character\ an item is in (draw/figure.py has the same table)
  $k = [int]$id.Substring(0, 4); $n = [int]$id
  if ($n -lt 20000) { '' } elseif ($n -lt 30000) { 'Face' } elseif ($n -lt 1000000) { 'Hair' } elseif ($k -ge 130 -and $k -lt 180) { 'Weapon' }
  else {
    @{ 100 = 'Cap'; 101 = 'Accessory'; 102 = 'Accessory'; 103 = 'Accessory'; 104 = 'Coat'; 105 = 'Longcoat'; 106 = 'Pants'; 107 = 'Shoes'; 108 = 'Glove'
       109 = 'Shield'; 110 = 'Cape'; 111 = 'Ring' }[$k]
  }
}

# ---- which part lies over which, which one another item hides
foreach ($n in 'zmap.img', 'smap.img') {
  $img = (Get-Images 'Base')[$n]; $o = [ordered]@{}
  [void]$img.ParseImage()
  foreach ($q in $img.WzProperties) { $o[$q.Name] = $(if ($q.PSObject.Properties['Value']) { "$($q.Value)" } else { '' }) }
  [void][IO.Directory]::CreateDirectory("$look\Base")
  [IO.File]::WriteAllText("$look\Base\$n.json", ($o | ConvertTo-Json -Compress))
}
# ---- the characters' parts
$looks = Get-ChildItem "$repo\profiles" -Filter '*.toml' -Recurse | Get-Content | Where-Object { $_ -match '^ids = \[' } | ForEach-Object { [regex]::Matches($_, '"(\d{8})"') } | ForEach-Object { $_.Groups[1].Value }
$all = @($looks) + @($Ids -split ',' | Where-Object { $_ }) | Sort-Object -Unique
foreach ($id in $all) {
  $s = Slot-Of $id; $dir = $(if ($s) { "Character\$s" } else { 'Character' })
  $img = (Get-Images $dir)["$id.img"]
  if ($img) { Export-Node $img $img "$($dir -replace '\\', '/')/$id" } else { $fails.Add("no item $id") }
}
# ---- stars, skills, numbers and the tombstone, a swing's arc
$img = (Get-Images 'Item\Consume')['0207.img']
foreach ($it in $img.WzProperties) { if ($it.GetFromPath('bullet')) { Export-Node $it.GetFromPath('bullet') $img "Item/stars/$($it.Name)" } }
$sk = (Open-Ms "$D\Packs\Skill_00000.ms").WzDirectory.WzImages
foreach ($k in (Get-Content "$repo\assets\mcw\skills.json" -Raw | ConvertFrom-Json -AsHashtable).skills.Keys) {
  $id = ([int]$k).ToString('0000000'); $job = $id.Substring(0, 3)
  $img = $sk | Where-Object { $_.Name -eq "$job.img" -and $_.GetFromPath("skill/$id") } | Select-Object -First 1
  if ($img) { Export-Node $img.GetFromPath("skill/$id") $img "Skill/$id" } else { $fails.Add("no skill $id") }
}
foreach ($n in 'BasicEff', 'Tomb') { $img = (Get-Images 'Effect')["$n.img"]; Export-Node $img $img "Effect/$n" }
foreach ($n in $Afterimages -split ',') { $img = (Get-Images 'Character\Afterimage')["$n.img"]; Export-Node $img $img "Afterimage/$n" }
$n = ($report.Values | ForEach-Object { $_.png } | Measure-Object -Sum).Sum
$mb = [Math]::Round((($report.Values | ForEach-Object { $_.png_bytes + $_.json_bytes } | Measure-Object -Sum).Sum) / 1MB, 1)
"$($report.Count) images, $n pictures, $mb MB -> $look; failed: $($fails.Count)"
$fails | Select-Object -First 20
$report['_fails'] = @($fails)
[IO.File]::WriteAllText("$look\export.json", ($report | ConvertTo-Json -Depth 4))
