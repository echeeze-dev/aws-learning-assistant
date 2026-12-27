# Update Python dependencies and public-safe environment information.
# Run from any working directory on Windows PowerShell 5.1 or PowerShell 7+.
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$docs = Join-Path $root 'docs'
$requirements = Join-Path $root 'requirements.txt'
$environment = Join-Path $docs 'ENVIRONMENT.md'

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Python virtual environment not found. Create .venv first.'
}

function Invoke-CapturedCommand {
    param([string]$FilePath, [string[]]$Arguments)
    $output = & $FilePath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed (exit $LASTEXITCODE): $FilePath $($Arguments -join ' ')`n$($output -join [Environment]::NewLine)"
    }
    return @($output | ForEach-Object { [string]$_ })
}

# Collect everything before writing either output file.
$pythonVersion = (Invoke-CapturedCommand -FilePath $python -Arguments @('--version')) -join ' '
$streamlitVersion = (Invoke-CapturedCommand -FilePath $python -Arguments @('-m', 'streamlit', 'version')) -join ' '
$packages = @(Invoke-CapturedCommand -FilePath $python -Arguments @('-m', 'pip', 'freeze'))
if ($packages.Count -eq 0) { throw 'pip freeze returned no packages.' }

$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if ($null -eq $ollama) { throw 'Ollama executable not found on PATH.' }
$ollamaVersion = (Invoke-CapturedCommand -FilePath $ollama.Source -Arguments @('--version')) -join ' '
$modelsRaw = @(Invoke-CapturedCommand -FilePath $ollama.Source -Arguments @('list'))

# Keep only model names: IDs and other local details are not published.
$modelNames = @()
foreach ($line in $modelsRaw | Select-Object -Skip 1) {
    $parts = $line.Trim() -split '\s+'
    if ($parts.Count -gt 0 -and $parts[0]) { $modelNames += $parts[0] }
}
if ($modelNames.Count -eq 0) { $modelNames = @('(none)') }

$osCaption = 'Windows'
try {
    $osCaption = (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).Caption
} catch { }
# Do not collect computer name, user name, IDs, or full local paths.
$architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
$date = Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'

$lines = @(
    '# Development Environment',
    '',
    '> Generated locally by `scripts/update-environment.ps1`.',
    '> Do not add secrets or machine identifiers to this file.',
    '',
    '## Operating System',
    '',
    "- OS: $osCaption",
    "- Architecture: $architecture",
    '',
    '## Python',
    '',
    "- Version: $pythonVersion",
    '- Virtual environment: `.venv` (not tracked by Git)',
    '',
    '## Streamlit',
    '',
    "- Version: $streamlitVersion",
    '',
    '## Ollama',
    '',
    "- Version: $ollamaVersion",
    '',
    '## Installed Models',
    ''
)
foreach ($name in $modelNames) { $lines += "- ``$name``" }
$lines += @('', '## Python Dependencies', '', 'See `requirements.txt`.', '', '## Generated At', '', "- $date", '')

# Write temporary files first, then replace outputs only after both are ready.
New-Item -ItemType Directory -Force -Path $docs | Out-Null
$tempReq = Join-Path $root ('requirements.' + [guid]::NewGuid().ToString('N') + '.tmp')
$tempEnv = Join-Path $docs ('ENVIRONMENT.' + [guid]::NewGuid().ToString('N') + '.tmp')
try {
    # UTF-8 without BOM, compatible with Windows PowerShell 5.1.
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllLines($tempReq, [string[]]$packages, $utf8)
    [System.IO.File]::WriteAllLines($tempEnv, [string[]]$lines, $utf8)
    Move-Item -LiteralPath $tempReq -Destination $requirements -Force
    Move-Item -LiteralPath $tempEnv -Destination $environment -Force
} finally {
    if (Test-Path -LiteralPath $tempReq) { Remove-Item -LiteralPath $tempReq -Force }
    if (Test-Path -LiteralPath $tempEnv) { Remove-Item -LiteralPath $tempEnv -Force }
}
Write-Host 'Updated requirements.txt and docs/ENVIRONMENT.md'
