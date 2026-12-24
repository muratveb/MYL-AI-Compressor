[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Identity,

    [Parameter(Mandatory = $true)]
    [string]$Publisher,

    [Parameter(Mandatory = $true)]
    [string]$PublisherDisplayName,

    [string]$DisplayName = "MYL AI Compressor",
    [string]$Version = "",
    [string]$MakeAppx = "",
    [string]$Output = "dist\MYL-AI-Compressor.msix",
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Push-Location $RepoRoot
try {
    $VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $VenvPython)) {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            & py -3.14 -m venv ".venv"
            if ($LASTEXITCODE -ne 0) {
                & python -m venv ".venv"
            }
        } else {
            & python -m venv ".venv"
        }
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $VenvPython)) {
            throw "Failed to create Python virtual environment at .venv."
        }
    }

    & $VenvPython -m pip install -r requirements-build.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    if (-not $SkipTests) {
        & $VenvPython -m unittest discover -s tests -v
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $VenvPython -m tests.gui_smoke
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }

    & $VenvPython package_app.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    $MsixArgs = @(
        "tools/build_msix.py",
        "--source", "dist/MYL AI Compressor",
        "--output", $Output,
        "--identity", $Identity,
        "--publisher", $Publisher,
        "--publisher-display-name", $PublisherDisplayName,
        "--display-name", $DisplayName,
        "--overwrite"
    )
    if ($Version) {
        $MsixArgs += @("--version", $Version)
    }
    if ($MakeAppx) {
        $MsixArgs += @("--makeappx", $MakeAppx)
    }

    & $VenvPython @MsixArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    $OutputPath = (Resolve-Path -LiteralPath $Output).Path
    $Hash = (Get-FileHash -LiteralPath $OutputPath -Algorithm SHA256).Hash
    Write-Host "MSIX ready: $OutputPath"
    Write-Host "SHA-256: $Hash"
}
finally {
    Pop-Location
}
