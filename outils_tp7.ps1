# outils_tp7.ps1 : fonctions PowerShell du TP7 (Windows PowerShell 5.1 et PowerShell 7).
# Chargement, depuis la racine du depot sentiment-app :
#     . .\outils_tp7.ps1
# (un point, une espace, puis le chemin). Ne contacte que localhost.
#
# Pourquoi ce fichier : sous Windows PowerShell 5.1, Invoke-RestMethod envoie et lit
# mal les accents (encodage ISO-8859-1 par defaut). Send-Json force UTF-8 dans les deux sens.

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONUTF8 = "1"

$script:OllamaUrl = if ($env:LLM_BASE_URL) { $env:LLM_BASE_URL.TrimEnd('/') } else { "http://localhost:11434/v1" }
$script:ApiUrl    = if ($env:API_URL)      { $env:API_URL.TrimEnd('/') }      else { "http://localhost:8000" }
$script:Modele    = if ($env:LLM_MODEL)    { $env:LLM_MODEL }                 else { "qwen2.5:3b" }

function Send-Json {
    <# Envoie une requete HTTP (GET sans corps, POST avec corps) et renvoie l'objet JSON recu, en UTF-8. #>
    param(
        [Parameter(Mandatory = $true)][string]$Url,
        $Corps = $null,
        [int]$DelaiSec = 180
    )
    $p = @{ Uri = $Url; UseBasicParsing = $true; TimeoutSec = $DelaiSec }
    if ($null -ne $Corps) {
        $json = $Corps | ConvertTo-Json -Depth 10 -Compress
        $p.Method      = 'Post'
        $p.ContentType = 'application/json; charset=utf-8'
        $p.Body        = [System.Text.Encoding]::UTF8.GetBytes($json)
    }
    $r = Invoke-WebRequest @p
    $texte = [System.Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
    return ($texte | ConvertFrom-Json)
}

function Ask-Llm {
    <# Pose une question directement au modele (Ollama). Exemple : Ask-Llm "Qu'est-ce qu'une API ?" #>
    param(
        [Parameter(Mandatory = $true, Position = 0)][string]$Question,
        [string]$Systeme = "Tu reponds en francais, en une phrase.",
        [string]$Modele = $script:Modele
    )
    $corps = @{
        model       = $Modele
        temperature = 0
        messages    = @(
            @{ role = "system"; content = $Systeme },
            @{ role = "user";   content = $Question }
        )
    }
    $chrono = [System.Diagnostics.Stopwatch]::StartNew()
    $rep = Send-Json -Url "$script:OllamaUrl/chat/completions" -Corps $corps
    $chrono.Stop()
    [pscustomobject]@{
        Reponse  = $rep.choices[0].message.content
        Entree   = $rep.usage.prompt_tokens
        Sortie   = $rep.usage.completion_tokens
        Secondes = [math]::Round($chrono.Elapsed.TotalSeconds, 1)
    } | Format-List
}

function Ask-Rag {
    <# Interroge l'API du TP7. Exemples : Ask-Rag "Comment lance-t-on MLflow ?"   Ask-Rag "..." -Tp TP5 -K 3 #>
    param(
        [Parameter(Mandatory = $true, Position = 0)][string]$Question,
        [string]$Tp,
        [int]$K = 4,
        [switch]$Brut
    )
    $corps = @{ question = $Question; k = $K }
    if ($Tp) { $corps.tp = $Tp }
    $rep = Send-Json -Url "$script:ApiUrl/v1/rag/ask" -Corps $corps
    if ($Brut) { return ($rep | ConvertTo-Json -Depth 10) }
    Write-Host ""
    Write-Host $rep.answer.reponse
    Write-Host ("hors_corpus : {0}   confiance : {1}   llm_appele : {2}   latence : {3} s" -f `
        $rep.answer.hors_corpus, $rep.answer.confiance, $rep.llm_appele, $rep.latence_s)
    if ($rep.answer.citations) {
        Write-Host "Citations :"
        $rep.answer.citations | ForEach-Object { Write-Host ("  [{0} | {1}] {2}" -f $_.source, $_.section, $_.extrait) }
    }
    Write-Host "Passages retrouves :"
    $rep.sources | Format-Table source, section, score -AutoSize
}

function Get-RagStats {
    <# Etat de l'index : nombre de chunks, modele, local ou non. #>
    Send-Json -Url "$script:ApiUrl/v1/rag/stats" | Format-List
}

function Test-Ollama {
    <# Liste les modeles vus par l'API compatible OpenAI d'Ollama. #>
    (Send-Json -Url "$script:OllamaUrl/models" -DelaiSec 5).data | Format-Table id -AutoSize
}

Write-Host "Fonctions du TP7 chargees : Ask-Llm, Ask-Rag, Get-RagStats, Test-Ollama, Send-Json"
