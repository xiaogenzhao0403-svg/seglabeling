[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ExePath,
    [Parameter(Mandatory = $true)][string]$ImagesDir,
    [Parameter(Mandatory = $true)][string]$MasksDir,
    [Parameter(Mandatory = $true)][string]$OutputDir,
    [Parameter(Mandatory = $true)][string]$ProfileRoot
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ExePath = [IO.Path]::GetFullPath($ExePath)
$ImagesDir = [IO.Path]::GetFullPath($ImagesDir)
$MasksDir = [IO.Path]::GetFullPath($MasksDir)
$OutputDir = [IO.Path]::GetFullPath($OutputDir)
$ProfileRoot = [IO.Path]::GetFullPath($ProfileRoot)
foreach ($requiredPath in @($ExePath, $ImagesDir, $MasksDir)) {
    if (-not (Test-Path -LiteralPath $requiredPath)) {
        throw "Required QA path does not exist: $requiredPath"
    }
}
New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
New-Item -ItemType Directory -Path $ProfileRoot -Force | Out-Null

$supportedExtensions = @(".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")
$expectedImageCount = @(
    Get-ChildItem -LiteralPath $ImagesDir -File |
        Where-Object { $supportedExtensions -contains $_.Extension.ToLowerInvariant() }
).Count
if ($expectedImageCount -lt 1) {
    throw "No supported sample images were found."
}

Add-Type -AssemblyName UIAutomationClient
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class NativeFolderDialog
{
    [DllImport("user32.dll")]
    public static extern IntPtr SendMessage(
        IntPtr hWnd, uint message, IntPtr wParam, IntPtr lParam
    );
}
"@

function Get-Condition {
    param(
        [Parameter(Mandatory = $true)]$Property,
        [Parameter(Mandatory = $true)]$Value
    )
    return New-Object System.Windows.Automation.PropertyCondition(
        $Property,
        $Value
    )
}

function Get-NamedButton {
    param(
        [Parameter(Mandatory = $true)]
        [System.Windows.Automation.AutomationElement]$Window,
        [Parameter(Mandatory = $true)][string]$Name
    )
    $condition = New-Object System.Windows.Automation.AndCondition(
        (Get-Condition `
            -Property ([System.Windows.Automation.AutomationElement]::NameProperty) `
            -Value $Name),
        (Get-Condition `
            -Property ([System.Windows.Automation.AutomationElement]::ControlTypeProperty) `
            -Value ([System.Windows.Automation.ControlType]::Button))
    )
    return $Window.FindFirst(
        [System.Windows.Automation.TreeScope]::Descendants,
        $condition
    )
}

function Invoke-NamedButton {
    param(
        [Parameter(Mandatory = $true)]
        [System.Windows.Automation.AutomationElement]$Window,
        [Parameter(Mandatory = $true)][string]$Name
    )
    $button = Get-NamedButton -Window $Window -Name $Name
    if ($null -eq $button) {
        throw "Button was not found: $Name"
    }
    $pattern = [System.Windows.Automation.InvokePattern](
        $button.GetCurrentPattern(
            [System.Windows.Automation.InvokePattern]::Pattern
        )
    )
    $pattern.Invoke()
}

function Select-Folder {
    param(
        [Parameter(Mandatory = $true)]
        [System.Windows.Automation.AutomationElement]$Window,
        [Parameter(Mandatory = $true)][int]$ButtonIndex,
        [Parameter(Mandatory = $true)][int]$ProcessId,
        [Parameter(Mandatory = $true)][string]$FolderPath
    )
    $condition = New-Object System.Windows.Automation.AndCondition(
        (Get-Condition `
            -Property ([System.Windows.Automation.AutomationElement]::NameProperty) `
            -Value "选择"),
        (Get-Condition `
            -Property ([System.Windows.Automation.AutomationElement]::ControlTypeProperty) `
            -Value ([System.Windows.Automation.ControlType]::Button))
    )
    $buttons = $Window.FindAll(
        [System.Windows.Automation.TreeScope]::Descendants,
        $condition
    )
    if ($buttons.Count -le $ButtonIndex) {
        throw "Folder browse button $ButtonIndex was not found."
    }
    $invoke = [System.Windows.Automation.InvokePattern](
        $buttons.Item($ButtonIndex).GetCurrentPattern(
            [System.Windows.Automation.InvokePattern]::Pattern
        )
    )
    $invoke.Invoke()
    Start-Sleep -Milliseconds 1000

    Set-Clipboard -Value $FolderPath
    $shell = New-Object -ComObject WScript.Shell
    $null = $shell.AppActivate($ProcessId)
    Start-Sleep -Milliseconds 250
    $shell.SendKeys("^l")
    Start-Sleep -Milliseconds 250
    $shell.SendKeys("^v")
    Start-Sleep -Milliseconds 250
    $shell.SendKeys("{ENTER}")
    Start-Sleep -Milliseconds 2000

    $confirmCondition = Get-Condition `
        -Property ([System.Windows.Automation.AutomationElement]::AutomationIdProperty) `
        -Value "1"
    $confirmButton = $Window.FindFirst(
        [System.Windows.Automation.TreeScope]::Descendants,
        $confirmCondition
    )
    if ($null -eq $confirmButton) {
        throw "The native Select Folder button was not found."
    }
    $handle = [IntPtr]$confirmButton.Current.NativeWindowHandle
    if ($handle -eq [IntPtr]::Zero) {
        throw "The native Select Folder button handle was unavailable."
    }
    $null = [NativeFolderDialog]::SendMessage(
        $handle,
        0x00F5,
        [IntPtr]::Zero,
        [IntPtr]::Zero
    )
    Start-Sleep -Milliseconds 750
}

$previousPath = $env:PATH
$previousLocalAppData = $env:LOCALAPPDATA
$previousClipboard = Get-Clipboard -Raw -ErrorAction SilentlyContinue
$env:PATH = "C:\Windows\System32;C:\Windows"
$env:LOCALAPPDATA = $ProfileRoot
$process = $null

try {
    $process = Start-Process `
        -FilePath $ExePath `
        -WorkingDirectory ([IO.Path]::GetDirectoryName($ExePath)) `
        -PassThru

    $processCondition = Get-Condition `
        -Property ([System.Windows.Automation.AutomationElement]::ProcessIdProperty) `
        -Value $process.Id
    $window = $null
    for ($attempt = 0; $attempt -lt 20 -and $null -eq $window; $attempt++) {
        Start-Sleep -Milliseconds 500
        $windows = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
            [System.Windows.Automation.TreeScope]::Children,
            $processCondition
        )
        if ($windows.Count -gt 0) {
            $window = $windows.Item($windows.Count - 1)
        }
    }
    if ($null -eq $window) {
        throw "The packaged main window was not found."
    }

    Select-Folder `
        -Window $window -ButtonIndex 0 -ProcessId $process.Id `
        -FolderPath $ImagesDir
    Select-Folder `
        -Window $window -ButtonIndex 1 -ProcessId $process.Id `
        -FolderPath $MasksDir
    Select-Folder `
        -Window $window -ButtonIndex 2 -ProcessId $process.Id `
        -FolderPath $OutputDir

    $editCondition = Get-Condition `
        -Property ([System.Windows.Automation.AutomationElement]::ControlTypeProperty) `
        -Value ([System.Windows.Automation.ControlType]::Edit)
    $edits = $window.FindAll(
        [System.Windows.Automation.TreeScope]::Descendants,
        $editCondition
    )
    $expectedPaths = @($ImagesDir, $MasksDir, $OutputDir)
    for ($index = 0; $index -lt $expectedPaths.Count; $index++) {
        $pattern = [System.Windows.Automation.ValuePattern](
            $edits.Item($index).GetCurrentPattern(
                [System.Windows.Automation.ValuePattern]::Pattern
            )
        )
        $actual = $pattern.Current.Value.Replace("\", "/")
        $expected = $expectedPaths[$index].Replace("\", "/")
        if ($actual -ne $expected) {
            throw "Folder path $index was not returned to the application."
        }
    }

    Invoke-NamedButton -Window $window -Name "加载标注任务"
    $loaded = $false
    for ($attempt = 0; $attempt -lt 20 -and -not $loaded; $attempt++) {
        Start-Sleep -Milliseconds 500
        $elements = $window.FindAll(
            [System.Windows.Automation.TreeScope]::Descendants,
            [System.Windows.Automation.Condition]::TrueCondition
        )
        for ($index = 0; $index -lt $elements.Count; $index++) {
            if ($elements.Item($index).Current.Name -eq "1 / $expectedImageCount") {
                $loaded = $true
                break
            }
        }
    }
    if (-not $loaded) {
        throw "The sample project did not reach the expected loaded state."
    }

    $comboCondition = Get-Condition `
        -Property ([System.Windows.Automation.AutomationElement]::ControlTypeProperty) `
        -Value ([System.Windows.Automation.ControlType]::ComboBox)
    $combos = $window.FindAll(
        [System.Windows.Automation.TreeScope]::Descendants,
        $comboCondition
    )
    $themeCombo = $null
    for ($index = 0; $index -lt $combos.Count; $index++) {
        if ($combos.Item($index).Current.AutomationId.EndsWith("themeSelector")) {
            $themeCombo = $combos.Item($index)
            break
        }
    }
    if ($null -eq $themeCombo) {
        throw "The packaged theme selector was not found."
    }
    $expandPattern = [System.Windows.Automation.ExpandCollapsePattern](
        $themeCombo.GetCurrentPattern(
            [System.Windows.Automation.ExpandCollapsePattern]::Pattern
        )
    )
    $expandPattern.Expand()
    Start-Sleep -Milliseconds 500
    $processElements = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
        [System.Windows.Automation.TreeScope]::Descendants,
        $processCondition
    )
    $expectedThemes = @(
        "深色·海蓝", "深色·翡翠", "深色·星云紫", "深色·石墨橙",
        "浅色·云蓝", "浅色·湖青", "浅色·青柠", "浅色·暖橙",
        "浅色·樱粉", "浅色·柔紫"
    )
    $foundThemes = @(
        for ($index = 0; $index -lt $processElements.Count; $index++) {
            $name = $processElements.Item($index).Current.Name
            if ($expectedThemes -contains $name) {
                $name
            }
        }
    ) | Sort-Object -Unique
    $expandPattern.Collapse()
    if ($foundThemes.Count -ne $expectedThemes.Count) {
        throw "Expected 10 themes, found $($foundThemes.Count)."
    }

    Invoke-NamedButton -Window $window -Name "保存当前掩码 (Ctrl+S)"
    $savedFiles = @()
    for ($attempt = 0; $attempt -lt 20 -and $savedFiles.Count -lt 1; $attempt++) {
        Start-Sleep -Milliseconds 500
        $savedFiles = @(
            Get-ChildItem -LiteralPath $OutputDir -Filter "*.png" -File
        )
    }
    if ($savedFiles.Count -lt 1) {
        throw "The packaged application did not save a sample mask."
    }

    Write-Output "packaged_sample_ui=OK"
    Write-Output "sample_images=$expectedImageCount"
    Write-Output "theme_items=$($foundThemes.Count)"
    Write-Output "saved_output=$($savedFiles[0].FullName)"
}
finally {
    if ($null -ne $process -and -not $process.HasExited) {
        $null = $process.CloseMainWindow()
        if (-not $process.WaitForExit(3000)) {
            Stop-Process -Id $process.Id -Force
        }
    }
    $env:PATH = $previousPath
    if ($null -eq $previousLocalAppData) {
        Remove-Item Env:LOCALAPPDATA -ErrorAction SilentlyContinue
    }
    else {
        $env:LOCALAPPDATA = $previousLocalAppData
    }
    if ($null -ne $previousClipboard) {
        Set-Clipboard -Value $previousClipboard
    }
}

