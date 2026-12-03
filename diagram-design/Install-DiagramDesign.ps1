﻿# diagram-design mit Workbench-Profil einrichten — Windows (PowerShell 7 oder 5.1).
# Idempotent: darf nach jedem Plugin-Update erneut laufen.
$ErrorActionPreference = 'Stop'

$hier       = Split-Path -Parent $MyInvocation.MyCommand.Path
$profileDir = Join-Path $HOME '.diagram-design\profiles'
$quelle     = Join-Path $hier 'workbench.md'

if (Get-Command claude -ErrorAction SilentlyContinue) {
    claude plugin marketplace add cathrynlavery/diagram-design 2>&1 | Out-Null
    claude plugin install diagram-design@diagram-design 2>&1 | Out-Null
} else {
    Write-Warning 'claude nicht im PATH — Plugin in Claude Code von Hand installieren:'
    Write-Warning '  /plugin marketplace add cathrynlavery/diagram-design'
    Write-Warning '  /plugin install diagram-design@diagram-design'
}

# Alle Fassungen im Cache: aktiv ist die in installed_plugins.json, ein Update legt die nächste daneben
$cache = Join-Path $HOME '.claude\plugins\cache\diagram-design\diagram-design'
$sgs = @(Get-ChildItem $cache -Directory -ErrorAction SilentlyContinue |
      Sort-Object { try { [version]$_.Name } catch { [version]'0.0' } } |
      ForEach-Object { Join-Path $_.FullName 'skills\diagram-design\references\style-guide.md' } |
      Where-Object { Test-Path $_ })
if ($sgs.Count -eq 0) { throw 'Plugin nicht gefunden — erst installieren, dann erneut ausführen.' }

New-Item -ItemType Directory -Force -Path $profileDir | Out-Null
Copy-Item $quelle (Join-Path $profileDir 'workbench.md') -Force

# Profil-Prüfer neben die Profile; findet ~/.diagram-design/profiles/workbench.md selbst
$skripte = Join-Path $HOME '.diagram-design\scripts'
New-Item -ItemType Directory -Force -Path $skripte | Out-Null
Copy-Item (Join-Path $hier 'scripts\verify-profile.py') (Join-Path $skripte 'verify-profile.py') -Force

$default = Join-Path $profileDir 'default.md'
foreach ($sg in $sgs) {
    # Werksfassung sichern, solange die installierte Vorlage noch unverändert ist
    $ersteZeile = Get-Content $sg -TotalCount 1 -Encoding UTF8
    if (-not (Test-Path $default) -and $ersteZeile -notmatch 'diagram-design-profile') {
        $heute = Get-Date -Format 'yyyy-MM-dd'
        $kopf = "<!-- diagram-design-profile`nname: Default`nslug: default`nsource-url: none`ncreated: $heute`nupdated: $heute`nnotes: Pristine shipped style guide`n-->`n"
        $utf8 = New-Object System.Text.UTF8Encoding($false)
        [IO.File]::WriteAllText($default, $kopf + [IO.File]::ReadAllText($sg, $utf8), $utf8)
    }
    Copy-Item $quelle $sg -Force
    if ((Get-FileHash $quelle).Hash -eq (Get-FileHash $sg).Hash) {
        Write-Host "diagram-design: Profil workbench aktiv ($sg)"
    }
}
