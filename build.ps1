# Build a portable Windows package: .\build.ps1
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

if (-not (Test-Path '.venv')) { py -3.12 -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller

# Bundle FFmpeg so end users do not need to install it.
if (-not (Test-Path 'tools\ffmpeg.exe')) {
    New-Item -ItemType Directory -Force tools | Out-Null
    $zip = Join-Path $env:TEMP 'ffmpeg-release-essentials.zip'
    Invoke-WebRequest 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile $zip
    Expand-Archive $zip -DestinationPath (Join-Path $env:TEMP 'ffmpeg-extract') -Force
    $bin = Get-ChildItem (Join-Path $env:TEMP 'ffmpeg-extract') -Recurse -Filter ffmpeg.exe | Select-Object -First 1
    Copy-Item (Join-Path $bin.DirectoryName 'ffmpeg.exe') tools\
    Copy-Item (Join-Path $bin.DirectoryName 'ffprobe.exe') tools\
}

& .\.venv\Scripts\python.exe -m PyInstaller shiguang.spec --noconfirm
Compress-Archive -Path 'dist\ShiguangMedia\*' -DestinationPath 'dist\ShiguangMedia-windows.zip' -Force
Write-Host 'Done: dist\ShiguangMedia-windows.zip'
