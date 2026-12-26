param(
    [switch]$Clean,
    [string]$CertificateThumbprint,
    [string]$TimestampUrl = 'http://timestamp.digicert.com'
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$Icon = Join-Path $ProjectRoot 'assets\irmak-book.ico'
$VersionFile = Join-Path $ProjectRoot 'version.json'

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Project virtual environment not found. Create it with: py -m venv .venv"
}
if (-not (Test-Path -LiteralPath $Icon)) {
    throw "App icon not found: $Icon"
}
if (-not (Test-Path -LiteralPath $VersionFile)) {
    throw "Version file not found: $VersionFile"
}

$Version = Get-Content -LiteralPath $VersionFile -Raw -Encoding utf8 | ConvertFrom-Json
$VersionParts = @()
foreach ($PartName in @('major', 'minor', 'patch')) {
    $PartValue = 0
    if (-not [int]::TryParse([string]$Version.$PartName, [ref]$PartValue) -or $PartValue -lt 0) {
        throw "Version field '$PartName' must be a non-negative integer."
    }
    $VersionParts += $PartValue
}
$AppVersion = $VersionParts -join '.'
$AppName = "IrmakApp-$AppVersion"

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
        '--name', $AppName,
        '--icon', $Icon,
        '--collect-all', 'PySide6',
        '--add-data', "$ProjectRoot\qml;qml",
        '--add-data', "$ProjectRoot\data;data",
        '--add-data', "$Icon;assets",
        '--add-data', "$VersionFile;.",
        '--distpath', (Join-Path $ProjectRoot 'dist'),
        '--workpath', (Join-Path $ProjectRoot 'build\pyinstaller'),
        '--specpath', (Join-Path $ProjectRoot 'build'),
        '--paths', $ProjectRoot,
        (Join-Path $ProjectRoot 'main.py')
    )
    if (-not $Clean) { $PyInstallerArgs = $PyInstallerArgs | Where-Object { $_ -ne '--clean' } }

    & $Python @PyInstallerArgs
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed to build $AppName.exe." }
    $Executable = Join-Path $ProjectRoot "dist\$AppName.exe"

    if ($CertificateThumbprint) {
        $SignTool = Get-Command 'signtool.exe' -ErrorAction SilentlyContinue
        if (-not $SignTool) {
            throw 'SignTool was not found. Install the Windows SDK or add signtool.exe to PATH.'
        }
        $NormalizedThumbprint = $CertificateThumbprint.Replace(' ', '').ToUpperInvariant()
        $Certificate = Get-ChildItem 'Cert:\CurrentUser\My', 'Cert:\LocalMachine\My' -ErrorAction SilentlyContinue |
            Where-Object { $_.Thumbprint -eq $NormalizedThumbprint } |
            Select-Object -First 1
        if (-not $Certificate) {
            throw 'The requested signing certificate was not found in the Windows personal certificate stores.'
        }

        & $SignTool.Source sign /fd SHA256 /tr $TimestampUrl /td SHA256 /sha1 $NormalizedThumbprint $Executable
        if ($LASTEXITCODE -ne 0) { throw 'Signing IrmakApp.exe failed.' }
        Write-Host "Signed build complete: $Executable"
    }
    else {
        Write-Warning 'This build is unsigned. Smart App Control may block it on other PCs.'
        Write-Host "Build complete: $Executable"
    }
}
finally {
    Pop-Location
}
