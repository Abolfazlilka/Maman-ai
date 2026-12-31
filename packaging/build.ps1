param([switch]$SkipInstaller)
$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
$version = python -c "from maman import VERSION; print(VERSION)"
if ($LASTEXITCODE) { throw 'Missing version' }
python -m unittest discover -q
if ($LASTEXITCODE) { throw 'Tests failed' }
python -m PyInstaller --clean --noconfirm --windowed --onedir --name MamanAI `
  --icon "$PWD\assets\maman.ico" --add-data "$PWD\assets;assets" --specpath build `
  --log-level WARN run.py
if ($LASTEXITCODE) { throw 'Bundle failed' }
$app = 'dist\MamanAI'
$process = Start-Process -FilePath "$app\MamanAI.exe" -ArgumentList '--smoke-test' -PassThru -Wait
if ($process.ExitCode -ne 0) { throw 'Packaged GUI smoke test failed' }
Copy-Item LICENSE,NOTICE.txt,docs\PRIVACY.md $app
$python = python -c "import sys;print(sys.base_prefix)"
Copy-Item "$python\LICENSE.txt" "$app\Python-LICENSE.txt"
foreach ($license in 'LGPL-3.0-only','GPL-3.0-only') {
  Invoke-WebRequest -UseBasicParsing "https://raw.githubusercontent.com/spdx/license-list-data/main/text/$license.txt" -OutFile "$app\$license.txt"
}
$qt = python -c "from PySide6.QtCore import qVersion;print(qVersion())"
$py = python -c "import platform;print(platform.python_version())"
"Python $py; Qt/PySide6/Shiboken6 $qt" | Set-Content "$app\versions.txt"
New-Item -ItemType File -Path "$app\portable.flag" -Force | Out-Null
$zip = "dist\MamanAI-$version-Windows-x64-portable.zip"
try {
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  if (Test-Path $zip) { Remove-Item $zip }
  [System.IO.Compression.ZipFile]::CreateFromDirectory((Resolve-Path $app).Path, (Join-Path $PWD $zip))
} finally {
  Remove-Item "$app\portable.flag"
}
if (!$SkipInstaller) {
  $compiler = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  if (!$compiler) { throw "Install Inno Setup 6 or use -SkipInstaller." }
  & $compiler /Qp "/DVersion=$version" packaging\installer.iss
  if ($LASTEXITCODE) { throw 'Installer failed' }
}
