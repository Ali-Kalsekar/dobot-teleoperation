# Builds installer\dist\Botswain-Setup-<version>.exe: the app plus its own Python, so the other PC needs neither
# Python nor internet. Needs this folder's .venv (made by start.bat) and Inno Setup 6.
# Run:  powershell -ExecutionPolicy Bypass -File installer\build_installer.ps1
param([switch]$StageOnly)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$stage = Join-Path $PSScriptRoot "build"
$venvPy = Join-Path $root ".venv\Scripts\python.exe"
$sp = Join-Path $root ".venv\Lib\site-packages"
$base = & $venvPy -c "import sys; print(sys.base_prefix)"
$version = & $venvPy -c "import sys, tomllib; print(tomllib.load(open(sys.argv[1], 'rb'))['project']['version'])" "$root\pyproject.toml"

function Copy-Tree($from, $to, [string[]]$opts) {
    robocopy $from $to /E /NFL /NDL /NJH /NJS /NP /R:1 /W:1 @opts | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "copy failed: $from ($LASTEXITCODE)" }
}

if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
$py = "$stage\python"; $app = "$stage\app"
New-Item -ItemType Directory -Force $py, $app | Out-Null

Write-Host "Python runtime..."
Copy-Item "$base\python.exe", "$base\pythonw.exe", "$base\python3.dll", "$base\python312.dll", "$base\vcruntime140.dll", "$base\vcruntime140_1.dll" $py
Copy-Item "$base\LICENSE.txt" "$py\PYTHON_LICENSE.txt"
Copy-Tree "$base\DLLs" "$py\DLLs" @("/XF", "_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "_test*.pyd")
Copy-Tree "$base\Lib" "$py\Lib" @("/XD", "$base\Lib\site-packages", "$base\Lib\test", "$base\Lib\idlelib", "$base\Lib\tkinter", "$base\Lib\turtledemo", "$base\Lib\ensurepip", "__pycache__")
# Fixed search path: this Python ignores the registry, PYTHONPATH and any other Python on the PC.
"Lib`r`nDLLs`r`nLib\site-packages`r`n..\app" | Out-File -Encoding ascii "$py\python312._pth"

Write-Host "Packages..."
$skip = Get-ChildItem $sp | Where-Object {
    $_.Name -match '^(pip|pytest|_pytest|pytestqt|pytest_qt|ruff|pluggy|iniconfig|botswain)([-.].*)?$' -or $_.Name -like '__editable__*' }
$skipDirs = @($skip | Where-Object PSIsContainer | ForEach-Object FullName)
$skipFiles = @($skip | Where-Object { -not $_.PSIsContainer } | ForEach-Object FullName)
Copy-Tree $sp "$py\Lib\site-packages" (@("/XD", "__pycache__") + $skipDirs + @("/XF", "*.debug.pak", "*.debug.bin", "*.whl") + $skipFiles)
$qt = "$py\Lib\site-packages\PySide6"
Get-ChildItem $qt -File -Filter *.exe | Where-Object Name -ne "QtWebEngineProcess.exe" | Remove-Item
# The Visual C++ runtime next to python.exe, for PCs that never had the Microsoft redistributable installed.
Copy-Item "$qt\msvcp140*.dll", "$qt\concrt140.dll", "$qt\vcomp140.dll", "$qt\vcruntime140.dll", "$qt\vcruntime140_1.dll" $py -Force

Write-Host "App..."
Copy-Tree "$root\botswain" "$app\botswain" @("/XD", "__pycache__")
# Not this PC's own state: lab edits, taught points, the last robot picked, its private certificate.
Copy-Tree "$root\configs" "$app\configs" @("/XF", "selection.yaml", "*.local.yaml", "*.points.json")
Copy-Tree "$root\assets" "$app\assets" @("/XD", "$root\assets\certs", "$root\assets\addverb_syncro")
Copy-Item "$root\LICENSE", "$root\NOTICE", "$root\README.md", "$PSScriptRoot\botswain_launcher.py", "$PSScriptRoot\botswain.ico" $app

Write-Host "Compiling..."
# -s: no path of this PC ends up in the .pyc files; unchecked-hash: they stay valid whatever the file times are.
& "$py\python.exe" -m compileall -q -s $stage --invalidation-mode unchecked-hash $stage | Out-Null
"{0:N0} MB staged" -f ((Get-ChildItem $stage -Recurse -File | Measure-Object Length -Sum).Sum / 1MB)
if ($StageOnly) { return }

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 not found: https://jrsoftware.org/isdl.php" }
& $iscc /Q "/DAppVersion=$version" "/DStage=$stage" "$PSScriptRoot\botswain.iss"
if ($LASTEXITCODE) { throw "Inno Setup failed ($LASTEXITCODE)" }
Get-ChildItem "$PSScriptRoot\dist" | Select-Object Name, Length
