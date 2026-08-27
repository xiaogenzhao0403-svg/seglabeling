param(
    [string]$ExePath,
    [string]$ProfileRoot,
    [string]$OutputDir,
    [int]$WaitSeconds = 5,
    [switch]$QtPluginDebug
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ExePath = [System.IO.Path]::GetFullPath($ExePath)
$ProfileRoot = [System.IO.Path]::GetFullPath($ProfileRoot)
$OutputDir = [System.IO.Path]::GetFullPath($OutputDir)
if (-not (Test-Path -LiteralPath $ExePath -PathType Leaf)) {
    throw "EXE was not found: $ExePath"
}

New-Item -ItemType Directory -Path $ProfileRoot -Force | Out-Null
New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
$StdoutPath = Join-Path $OutputDir "stdout.log"
$StderrPath = Join-Path $OutputDir "stderr.log"
$WorkingDirectory = [System.IO.Path]::GetDirectoryName($ExePath)

$PreviousLocalAppData = $env:LOCALAPPDATA
$PreviousQtDebug = $env:QT_DEBUG_PLUGINS
$env:LOCALAPPDATA = $ProfileRoot
if ($QtPluginDebug) {
    $env:QT_DEBUG_PLUGINS = "1"
}
else {
    Remove-Item Env:QT_DEBUG_PLUGINS -ErrorAction SilentlyContinue
}

$process = $null
try {
    $process = Start-Process `
        -FilePath $ExePath `
        -WorkingDirectory $WorkingDirectory `
        -RedirectStandardOutput $StdoutPath `
        -RedirectStandardError $StderrPath `
        -WindowStyle Hidden `
        -PassThru
    Start-Sleep -Seconds $WaitSeconds
    $process.Refresh()
    if ($process.HasExited) {
        throw "Application exited during startup with code $($process.ExitCode)."
    }
}
finally {
    if ($null -ne $process -and -not $process.HasExited) {
        Stop-Process -Id $process.Id -Force
        $process.WaitForExit()
    }
    if ($null -eq $PreviousLocalAppData) {
        Remove-Item Env:LOCALAPPDATA -ErrorAction SilentlyContinue
    }
    else {
        $env:LOCALAPPDATA = $PreviousLocalAppData
    }
    if ($null -eq $PreviousQtDebug) {
        Remove-Item Env:QT_DEBUG_PLUGINS -ErrorAction SilentlyContinue
    }
    else {
        $env:QT_DEBUG_PLUGINS = $PreviousQtDebug
    }
}

$AppLog = Join-Path $ProfileRoot "MaskCorrectionTool\logs\app.log"
if (-not (Test-Path -LiteralPath $AppLog -PathType Leaf)) {
    throw "Application log was not created: $AppLog"
}
$LogText = Get-Content -LiteralPath $AppLog -Raw -Encoding UTF8
if (-not $LogText.Contains("app.main_window")) {
    throw "Application log does not contain the main-window startup record."
}

Write-Host "packaged_startup=OK"
Write-Host "exe=$ExePath"
Write-Host "profile=$ProfileRoot"
Write-Host "app_log=$AppLog"
Write-Host "stdout=$StdoutPath"
Write-Host "stderr=$StderrPath"



