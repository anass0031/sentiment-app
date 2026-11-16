<#
.SYNOPSIS
  Construit l'installateur Windows de sentiment-app (setup.exe) a partir de la roue.

.DESCRIPTION
  1. Verifications : roue, version, Python actif, Inno Setup
  2. Python embarque officiel, avec son fichier ._pth reecrit
  3. Installation de la roue et de ses dependances (versions de pip freeze)
  4. Verification de build\app\sentiment.cmd, comme chez le client
  5. Compilation par Inno Setup -> Output\sentiment-app-<version>-setup.exe

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File installateur\build_installateur.ps1
  powershell -ExecutionPolicy Bypass -File installateur\build_installateur.ps1 -SansCompilation
#>
param(
    [string]$Roue = "",
    [string]$PythonVersion = "",
    [switch]$SansCompilation,
    [string]$Racine = ""
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Ici = $PSScriptRoot
if (-not $Racine) { $Racine = Split-Path $Ici -Parent }
$Build = Join-Path $Ici "build"
$App = Join-Path $Build "app"
$Py = Join-Path $App "python"
$Site = Join-Path $Py "Lib\site-packages"
# Les seules dependances de la commande sentiment (l'API et l'interface ne sont pas livrees ici)
$Dependances = @("numpy", "scipy", "scikit-learn", "joblib", "threadpoolctl")

function Etape([string]$Titre) { Write-Host ""; Write-Host "== $Titre ==" -ForegroundColor Cyan }
function Ok([string]$Texte) { Write-Host "OK  $Texte" -ForegroundColor Green }
function Echec([string]$Texte) { Write-Host "ECHEC  $Texte" -ForegroundColor Red; exit 1 }
function NomNormalise([string]$Nom) { return $Nom.ToLower().Replace("-", "_").Replace(".", "_") }

# ---------------------------------------------------------------------------------------------
Etape "1/5 Verifications"

if (-not $Roue) {
    $Trouvee = Get-ChildItem (Join-Path $Racine "dist") -Filter "sentiment_app-*-py3-none-any.whl" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $Trouvee) { Echec "aucune roue dans dist\ : lancez d'abord python -m build" }
    $Roue = $Trouvee.FullName
}
if (-not (Test-Path $Roue)) { Echec "roue introuvable : $Roue" }
$Roue = (Resolve-Path $Roue).Path
$Version = ([IO.Path]::GetFileName($Roue) -split "-")[1]
Write-Host "roue    : $([IO.Path]::GetFileName($Roue)) (version $Version)"

$Infos = & python -c "import sys; print('%d.%d.%d' % sys.version_info[:3]); print(sys.prefix != sys.base_prefix)"
if ($LASTEXITCODE -ne 0) { Echec "python introuvable : activez l'environnement (.venv\Scripts\Activate.ps1)" }
$PyActif = $Infos[0]
if ($Infos[1] -ne "True") { Echec "aucun environnement virtuel actif : activez celui qui a entraine le modele" }
if (-not $PythonVersion) { $PythonVersion = $PyActif }
$Morceaux = $PythonVersion.Split(".")
$Tag = "$($Morceaux[0])$($Morceaux[1])"            # 311
$VersionCourte = "$($Morceaux[0]).$($Morceaux[1])"  # 3.11
if (-not $PyActif.StartsWith("$VersionCourte.")) {
    Echec "Python actif $PyActif, Python embarque $PythonVersion : il faut la meme serie (3.11, 3.12...)"
}
Write-Host "python  : $PythonVersion (actif : $PyActif)"

$ISCC = $null
if (-not $SansCompilation) {
    $Candidats = @(
        (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
        (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
    )
    $ISCC = $Candidats | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $ISCC) {
        $Commande = Get-Command ISCC.exe -ErrorAction SilentlyContinue
        if ($Commande) { $ISCC = $Commande.Source }
    }
    if (-not $ISCC) { Echec "Inno Setup introuvable : winget install JRSoftware.InnoSetup (ou -SansCompilation)" }
    Write-Host "inno    : $ISCC"
}

# ---------------------------------------------------------------------------------------------
Etape "2/5 Python embarque"

if (Test-Path $Build) { Remove-Item -Recurse -Force $Build }
New-Item -ItemType Directory -Force $Py | Out-Null
$Url = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
$Zip = Join-Path $Build "python-embed.zip"
Write-Host "telechargement : $Url"
try {
    Invoke-WebRequest -Uri $Url -OutFile $Zip -UseBasicParsing
} catch {
    Echec "telechargement impossible : pas de paquet embarque pour $PythonVersion ? Essayez -PythonVersion 3.11.9"
}
Expand-Archive $Zip -DestinationPath $Py -Force
Remove-Item $Zip

# Le fichier ._pth fixe la liste exacte des dossiers d'import : PYTHONPATH et les autres Python sont ignores
$Pth = Join-Path $Py "python$Tag._pth"
$Lignes = @("python$Tag.zip", ".", "Lib\site-packages")
[IO.File]::WriteAllLines($Pth, $Lignes)
New-Item -ItemType Directory -Force $Site | Out-Null
Ok "python$Tag._pth : $($Lignes -join ' ; ')"

# ---------------------------------------------------------------------------------------------
Etape "3/5 Installation de la roue et de ses dependances"

# Les versions exactes de l'environnement qui a entraine le modele deviennent des contraintes
$Contraintes = Join-Path $Build "contraintes.txt"
$Freeze = & python -m pip freeze --exclude-editable | Where-Object { $_ -match "==" -and $_ -notmatch " @ " }
[IO.File]::WriteAllLines($Contraintes, [string[]]$Freeze)

# pip --target cree des lanceurs .exe qui contiennent le chemin du Python de CETTE machine : inutiles chez le client
$Bin = Join-Path $Site "bin"
$Pip = @("-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-warn-conflicts", "--target", $Site)

& python @Pip --no-deps $Roue
if ($LASTEXITCODE -ne 0) { Echec "installation de la roue" }
if (Test-Path $Bin) { Remove-Item -Recurse -Force $Bin }

& python @Pip --platform win_amd64 --python-version $VersionCourte --implementation cp --only-binary=:all: `
    --constraint $Contraintes @Dependances
if ($LASTEXITCODE -ne 0) { Echec "installation des dependances (No matching distribution ? meme Python pour entrainer et construire)" }
if (Test-Path $Bin) { Remove-Item -Recurse -Force $Bin }
Copy-Item (Join-Path $Ici "sentiment.cmd") $App
Copy-Item (Join-Path $Ici "LISEZMOI.txt") $App

$Installes = @{}
Get-ChildItem $Site -Directory -Filter "*.dist-info" | ForEach-Object {
    $Nom, $V = $_.Name.Replace(".dist-info", "") -split "-", 2
    $Installes[(NomNormalise $Nom)] = $V
    Write-Host "  + $Nom-$V"
}

# Le modele .joblib ne se relit surement qu'avec les versions qui l'ont ecrit
$Attendus = @{}
foreach ($Ligne in $Freeze) {
    $Nom, $V = $Ligne -split "==", 2
    $Attendus[(NomNormalise $Nom)] = $V.Trim()
}
foreach ($Dep in $Dependances) {
    $Cle = NomNormalise $Dep
    if ($Attendus.ContainsKey($Cle) -and $Attendus[$Cle] -ne $Installes[$Cle]) {
        Echec "versions incoherentes avec le modele : $Dep $($Installes[$Cle]) installe, $($Attendus[$Cle]) dans l'environnement"
    }
}
Ok "versions identiques a celles de l'environnement (scikit-learn $($Installes['scikit_learn']), numpy $($Installes['numpy']))"

# ---------------------------------------------------------------------------------------------
Etape "4/5 Verification, comme chez le client"

$Lanceur = Join-Path $App "sentiment.cmd"
$AncienPythonPath = $env:PYTHONPATH
$env:PYTHONPATH = $Racine     # piege volontaire : le Python embarque doit l'ignorer
Push-Location $env:TEMP       # hors du depot, comme chez le client
try {
    $Fichier = & (Join-Path $Py "python.exe") -c "import sentiment_app; print(sentiment_app.__file__)"
    if (-not "$Fichier".StartsWith($Site)) { Echec "sentiment_app lu hors du Python embarque : $Fichier" }
    Ok "isolement : sentiment_app lu dans build\app\python (PYTHONPATH ignore)"

    $Sortie = & $Lanceur --version
    if ($LASTEXITCODE -ne 0 -or "$Sortie" -notmatch [regex]::Escape($Version)) { Echec "sentiment --version : $Sortie" }
    Ok "sentiment --version : $Sortie"

    $Sortie = & $Lanceur "Livraison rapide, produit conforme, tres satisfait"
    if ($LASTEXITCODE -ne 0 -or "$Sortie" -notmatch "confiance") { Echec "sentiment texte : $Sortie" }
    Ok "sentiment texte : $Sortie"

    $Sortie = & $Lanceur --json "Produit casse et service injoignable, a fuir"
    if ($LASTEXITCODE -ne 0 -or "$Sortie" -notmatch '"label"') { Echec "sentiment --json : $Sortie" }
    Ok "sentiment --json : $Sortie"

    # Windows PowerShell transforme la sortie d'erreur d'un programme en erreur : on la tolere ici
    $ErrorActionPreference = "Continue"
    & $Lanceur " " 2>&1 | Out-Null
    $Code = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
    if ($Code -ne 2) { Echec "texte vide : code de retour $Code au lieu de 2" }
    Ok "texte vide : code de retour 2"
} finally {
    Pop-Location
    $env:PYTHONPATH = $AncienPythonPath
}
$Taille = (Get-ChildItem $App -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
Ok ("build\app : {0:N0} Mo" -f $Taille)

# ---------------------------------------------------------------------------------------------
if ($SansCompilation) {
    Write-Host ""
    Write-Host "build\app pret et verifie (compilation ignoree : -SansCompilation)." -ForegroundColor Yellow
    exit 0
}

Etape "5/5 Compilation par Inno Setup"
$Sortie = Join-Path $Ici "Output"
& $ISCC "/DAppVersion=$Version" "/DSourceDir=$App" "/O$Sortie" (Join-Path $Ici "sentiment.iss")
if ($LASTEXITCODE -ne 0) { Echec "compilation Inno Setup" }
$Setup = Join-Path $Sortie "sentiment-app-$Version-setup.exe"
Ok "Installateur : $Setup"
Write-Host ("taille : {0:N0} Mo ; SHA256 : {1}" -f ((Get-Item $Setup).Length / 1MB), (Get-FileHash $Setup -Algorithm SHA256).Hash)
