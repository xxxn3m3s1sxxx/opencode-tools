# OpenCode Tools — Combined installer (PowerShell)
#
# Installs all OpenCode tools (20 plugins + engines) in one command.
# Auto-detects OpenCode config dir, project root, and Python.
#
# Usage:
#   .\install.ps1
#   .\install.ps1 -Project C:\project
#   .\install.ps1 -Project . -Offline

param(
    [string]$Project = "",
    [switch]$Offline = $false,
    [switch]$Uninstall = $false
)

$RepoBase = "https://raw.githubusercontent.com/xxxn3m3s1sxxx/opencode-tools/main"
$ErrorActionPreference = "Stop"
$Tools = @("hashline", "impact", "verify", "trace", "rename", "graph", "changelog", "search", "lint", "refactor", "health", "snapshot", "todo", "tags", "check", "audit", "fmt", "churn", "report", "ghost")
$AllFiles = @("utils.ts") + ($Tools | ForEach-Object {
    $tsfile = if ($_ -eq "trace") { "calltrace" } else { $_ }
    "$tsfile.ts", "$_.py"
})

function Write-Step($msg) { Write-Host "  $msg" -ForegroundColor Green }
function Write-Skip($msg) { Write-Host "  $msg" -ForegroundColor Yellow }
function Write-Err($msg) { Write-Host "  $msg" -ForegroundColor Red }

# --- Detect OpenCode config dir ---
$OpencodeDir = if (Test-Path "$env:XDG_CONFIG_HOME\opencode") {
    "$env:XDG_CONFIG_HOME\opencode"
} elseif (Test-Path "$env:HOME\.config\opencode") {
    "$env:HOME\.config\opencode"
} elseif (Test-Path "$env:USERPROFILE\.config\opencode") {
    "$env:USERPROFILE\.config\opencode"
} else {
    "$env:USERPROFILE\.config\opencode"
}

# --- Detect project root ---
if (-not $Project) {
    $Project = & git rev-parse --show-toplevel 2>$null
    if (-not $Project) { $Project = (Get-Location).Path }
}
$Project = (Resolve-Path $Project -ErrorAction SilentlyContinue).Path
if (-not $Project) { $Project = (Get-Location).Path }

# --- Detect script source dir ---
$ScriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { "" }

Write-Host "`n  +------------------------------------------+"
Write-Host "  |  OpenCode Tools Installer                |"
Write-Host "  |  20 plugins + engines                    |"
Write-Host "  +------------------------------------------+`n"
Write-Host "  Config: $OpencodeDir"
Write-Host "  Project: $Project`n"

# --- Helper ---
function Install-File($src, $dest, $name) {
    if ($ScriptDir -and (Test-Path "$ScriptDir\$src")) {
        Copy-Item -LiteralPath "$ScriptDir\$src" -Destination $dest -Force
        Write-Step "$name -> $dest (local)"
        return $true
    }
    if (-not $Offline) {
        $tmp = "$dest.tmp"
        try {
            $url = "$RepoBase/$src" -replace '\\', '/'
            if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
            Invoke-WebRequest -Uri $url -OutFile $tmp -UseBasicParsing -ErrorAction Stop
            if (-not (Test-Path -LiteralPath $tmp) -or (Get-Item -LiteralPath $tmp).Length -le 0) { throw "empty download" }
            Move-Item -LiteralPath $tmp -Destination $dest -Force
            Write-Step "$name -> $dest (downloaded)"
            return $true
        } catch {
            if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
            Write-Err "Download failed: $_"
        }
    }
    Write-Err "SKIP $src (not found)"
    return $false
}

# --- Uninstall ---
if ($Uninstall) {
    Write-Host "  Uninstalling...`n"
    $GlobalDir = "$OpencodeDir\plugins"
    if (Test-Path -LiteralPath $GlobalDir) {
        $ownGlobal = @("utils.ts", "common.py")
        foreach ($tool in $Tools) {
            $tsfile = if ($tool -eq "trace") { "calltrace" } else { $tool }
            $ownGlobal += "$tsfile.ts"
            $pyfile = $tsfile
            $ownGlobal += "$pyfile.py"
        }
        foreach ($name in $ownGlobal | Select-Object -Unique) {
            $p = Join-Path $GlobalDir $name
            if (Test-Path -LiteralPath $p) {
                Remove-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue
            }
        }
        $remaining = @(Get-ChildItem -LiteralPath $GlobalDir -Force -ErrorAction SilentlyContinue)
        if ($remaining.Count -eq 0) {
            Remove-Item -LiteralPath $GlobalDir -Force -ErrorAction SilentlyContinue
        }
    }

    $ProjectPluginDir = Join-Path $Project ".opencode\plugins"
    if (Test-Path -LiteralPath $ProjectPluginDir) {
        $ownProject = @("utils.ts", "common.py")
        foreach ($tool in $Tools) {
            $tsfile = if ($tool -eq "trace") { "calltrace" } else { $tool }
            $ownProject += "$tsfile.ts"
        }
        foreach ($name in $ownProject | Select-Object -Unique) {
            $p = Join-Path $ProjectPluginDir $name
            if (Test-Path -LiteralPath $p) {
                Remove-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue
            }
        }
        $remaining = @(Get-ChildItem -LiteralPath $ProjectPluginDir -Force -ErrorAction SilentlyContinue)
        if ($remaining.Count -eq 0) {
            Remove-Item -LiteralPath $ProjectPluginDir -Force -ErrorAction SilentlyContinue
        }
    }

    Write-Host "  Uninstall complete.`n"
    return
}

# --- Install plugins ---
$PluginDir = "$OpencodeDir\plugins"
if (-not (Test-Path $PluginDir)) { New-Item -ItemType Directory -Path $PluginDir -Force | Out-Null }

# utils.ts (shared)
Write-Host "  [utils] plugin..."
Install-File "plugins/utils.ts" "$PluginDir\utils.ts" "utils.ts"

# common.py (shared dependency)
Write-Host "  [common] plugin..."
Install-File "src/common.py" "$PluginDir\common.py" "common.py"

foreach ($tool in $Tools) {
    $tsfile = if ($tool -eq "trace") { "calltrace" } else { $tool }
    Install-File "plugins/$tsfile.ts" "$PluginDir\$tsfile.ts" "$tsfile.ts"
}

# --- Install to .opencode/plugins (project-local, auto-discovered) ---
$LocalPluginDir = "$Project\.opencode\plugins"
if (-not (Test-Path $LocalPluginDir)) { New-Item -ItemType Directory -Path $LocalPluginDir -Force | Out-Null }
Install-File "plugins/utils.ts" "$LocalPluginDir\utils.ts" "utils.ts (.opencode)"
foreach ($tool in $Tools) {
    $tsfile = if ($tool -eq "trace") { "calltrace" } else { $tool }
    $LocalTs = "$LocalPluginDir\$tsfile.ts"
    Install-File "plugins/$tsfile.ts" "$LocalTs" "$tsfile.ts (.opencode)"
}

# --- Install .py to plugin dir ---
foreach ($tool in $Tools) {
    $pyfile = if ($tool -eq "trace") { "calltrace" } else { $tool }
    $PluginPy = "$PluginDir\$pyfile.py"
    Install-File "src/$pyfile.py" "$PluginPy" "$pyfile.py (plugin)"
}

# --- Install engines (project root) ---
foreach ($tool in $Tools) {
    $pyfile = if ($tool -eq "trace") { "calltrace" } else { $tool }
    $EngineDest = "$Project\$pyfile.py"
    if (Test-Path $EngineDest) {
        Write-Skip "  [$tool] engine -> $EngineDest (exists)"
    } else {
        Write-Host "  [$tool] engine (as $pyfile.py)..."
        Install-File "src/$pyfile.py" "$EngineDest" "$pyfile.py"
        if (-not (Test-Path $EngineDest)) {
            Write-Err "  [$tool] engine INSTALL FAILED"
        }
    }
}

# --- Verify ---
Write-Host ""
foreach ($tool in $Tools) {
    $pyfile = if ($tool -eq "trace") { "calltrace" } else { $tool }
    $Engine = "$PluginDir\$pyfile.py"
    if (Test-Path $Engine) {
        try {
            $v = (& python $Engine --version 2>&1) -join ' '
            if ($LASTEXITCODE -eq 0) { Write-Step "$($tool): $v" }
            else { Write-Skip "$($tool): verify failed" }
        } catch { Write-Skip "$($tool): python not found" }
    }
}

# --- Done ---
Write-Host "`n  Tools installed! Restart OpenCode to activate.`n"
if (Test-Path "$PSScriptRoot\pyproject.toml") {
    Write-Host "  Optional: pip install -e `"$PSScriptRoot`""
    Write-Host "  (makes graph, lint, impact, ... available system-wide)`n"
}
Write-Host "  Installed: $($Tools -join ', ')`n"
Write-Host "  Test:"
foreach ($tool in $Tools) {
    $pyfile = if ($tool -eq "trace") { "calltrace" } else { $tool }
    Write-Host "    python $PluginDir\$pyfile.py --version"
}
Write-Host ""
