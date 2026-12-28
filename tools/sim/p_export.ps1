# Measurement P (PLAN-simulator): the pictures and the geometry a drawn character needs, out of the COPY of the client's Data folder
# (tools/cwdata/load.ps1; read only). A prototype of what `tools/cwdata/export.ps1` would gain.
#   $env:DOTNET_ReadyToRun=0; pwsh -NoProfile -File tools\sim\p_export.ps1 [-Out DIR] [-What look,base,stars,skills,effects,ui] [-Ids 00030020,...]
# Writes, for every image: <Out>\client\<path>.json = its whole tree (a canvas {"$c": [w, h, "png path"], origin, map, z, delay ...}, a UOL {"$u": path},
# a vector [x, y]) and <Out>\client\png\<path>\<node path with .>.png, links followed. <Out>\export_<What>.json: counts, bytes, seconds, failures.
param([string]$Out = 'F:\dev\maple-corpus\work\simulator-plan\p', [string]$What = 'base,look,stars,skills,effects', [string]$Ids = '', [string]$Top = '')
$ErrorActionPreference = 'Stop'
(Get-Process -Id $PID).PriorityClass = 'Idle'
. "$PSScriptRoot\..\cwdata\load.ps1"
function Open-Bms($p) {
  $f = [MapleLib.WzLib.WzFile]::new($p, [MapleLib.WzLib.WzMapleVersion]::BMS); $st = $f.ParseWzFile($null)
  if ("$st" -ne 'Success') { throw "$p : $st" }; $f }
$script:files = @{}
function Get-Images([string]$dir) {                       # Data\<dir>\*_NNN.wz -> name -> image
  if (-not $script:files.ContainsKey($dir)) { $h = @{}
    foreach ($w in Get-ChildItem "$D\$dir" -Filter "$(Split-Path $dir -Leaf)_*.wz") { foreach ($i in (Open-Bms $w.FullName).WzDirectory.WzImages) { $h[$i.Name] = $i } }
    $script:files[$dir] = $h }
  $script:files[$dir] }
$fails = [Collections.Generic.List[string]]::new()
function Get-Bitmap($c, $img) {
  for ($hop = 0; $hop -lt 8; $hop++) {
    $in = $c.GetProperty('_inlink'); $o = $c.GetProperty('_outlink')
    if ($in) { $c = $img.GetFromPath($in.Value) }
    elseif ($o) { $s = $o.Value -split '/'; $k = [Array]::FindIndex($s, [Predicate[string]] { param($x) $x.EndsWith('.img') })
      $img = (Get-Images ($s[0..($k - 1)] -join '\'))[$s[$k]]; if (-not $img) { throw "no image: $($o.Value)" }
      $c = $img.GetFromPath(($s[($k + 1)..($s.Count - 1)] -join '/')) }
    else { $b = $c.GetBitmap(); if (-not $b) { throw "no bitmap, format $($c.PngProperty.Format)" }; return $b }
    if (-not $c) { throw 'broken link' } }
  throw 'link loop' }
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
      try { $b = Get-Bitmap $q $img; $f = "png/$rel/$path$n.png"; $full = "$Out\client\$($f -replace '/', '\')"
        [void][IO.Directory]::CreateDirectory((Split-Path $full)); $b.Save($full, [Drawing.Imaging.ImageFormat]::Png)
        $s['$c'] = @([int]$b.Width, [int]$b.Height, $f); $script:nPng++; $script:bytes += (Get-Item $full).Length; $b.Dispose()
      } catch { $fails.Add("$rel $path$n : $_") }
      $e[$n] = $s }
    elseif ($q.WzProperties) { $e[$n] = Read-Node $q $img "$path$n." $rel }
    else { $e[$n] = $null } }
  $e }
$report = [ordered]@{}
function Export-Node($p, $img, [string]$rel) {
  $script:nPng = 0; $script:bytes = 0; $t = [Diagnostics.Stopwatch]::StartNew()
  $e = Read-Node $p $img '' $rel
  $full = "$Out\client\$($rel -replace '/', '\').json"; [void][IO.Directory]::CreateDirectory((Split-Path $full))
  $j = $e | ConvertTo-Json -Depth 40 -Compress; [IO.File]::WriteAllText($full, $j)
  $report[$rel] = @{ png = $script:nPng; png_bytes = $script:bytes; json_bytes = $j.Length; s = [Math]::Round($t.Elapsed.TotalSeconds, 2) }
  "$rel : $($script:nPng) pictures, $([int]($script:bytes / 1024)) KB, $([Math]::Round($t.Elapsed.TotalSeconds, 1)) s" }
function Slot-Of([string]$id) {
  $k = [int]$id.Substring(0, 4); $n = [int]$id
  if ($n -lt 20000) { '' } elseif ($n -lt 30000) { 'Face' } elseif ($n -lt 1000000) { 'Hair' } elseif ($k -ge 130 -and $k -lt 180) { 'Weapon' }
  else { @{ 100 = 'Cap'; 101 = 'Accessory'; 102 = 'Accessory'; 103 = 'Accessory'; 104 = 'Coat'; 105 = 'Longcoat'; 106 = 'Pants'; 107 = 'Shoes'; 108 = 'Glove'
            109 = 'Shield'; 110 = 'Cape'; 111 = 'Ring' }[$k] } }
foreach ($w in $What -split ',') { switch ($w) {
  'base' { $h = Get-Images 'Base'; foreach ($n in 'zmap.img', 'smap.img') { $img = $h[$n]; $o = [ordered]@{}
      [void]$img.ParseImage(); foreach ($q in $img.WzProperties) { $o[$q.Name] = $(if ($q.PSObject.Properties['Value']) { "$($q.Value)" } else { '' }) }
      [void][IO.Directory]::CreateDirectory("$Out\client\Base"); $o | ConvertTo-Json -Compress | Set-Content -Encoding utf8 "$Out\client\Base\$n.json"; "$n $($o.Count)" } }
  'look' { foreach ($id in $(if ($Ids) { $Ids -split ',' } else { '00002000,00012000,00020000,00030000,01040002,01060002,01072001,01082002,01472001,01472022' -split ',' })) {
      $s = Slot-Of $id; $dir = $(if ($s) { "Character\$s" } else { 'Character' }); $img = (Get-Images $dir)["$id.img"]
      if (-not $img) { $fails.Add("no image $id"); continue }; Export-Node $img $img "$($dir -replace '\\', '/')/$id" } }
  'stars' { $img = (Get-Images 'Item\Consume')['0207.img']; foreach ($it in $img.WzProperties) { if ($it.GetFromPath('bullet')) { Export-Node $it.GetFromPath('bullet') $img "Item/stars/$($it.Name)" } } }
  'skills' { $sk = (Open-Ms "$D\Packs\Skill_00000.ms").WzDirectory.WzImages
      foreach ($x in '400/4001003', '400/4001002', '400/4001001', '410/4101001', '410/4101000', '410/4101002', '000/0001000', '000/0001001', '000/0001002') { $j, $id = $x -split '/'
        $img = $sk | ? { $_.Name -eq "$j.img" -and $_.GetFromPath("skill/$id") } | select -First 1
        if ($img) { Export-Node $img.GetFromPath("skill/$id") $img "Skill/$id" } else { $fails.Add("no skill $id") } }
      $img = $sk | ? Name -eq 'Attacktype.img'; if ($img) { Export-Node $img $img 'Skill/Attacktype' } }
  'effects' { foreach ($n in 'BasicEff.img', 'Tomb.img') { $img = (Get-Images 'Effect')[$n]; Export-Node $img $img "Effect/$($n -replace '\.img', '')" }
      $img = (Get-Images 'Character\Afterimage')['hit.img']; Export-Node $img $img 'Afterimage/hit'
      $img = (Get-Images 'Character\Afterimage')['swordOL.img']; Export-Node $img $img 'Afterimage/swordOL'
      $img = (Get-Images 'Effect')['SkillName4.img']; Export-Node $img $img 'Effect/SkillName4' }
  'slot' { foreach ($kv in (Get-Images "Character\$Ids").GetEnumerator() | sort Name) { $img = $kv.Value                                    # some nodes (-Top alert,default) of every item of a slot (-Ids Longcoat)
        foreach ($t in $Top -split ',') { $p = $img.GetFromPath($t); if ($p) { Export-Node $p $img "Slot/$Ids/$t/$($kv.Name -replace '\.img', '')" | Out-Null } }; $img.UnparseImage() } }
} }
$report['_fails'] = @($fails); $report | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 "$Out\export_$($What -replace ',', '_')$(if ($What -eq 'slot') { "_$Ids" }).json"
"failed: $($fails.Count)"; $fails | select -First 20
