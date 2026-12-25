param(
    [switch]$Clean
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$Icon = Join-Path $ProjectRoot 'assets\irmak-book.ico'

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Project virtual environment not found. Create it with: py -m venv .venv"
}
if (-not (Test-Path -LiteralPath $Icon)) {
    throw "App icon not found: $Icon"
}

Push-Location $ProjectRoot
try {
    & $Python -m pip install -r requirements.txt pyinstaller
    if ($LASTEXITCODE -ne 0) { throw 'Installing the app and build dependencies failed.' }

    $PyInstallerArgs = @(
        '-m', 'PyInstaller',
        '--noconfirm',
        '--clean',
        '--onefile',
        '--windowed',
        '--name', 'IrmakApp',
        '--icon', $Icon,
        '--collect-all', 'PySide6',
        '--add-data', "$ProjectRoot\qml;qml",
        '--add-data', "$ProjectRoot\data;data",
        '--add-data', "$Icon;assets",
        '--distpath', (Join-Path $ProjectRoot 'dist'),
        '--workpath', (Join-Path $ProjectRoot 'build\pyinstaller'),
        '--specpath', (Join-Path $ProjectRoot 'build'),
        '--paths', $ProjectRoot,
        (Join-Path $ProjectRoot 'main.py')
    )
    if (-not $Clean) { $PyInstallerArgs = $PyInstallerArgs | Where-Object { $_ -ne '--clean' } }

    & $Python @PyInstallerArgs
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed to build IrmakApp.exe.' }
    Write-Host "Build complete: $(Join-Path $ProjectRoot 'dist\IrmakApp.exe')"
}
finally {
    Pop-Location
}
