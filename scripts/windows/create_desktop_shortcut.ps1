# Put a "Job Taylor" shortcut on your desktop that starts the app.
# Run once from PowerShell:   powershell -ExecutionPolicy Bypass -File scripts\windows\create_desktop_shortcut.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$target = Join-Path $root "Launch Job Taylor.bat"
$icon = Join-Path $root "docs\job-taylor\icons\job-taylor.ico"
if (-not (Test-Path $target)) { throw "Can't find $target" }

$desktop = [Environment]::GetFolderPath("Desktop")
$link = Join-Path $desktop "Job Taylor.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
$shortcut.TargetPath = $target
$shortcut.WorkingDirectory = $root
$shortcut.Description = "Start Job Taylor in your browser"
$shortcut.WindowStyle = 7  # start the console minimized; the app opens in the browser
if (Test-Path $icon) { $shortcut.IconLocation = "$icon,0" }
$shortcut.Save()
Write-Host "Created $link"

# The app used to be called Resume Taylor; replace that shortcut rather than keep two.
$old = Join-Path $desktop "Resume Taylor.lnk"
if (Test-Path $old) { Remove-Item $old -Force; Write-Host "Removed the old $old" }
