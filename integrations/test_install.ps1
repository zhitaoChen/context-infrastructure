$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot 'install.ps1'
$sandbox = Join-Path ([IO.Path]::GetTempPath()) ('brain-install-test-' + [guid]::NewGuid().ToString('N'))
function Assert([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw "FAIL: $Message" }
}
try {
    $pi = Join-Path $sandbox '.pi/agent/AGENTS.override.md'
    $claude = Join-Path $sandbox '.claude/CLAUDE.md'
    $codex = Join-Path $sandbox '.codex/AGENTS.override.md'
    $vscode = Join-Path $sandbox 'AppData/Roaming/Code - Insiders/User'
    foreach ($file in @($pi, $claude, $codex)) {
        New-Item -ItemType Directory -Path (Split-Path $file -Parent) -Force | Out-Null
        [IO.File]::WriteAllText($file, "# Existing rules`nKeep this exactly.")
    }
    New-Item -ItemType Directory -Path (Join-Path $vscode 'profiles/test-profile') -Force | Out-Null
    $before = [IO.File]::ReadAllText($pi)
    & $installer -UserHome $sandbox -WhatIf
    Assert ([IO.File]::ReadAllText($pi) -ceq $before) 'WhatIf changed an existing file'
    Assert (-not (Test-Path (Join-Path $sandbox '.copilot'))) 'WhatIf created Copilot files'
    & $installer -UserHome $sandbox
    $entries = @($pi, $claude, $codex,
        (Join-Path $sandbox '.copilot/copilot-instructions.md'),
        (Join-Path $vscode 'prompts/personal-brain.instructions.md'),
        (Join-Path $vscode 'profiles/test-profile/prompts/personal-brain.instructions.md'))
    $snapshots = @{}
    foreach ($file in $entries) {
        Assert (Test-Path -LiteralPath $file) "Missing entry: $file"
        $text = [IO.File]::ReadAllText($file)
        Assert ($text.Contains('rules/skills/INDEX.md')) "Missing baseline: $file"
        Assert ($text.Contains('Before answering or executing any task')) "Missing startup gate: $file"
        Assert (([regex]::Matches($text, '<!-- personal-brain:start -->')).Count -eq 1) "Duplicate marker: $file"
        if ($file.EndsWith('.instructions.md')) { Assert ($text.StartsWith("---`napplyTo: '**'")) 'Missing VS Code frontmatter' }
        $snapshots[$file] = $text
    }
    Assert ([IO.File]::ReadAllText($claude).StartsWith("# Existing rules`nKeep this exactly.")) 'Existing rules lost'
    Assert (-not (Test-Path (Join-Path $sandbox '.pi/agent/AGENTS.md'))) 'Ignored active pi override'
    Assert (-not (Test-Path (Join-Path $sandbox '.codex/AGENTS.md'))) 'Ignored active Codex override'
    $piSettings = Join-Path $sandbox '.pi/agent/settings.json'
    Assert (Test-Path -LiteralPath $piSettings) 'Missing Pi settings.json for ste-zh skill'
    $piSkills = (Get-Content -LiteralPath $piSettings -Raw | ConvertFrom-Json).skills
    Assert ($piSkills.Count -eq 1 -and $piSkills[0].EndsWith('integrations/pi/skills/ste-zh')) 'Missing ste-zh registration'
    & $installer -UserHome $sandbox
    foreach ($file in $entries) { Assert ([IO.File]::ReadAllText($file) -ceq $snapshots[$file]) "Not idempotent: $file" }
    Assert (@((Get-Content -LiteralPath $piSettings -Raw | ConvertFrom-Json).skills).Count -eq 1) 'Duplicate ste-zh registration'
    Assert (@(Get-ChildItem -LiteralPath (Split-Path $claude -Parent) -Filter '*.bak').Count -eq 1) 'Unchanged install created backups'
    # A malformed later destination must prevent writes to earlier destinations.
    [IO.File]::WriteAllText($pi, '# Unchanged before validation failure')
    [IO.File]::AppendAllText($claude, "`n<!-- personal-brain:start -->")
    $rejected = $false
    try { & $installer -UserHome $sandbox } catch { $rejected = $true }
    Assert $rejected 'Malformed markers accepted'
    Assert ([IO.File]::ReadAllText($pi) -ceq '# Unchanged before validation failure') 'Partial write before validation'
    # Explicit destinations support additional tools without changing their settings.
    $custom = Join-Path $sandbox 'custom/INSTRUCTIONS.md'
    & $installer -UserHome $sandbox -Tools @() -InstructionFile $custom
    Assert (Test-Path -LiteralPath $custom) 'Custom instruction target missing'
    Write-Output 'PASS: dry-run, all tools, profiles, preservation, overrides, backups, idempotency, marker validation, explicit targets'
} finally {
    if (Test-Path -LiteralPath $sandbox) { Remove-Item -LiteralPath $sandbox -Recurse -Force }
}
