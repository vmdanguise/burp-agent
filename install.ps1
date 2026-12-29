# install.ps1 - Reinstala todo lo que no se versiona: venv de Python y binarios de pentest.
# Uso (desde la carpeta pentest-agent):  powershell -ExecutionPolicy Bypass -File .\install.ps1
# Opciones: -SkipVenv  -SkipBinaries  -SkipPath  -Force (vuelve a descargar aunque ya existan)

param(
    [switch]$SkipVenv,
    [switch]$SkipBinaries,
    [switch]$SkipPath,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = $PSScriptRoot
$bin = Join-Path $root 'vendor\bin'

# Versiones verificadas con el agente
$tools = @(
    @{ Name = 'nuclei';    Repo = 'projectdiscovery/nuclei';    Tag = 'v3.11.1'; Asset = 'nuclei_3.11.1_windows_amd64.zip';    Sums = 'nuclei_3.11.1_checksums.txt' },
    @{ Name = 'httpx';     Repo = 'projectdiscovery/httpx';     Tag = 'v1.13.1'; Asset = 'httpx_1.13.1_windows_amd64.zip';     Sums = 'httpx_1.13.1_checksums.txt' },
    @{ Name = 'subfinder'; Repo = 'projectdiscovery/subfinder'; Tag = 'v2.17.0'; Asset = 'subfinder_2.17.0_windows_amd64.zip'; Sums = 'subfinder_2.17.0_checksums.txt' },
    @{ Name = 'ffuf';      Repo = 'ffuf/ffuf';                  Tag = 'v2.3.0';  Asset = 'ffuf_2.3.0_windows_amd64.zip';       Sums = 'ffuf_2.3.0_checksums.txt' },
    @{ Name = 'gobuster';  Repo = 'OJ/gobuster';                Tag = 'v3.8.2';  Asset = 'gobuster_Windows_x86_64.zip';        Sums = 'gobuster_3.8.2_checksums.txt' }
)

function Find-Python312 {
    # En PowerShell 5.1 el stderr de un ejecutable con 'Stop' corta el script; aca se tolera.
    $ErrorActionPreference = 'Continue'
    $candidates = @()
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $p = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $p) { $candidates += $p }
    }
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        $p = & uv python find 3.12 2>$null
        if ($LASTEXITCODE -eq 0 -and $p) { $candidates += $p }
    }
    if (Get-Command python -ErrorAction SilentlyContinue) { $candidates += (Get-Command python).Source }
    foreach ($c in $candidates) {
        $v = & $c -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($v -and [version]$v -ge [version]'3.10') { return $c }
    }
    throw 'No se encontro Python 3.10+ (recomendado 3.12). Instalalo con: winget install Python.Python.3.12'
}

# 1. Entorno de Python para burp-analyzer
if (-not $SkipVenv) {
    $venvPy = Join-Path $root '.venv\Scripts\python.exe'
    if ($Force -and (Test-Path (Join-Path $root '.venv'))) { Remove-Item (Join-Path $root '.venv') -Recurse -Force }
    if (-not (Test-Path $venvPy)) {
        $py = Find-Python312
        Write-Host "[venv] Creando .venv con $py"
        & $py -m venv (Join-Path $root '.venv')
        if ($LASTEXITCODE -ne 0) { throw 'Fallo la creacion del venv' }
    }
    Write-Host '[venv] Instalando requirements.txt'
    & $venvPy -m pip install --disable-pip-version-check -q -r (Join-Path $root 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Fallo pip install' }
}

# 2. Binarios de pentest en vendor\bin (con verificacion SHA256 contra el release oficial)
if (-not $SkipBinaries) {
    New-Item -ItemType Directory -Force -Path $bin | Out-Null
    $failed = @()
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ("pentest-agent-" + [guid]::NewGuid())
    New-Item -ItemType Directory -Path $tmp | Out-Null
    try {
        foreach ($t in $tools) {
            $exe = Join-Path $bin "$($t.Name).exe"
            if ((Test-Path $exe) -and -not $Force) { Write-Host "[bin] $($t.Name) ya existe, se omite"; continue }

            try {
                $base = "https://github.com/$($t.Repo)/releases/download/$($t.Tag)"
                $zip = Join-Path $tmp $t.Asset
                Write-Host "[bin] Descargando $($t.Name) $($t.Tag)"
                Invoke-WebRequest "$base/$($t.Asset)" -OutFile $zip -UseBasicParsing
                $sums = (Invoke-WebRequest "$base/$($t.Sums)" -UseBasicParsing).Content
                if ($sums -is [byte[]]) { $sums = [Text.Encoding]::UTF8.GetString($sums) }

                $line = ($sums -split "`n") | Where-Object { $_ -match [regex]::Escape($t.Asset) + '\s*$' } | Select-Object -First 1
                if (-not $line) { throw "No hay checksum para $($t.Asset)" }
                $expected = ($line.Trim() -split '\s+')[0].ToLower()
                $actual = (Get-FileHash $zip -Algorithm SHA256 -ErrorAction Stop).Hash.ToLower()
                if ($expected -ne $actual) { throw "SHA256 no coincide para $($t.Asset)" }

                $out = Join-Path $tmp $t.Name
                Expand-Archive $zip -DestinationPath $out -Force
                $found = Get-ChildItem $out -Recurse -Filter "$($t.Name).exe" | Select-Object -First 1
                if (-not $found) { throw "No se encontro $($t.Name).exe dentro de $($t.Asset)" }
                Copy-Item $found.FullName $exe -Force
                Write-Host "[bin] $($t.Name) OK (SHA256 verificado)"
            }
            catch {
                $failed += $t.Name
                Write-Warning "[bin] $($t.Name) fallo: $($_.Exception.Message)"
                if ($_.Exception.Message -match 'virus|no deseado|unwanted') {
                    Write-Warning "       Windows Defender lo bloqueo (falso positivo frecuente en herramientas de pentest)."
                    Write-Warning "       Revisalo en Seguridad de Windows > Historial de proteccion antes de permitirlo."
                }
            }
        }
    }
    finally {
        Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }

    if (-not (Get-Command nmap -ErrorAction SilentlyContinue)) {
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            Write-Host '[bin] Instalando nmap con winget (puede pedir permisos de administrador)'
            winget install --id Insecure.Nmap -e --accept-source-agreements --accept-package-agreements
        }
        else {
            Write-Warning 'nmap no esta instalado y no hay winget. Descargalo de https://nmap.org/download.html'
        }
    }
}

# 3. vendor\bin al inicio del PATH de usuario (para que httpx de ProjectDiscovery gane al de Python)
if (-not $SkipPath) {
    $cur = [Environment]::GetEnvironmentVariable('Path', 'User')
    $parts = @($cur -split ';' | Where-Object { $_ -ne '' -and $_.TrimEnd('\') -ne $bin })
    [Environment]::SetEnvironmentVariable('Path', ((@($bin) + $parts) -join ';'), 'User')
    Write-Host "[path] $bin quedo al inicio del PATH de usuario (abrir una terminal nueva para aplicarlo)"
}

if ($failed) {
    Write-Warning ("Instalacion incompleta. Fallaron: " + ($failed -join ', ') + ". Volve a correr el script cuando lo resuelvas.")
    exit 1
}
Write-Host 'Instalacion completa.'
