param([string]$PythonExecutable = 'py', [string]$SignedPackageDirectory,
      [string]$DistributionStore, [string]$TrustSha256, [string]$PublicModulusBase64,
      [switch]$CreateDistributionShortcuts, [switch]$NoShortcuts, [switch]$SkipModel)
$ErrorActionPreference = 'Stop'
if ($SignedPackageDirectory) {
    if (-not $DistributionStore -or -not $TrustSha256 -or -not $PublicModulusBase64) {
        throw 'Instalação assinada exige store, pin e chave pública aprovados.'
    }
    if (-not [IO.Path]::IsPathFullyQualified($DistributionStore) -or $DistributionStore.StartsWith('\\')) {
        throw 'Store de distribuição deve ser local e absoluto.'
    }
    $configuration = Join-Path $DistributionStore 'launch.json'
    $settings = @{ schema=1; store=[IO.Path]::GetFullPath($DistributionStore); python=[IO.Path]::GetFullPath($PythonExecutable);
                   pin=$TrustSha256.ToLowerInvariant(); modulus=$PublicModulusBase64 }
    if (Test-Path -LiteralPath $configuration) {
        $file = Get-Item -LiteralPath $configuration
        if ($file.Length -gt 16384 -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Configuração redirecionada ou inválida.' }
        $previous = [IO.File]::ReadAllText($configuration) | ConvertFrom-Json -AsHashtable
        if (@($previous.Keys).Count -ne $settings.Count) { throw 'Configuração de inicialização incompatível.' }
        foreach ($key in $settings.Keys) {
            if ($previous[$key] -cne $settings[$key]) { throw 'Confiança ou interpretador diferentes: revisão explícita necessária.' }
        }
    }
    # Caminho de distribuição usa dependências já aprovadas. Não executa pip/npm nem baixa arquivos.
    & (Join-Path $PSScriptRoot 'install_release.ps1') -Store $DistributionStore -PythonExecutable $PythonExecutable `
        -TrustSha256 $TrustSha256 -PublicModulusBase64 $PublicModulusBase64 -PackageDirectory $SignedPackageDirectory
    if ($LASTEXITCODE -ne 0) { throw 'Pacote assinado recusado.' }
    if (-not (Test-Path -LiteralPath $configuration)) {
        $settings | ConvertTo-Json | Set-Content -LiteralPath $configuration -Encoding utf8NoBOM
    }
    if ($CreateDistributionShortcuts) {
        & $PythonExecutable (Join-Path $PSScriptRoot '../app/scripts/install_shortcuts.py') --distribution-config $configuration
        if ($LASTEXITCODE -ne 0) { throw 'Distribuição instalada; atalhos não criados.' }
    }
    Write-Output "Distribuição autenticada instalada. Inicialização: scripts/launch_installed.ps1 -Configuration $configuration"
    return
}
$repoRoot = Split-Path -Parent $PSScriptRoot
$venvPath = Join-Path $repoRoot '.venv'
$venvPython = Join-Path $venvPath 'Scripts/python.exe'
$lockPath = Join-Path $repoRoot 'app/requirements-windows-py311.lock.txt'
# Sem aspas duplas no codigo: o Windows PowerShell 5.1 as perde ao chamar um programa
$checkVersion = 'import sys; sys.exit(sys.version_info[:2] != (3, 11))'
$noPython = 'Python 3.11 nao encontrado. Instale por https://www.python.org/downloads/release/python-3119/ (marque "Add python.exe to PATH") e abra iniciar.cmd de novo.'
if (-not (Test-Path -LiteralPath $venvPython)) {
    $prefix = @()
    if ($PythonExecutable -eq 'py') {
        $found = $false
        if (Get-Command py -ErrorAction SilentlyContinue) {
            & py -3.11 -c $checkVersion
            $found = ($LASTEXITCODE -eq 0)
        }
        if ($found) { $prefix = @('-3.11') }
        elseif (Get-Command python -ErrorAction SilentlyContinue) { $PythonExecutable = 'python' }
        else { throw $noPython }
    }
    & $PythonExecutable @prefix -c $checkVersion
    if ($LASTEXITCODE -ne 0) { throw $noPython }
    & $PythonExecutable @prefix -m venv $venvPath
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar ambiente virtual.' }
}
& $venvPython -c $checkVersion
if ($LASTEXITCODE -ne 0) { throw 'O ambiente .venv usa outra versao do Python. Apague a pasta .venv e abra iniciar.cmd de novo.' }
& $venvPython -m pip install -r $lockPath
if ($LASTEXITCODE -ne 0) { throw 'Falha na instalacao das dependencias.' }
& $venvPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependencias inconsistentes.' }
if (-not $NoShortcuts) {
    & $venvPython (Join-Path $PSScriptRoot '..\app\scripts\install_shortcuts.py')
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Atalhos nao criados; o app ainda abre por iniciar.cmd.' }
}
# Interface do app: a ui/dist ja vem pronta. So num clone do repositorio, com Node instalado, e gerada de novo.
if ((Test-Path -LiteralPath (Join-Path $repoRoot '.git')) -and (Get-Command npm -ErrorAction SilentlyContinue)) {
    Push-Location (Join-Path $repoRoot 'ui')
    try {
        npm ci --no-fund --no-audit
        if ($LASTEXITCODE -eq 0) { npm run build }
        if ($LASTEXITCODE -ne 0) { Write-Warning 'Nao deu para gerar a interface; o app usa a ui/dist do repositorio.' }
    } finally {
        Pop-Location
    }
}
# Modelo local: roda neste computador, sem chave paga
$match = Get-Content -LiteralPath (Join-Path $repoRoot 'config.yaml') -Encoding UTF8 |
    Select-String -Pattern '^\s*platform_model:\s*"?ollama:([^"\s#]+)' | Select-Object -First 1
if ($match -and -not $SkipModel) {
    $model = $match.Matches[0].Groups[1].Value
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        Write-Warning "Para usar sem chave paga: instale o Ollama (https://ollama.com/download/windows) e depois rode: ollama pull $model"
    } elseif (-not ((& ollama list) -match [regex]::Escape($model))) {
        $answer = Read-Host "Baixar agora o modelo local $model (alguns GB)? [S/n]"
        if ($answer -notmatch '^\s*[nN]') {
            & ollama pull $model
            if ($LASTEXITCODE -ne 0) { Write-Warning "O modelo nao foi baixado. Com o Ollama aberto, rode: ollama pull $model" }
        }
    }
}
Write-Output 'Ambiente preparado. Nenhuma chave e obrigatoria; para usar um modelo de API, copie .env.example para .env.'
