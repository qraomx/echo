# Rebuild Echo.exe and the distribution package.
# Requirements (once):  py -m pip install pygame-ce pyinstaller
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

py -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name Echo --icon icon.ico --version-file version_info.txt `
    --distpath dist --workpath build --specpath . main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }

New-Item -ItemType Directory -Force -Path "dist\source" | Out-Null
Copy-Item "main.py" "dist\source\main.py" -Force
Copy-Item "README.md" "dist\README.txt" -Force

Compress-Archive -Path "dist\Echo.exe", "dist\README.txt", "dist\source" `
    -DestinationPath "dist\Echo-win64.zip" -Force

Remove-Item "Echo.spec", "build", "__pycache__" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Done:  dist\Echo.exe"
Write-Host "Zip :  dist\Echo-win64.zip"
