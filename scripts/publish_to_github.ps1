#Requires -Version 5.1
<#
.SYNOPSIS
  Create the GitHub repo (if missing) and push main using a Personal Access Token.

.DESCRIPTION
  Create a fine-grained or classic PAT at https://github.com/settings/tokens with `Contents: Read and write`
  and `Metadata: Read-only` (classic: `repo` scope).

.EXAMPLE
  $env:GITHUB_TOKEN = "ghp_xxxxxxxx"
  .\scripts\publish_to_github.ps1 -Owner "rishikakatna" -RepoName "insurance-claims-analytics-fraud-detection"
#>
param(
    [Parameter(Mandatory = $false)]
    [string] $Owner = "rishikakatna",

    [Parameter(Mandatory = $false)]
    [string] $RepoName = "insurance-claims-analytics-fraud-detection",

    [Parameter(Mandatory = $false)]
    [string] $Description = "Insurance Claims Analytics and Fraud Detection - medallion pipeline, ML, BI (Power BI / Tableau / Looker)."
)

$ErrorActionPreference = "Stop"

$token = $env:GITHUB_TOKEN
if ([string]::IsNullOrWhiteSpace($token)) {
    throw "Set environment variable GITHUB_TOKEN to a PAT with repo write access, then rerun."
}

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $Root

$headers = @{
    Authorization = "Bearer $token"
    Accept        = "application/vnd.github+json"
    "User-Agent"  = "insurance-publish-script"
}

$repoUrl = "https://api.github.com/repos/$Owner/$RepoName"
$exists = $false
try {
    Invoke-RestMethod -Method Get -Uri $repoUrl -Headers $headers | Out-Null
    $exists = $true
}
catch {
    $resp = $_.Exception.Response
    if ($resp -and [int]$resp.StatusCode -eq 404) {
        $exists = $false
    }
    else {
        throw
    }
}

if (-not $exists) {
    Write-Host "Creating repository $Owner/$RepoName..."
    $payload = @{
        name        = $RepoName
        description = $Description
        private     = $false
        auto_init   = $false
    } | ConvertTo-Json
    Invoke-RestMethod -Method Post -Uri "https://api.github.com/user/repos" -Headers $headers -Body $payload -ContentType "application/json" | Out-Null
    Write-Host "Repository created."
}
else {
    Write-Host "Repository already exists."
}

$authedRemote = "https://oauth2:$token@github.com/$Owner/$RepoName.git"
$cleanRemote = "https://github.com/$Owner/$RepoName.git"

git remote remove origin 2>$null
git remote add origin $cleanRemote
git remote set-url origin $authedRemote
try {
    git push -u origin main
}
finally {
    git remote set-url origin $cleanRemote
    Write-Host "Remote URL cleaned (token removed)."
}

Write-Host "Published: $cleanRemote"
