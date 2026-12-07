$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$Python = "python"
$VenvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
    $Python = $VenvPython
}

$BuildArgs = @(
    "--noconfirm",
    "--onefile",
    "--windowed",
    "--name",
    "ComparadorVocalPRO"
)

if (Test-Path (Join-Path $PSScriptRoot "ffmpeg.exe")) {
    $BuildArgs += @("--add-binary", "ffmpeg.exe;.")
} else {
    Write-Warning "ffmpeg.exe no está en el proyecto; para analizar videos, instala FFmpeg y añádelo a PATH."
}

$BuildArgs += "main.py"
& $Python -m PyInstaller @BuildArgs

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
