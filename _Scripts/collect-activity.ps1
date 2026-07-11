# Собирает коммиты за сегодня по всем GitHub-репозиториям и дописывает их в Daily-заметку vault'а.
$ErrorActionPreference = "Stop"
$env:PATH = "C:\Program Files\GitHub CLI;$env:PATH"

$vaultPath = "C:\Users\plato\Obsidian\Projects"
$today = Get-Date -Format "yyyy-MM-dd"
$dailyDir = Join-Path $vaultPath "Daily"
$dailyFile = Join-Path $dailyDir "$today.md"

if (-not (Test-Path $dailyDir)) { New-Item -ItemType Directory -Path $dailyDir -Force | Out-Null }

if (-not (Test-Path $dailyFile)) {
    @"
---
date: $today
projects: []
---

## Сделано сегодня

## В работе

## Заметки / решения

"@ | Out-File -Encoding utf8 $dailyFile
}

$repos = gh repo list --limit 100 --json name,owner | ConvertFrom-Json
$since = (Get-Date).Date.ToString("o")
$until = (Get-Date).Date.AddDays(1).ToString("o")

$section = "`n## Git-активность ($today, авто)`n"
$anyCommits = $false

foreach ($repo in $repos) {
    $fullName = "$($repo.owner.login)/$($repo.name)"
    if ($repo.name -eq "obsidian-projects") { continue }

    try {
        $commits = gh api "repos/$fullName/commits?since=$since&until=$until" 2>$null | ConvertFrom-Json
    } catch {
        continue
    }

    if ($commits -and $commits.Count -gt 0) {
        $anyCommits = $true
        $section += "`n### $($repo.name)`n"
        foreach ($c in $commits) {
            $msg = $c.commit.message.Split("`n")[0]
            $section += "- $msg`n"
        }
    }
}

if ($anyCommits) {
    Add-Content -Path $dailyFile -Value $section -Encoding utf8
}

Set-Location $vaultPath
git add -A
$hasChanges = git status --porcelain
if ($hasChanges) {
    git commit -m "auto: git-activity digest $today" | Out-Null
    git push origin main 2>&1 | Out-Null
}
