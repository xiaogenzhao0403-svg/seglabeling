[CmdletBinding()]
param(
    [string]$PythonExe = "G:\zxg\bigscale\bigscale\Scripts\python.exe",
    [switch]$SkipTests,
    [switch]$DebugBuild
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = [System.IO.Path]::GetFullPath($PSScriptRoot)
$BuildDir = Join-Path $ProjectRoot "build"
$DistDir = Join-Path $ProjectRoot "dist"
$ReleaseRoot = Join-Path $ProjectRoot "release"
$SpecPath = Join-Path $ProjectRoot "MaskCorrectionTool.spec"

function Assert-ProjectChildPath {
    param([Parameter(Mandatory = $true)][string]$Path)

    $root = $ProjectRoot.TrimEnd("\")
    $target = [System.IO.Path]::GetFullPath($Path).TrimEnd("\")
    $prefix = $root + "\"
    if (
        $target -eq $root -or
        -not $target.StartsWith(
            $prefix,
            [System.StringComparison]::OrdinalIgnoreCase
        )
    ) {
        throw "Refusing to operate outside the project root: $target"
    }
    return $target
}

function Remove-ProjectChildDirectory {
    param([Parameter(Mandatory = $true)][string]$Path)

    $target = Assert-ProjectChildPath -Path $Path
    if (Test-Path -LiteralPath $target -PathType Container) {
        Write-Host "Cleaning directory: $target"
        Remove-Item -LiteralPath $target -Recurse -Force
    }
}

function Remove-ProjectChildFile {
    param([Parameter(Mandatory = $true)][string]$Path)

    $target = Assert-ProjectChildPath -Path $Path
    if (Test-Path -LiteralPath $target -PathType Leaf) {
        Write-Host "Cleaning file: $target"
        Remove-Item -LiteralPath $target -Force
    }
}

Write-Host "[1/9] Checking the configured Python environment"
if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    throw "Python was not found: $PythonExe"
}
Set-Location -LiteralPath $ProjectRoot
& $PythonExe -c "import platform, sys; print(sys.executable); print(platform.python_version(), platform.machine())"
if ($LASTEXITCODE -ne 0) {
    throw "The configured Python executable failed."
}

Write-Host "[2/9] Checking build dependencies (no packages are downloaded)"
& $PythonExe -c "import PyInstaller, PySide6, cv2, numpy; print('PyInstaller', PyInstaller.__version__); print('PySide6', PySide6.__version__); print('OpenCV', cv2.__version__); print('NumPy', numpy.__version__)"
if ($LASTEXITCODE -ne 0) {
    $RequirementsPath = Join-Path $ProjectRoot "requirements-build.txt"
    $InstallCommand = '"' + $PythonExe + '" -m pip install -r "' +
        $RequirementsPath + '"'
    throw "Build dependencies are missing. Run in CMD: $InstallCommand"
}

Write-Host "[3/9] Reading the application version"
$Version = (& $PythonExe -c "from version import APP_VERSION; print(APP_VERSION)").Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($Version)) {
    throw "Unable to read APP_VERSION from version.py."
}
$ReleaseName = "MaskCorrectionTool-v$Version-Windows-x64"
$ReleaseDir = Join-Path $ReleaseRoot $ReleaseName
$ZipPath = Join-Path $ReleaseRoot "$ReleaseName.zip"

Write-Host "[4/9] Compiling source files"
$CompileTargets = @(
    "main.py",
    "version.py",
    "config.py",
    "app",
    "core",
    "utils",
    "tests"
)
& $PythonExe -m compileall -q $CompileTargets
if ($LASTEXITCODE -ne 0) {
    throw "Source compilation failed."
}

if (-not $SkipTests) {
    Write-Host "[5/9] Running automated tests"
    $PreviousQtPlatform = $env:QT_QPA_PLATFORM
    $env:QT_QPA_PLATFORM = "offscreen"
    try {
        & $PythonExe -m unittest discover -s tests -v
        if ($LASTEXITCODE -ne 0) {
            throw "Automated tests failed."
        }
    }
    finally {
        if ($null -eq $PreviousQtPlatform) {
            Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
        }
        else {
            $env:QT_QPA_PLATFORM = $PreviousQtPlatform
        }
    }
}
else {
    Write-Host "[5/9] Automated tests skipped by parameter"
}

Write-Host "[6/9] Safely cleaning project build directories"
Remove-ProjectChildDirectory -Path $BuildDir
Remove-ProjectChildDirectory -Path $DistDir
if (-not $DebugBuild) {
    Remove-ProjectChildDirectory -Path $ReleaseDir
    Remove-ProjectChildFile -Path $ZipPath
}

Write-Host "[7/9] Building PyInstaller onedir application"
$PreviousDebugFlag = $env:MASK_CORRECTION_DEBUG
if ($DebugBuild) {
    $env:MASK_CORRECTION_DEBUG = "1"
}
else {
    Remove-Item Env:MASK_CORRECTION_DEBUG -ErrorAction SilentlyContinue
}
try {
    & $PythonExe -m PyInstaller --noconfirm --clean $SpecPath
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed."
    }
}
finally {
    if ($null -eq $PreviousDebugFlag) {
        Remove-Item Env:MASK_CORRECTION_DEBUG -ErrorAction SilentlyContinue
    }
    else {
        $env:MASK_CORRECTION_DEBUG = $PreviousDebugFlag
    }
}

$TargetName = if ($DebugBuild) {
    "MaskCorrectionTool_Debug"
}
else {
    "MaskCorrectionTool"
}
$DistAppDir = Join-Path $DistDir $TargetName
$ExePath = Join-Path $DistAppDir "$TargetName.exe"
if (-not (Test-Path -LiteralPath $ExePath -PathType Leaf)) {
    throw "Expected EXE was not generated: $ExePath"
}

if ($DebugBuild) {
    Write-Host "[8/9] Debug console build generated"
    Write-Host "Debug EXE: $ExePath"
    Write-Host "[9/9] Debug build complete; no release ZIP was created"
    exit 0
}

Write-Host "[8/9] Creating the production release directory"
New-Item -ItemType Directory -Path $ReleaseDir -Force | Out-Null
Get-ChildItem -LiteralPath $DistAppDir -Force |
    Copy-Item -Destination $ReleaseDir -Recurse -Force
foreach ($DocumentName in @(
    "README-使用说明.txt",
    "LICENSE.txt",
    "VERSION.txt"
)) {
    $DocumentPath = Join-Path $ProjectRoot $DocumentName
    if (-not (Test-Path -LiteralPath $DocumentPath -PathType Leaf)) {
        throw "Required release document is missing: $DocumentPath"
    }
    Copy-Item -LiteralPath $DocumentPath -Destination $ReleaseDir -Force
}

Write-Host "[9/9] Creating the portable ZIP and SHA-256"
New-Item -ItemType Directory -Path $ReleaseRoot -Force | Out-Null
$ZipCreated = $false
for ($ZipAttempt = 1; $ZipAttempt -le 3; $ZipAttempt++) {
    try {
        Compress-Archive `
            -LiteralPath $ReleaseDir `
            -DestinationPath $ZipPath `
            -CompressionLevel Optimal
        $ZipCreated = $true
        break
    }
    catch {
        if ($ZipAttempt -ge 3) {
            throw
        }
        Write-Host "ZIP attempt $ZipAttempt failed; retrying in 8 seconds."
        Remove-ProjectChildFile -Path $ZipPath
        Start-Sleep -Seconds 8
    }
}
if (-not $ZipCreated -or -not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) {
    throw "ZIP creation failed: $ZipPath"
}
$Hash = Get-FileHash -LiteralPath $ZipPath -Algorithm SHA256

Write-Host ""
Write-Host "Build completed."
Write-Host "EXE: $ExePath"
Write-Host "Release directory: $ReleaseDir"
Write-Host "ZIP: $ZipPath"
Write-Host "SHA-256: $($Hash.Hash)"

