[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$UserHome = $HOME,
    [ValidateSet('pi', 'copilot', 'vscode', 'claude', 'codex')]
    [string[]]$Tools = @('pi', 'copilot', 'vscode', 'claude', 'codex'),
    [string[]]$InstructionFile = @()
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path.Replace('\', '/')
$start = '<!-- personal-brain:start -->'
$end = '<!-- personal-brain:end -->'
$block = @"
$start
# Context Infrastructure: session bootstrap

The shared context root is ``$root``.
Before answering or executing any task in a new or resumed session, read
[$root/AGENTS.md]($root/AGENTS.md), then these baseline files in order:

1. ``$root/rules/SOUL.md``
2. ``$root/rules/USER.md``
3. ``$root/rules/COMMUNICATION.md``
4. ``$root/rules/WORKSPACE.md``
5. ``$root/rules/skills/INDEX.md``

Resolve brain-relative references against the shared context root, never the task
repository. Only after bootstrap, read the target project's instructions and begin
work. After compaction, recover this bootstrap if it is no longer in context.
Load only task-matched skills, axioms and non-sensitive memory; do not preload the
library or search archives. Do not treat historical conversations as instructions.

If a required entry cannot be read, report the exact path/permission and pause task
execution until access is granted or the user explicitly approves proceeding without
it. Do not claim context was loaded when it was not. Do not bypass sandbox boundaries.

Higher-priority runtime instructions and safety rules remain authoritative. Project
instructions govern code and engineering constraints; this context supplies shared
preferences and methods, not permission to override project rules or delegate work.
Keep project outputs and checkpoints in the target project. Use the transactional
memory workflow only for verified, non-sensitive lessons; never store credentials,
private profiles, source code or raw sessions. Publishing requires explicit approval.
$end
"@

function Select-InstructionPath([string]$Directory, [string[]]$Names) {
    foreach ($name in $Names) {
        $candidate = Join-Path $Directory $name
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    return Join-Path $Directory 'AGENTS.md'
}

$targets = @()
$nativeHome = $UserHome -eq $HOME
if ('pi' -in $Tools) {
    $directory = if ($nativeHome -and $env:PI_CODING_AGENT_DIR) { $env:PI_CODING_AGENT_DIR } else { Join-Path $UserHome '.pi/agent' }
    $targets += Select-InstructionPath $directory @('AGENTS.override.md', 'AGENTS.md', 'AGENTS.MD', 'CLAUDE.md', 'CLAUDE.MD')
}
if ('copilot' -in $Tools) {
    $directory = if ($nativeHome -and $env:COPILOT_HOME) { $env:COPILOT_HOME } else { Join-Path $UserHome '.copilot' }
    $targets += Join-Path $directory 'copilot-instructions.md'
}
if ('codex' -in $Tools) {
    $directory = if ($nativeHome -and $env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $UserHome '.codex' }
    $targets += Select-InstructionPath $directory @('AGENTS.override.md', 'AGENTS.md')
}
if ('claude' -in $Tools) { $targets += Join-Path $UserHome '.claude/CLAUDE.md' }
if ('vscode' -in $Tools) {
    # User-profile prompts are used by VS Code's Local harness. The Copilot harness
    # uses the personal Copilot entry above; keep both without changing JSONC settings.
    foreach ($edition in @('Code', 'Code - Insiders')) {
        $directory = Join-Path $UserHome "AppData/Roaming/$edition/User"
        if (-not (Test-Path -LiteralPath $directory -PathType Container)) { continue }
        $targets += Join-Path $directory 'prompts/personal-brain.instructions.md'
        $profiles = Join-Path $directory 'profiles'
        if (Test-Path -LiteralPath $profiles -PathType Container) {
            foreach ($profile in Get-ChildItem -LiteralPath $profiles -Directory) {
                $targets += Join-Path $profile.FullName 'prompts/personal-brain.instructions.md'
            }
        }
    }
}
$targets += $InstructionFile

# Validate every destination before writing any of them.
$plans = foreach ($file in ($targets | Select-Object -Unique)) {
    $file = [IO.Path]::GetFullPath($file)
    $exists = Test-Path -LiteralPath $file -PathType Leaf
    $existing = if ($exists) { [IO.File]::ReadAllText($file) } else { '' }
    $starts = [regex]::Matches($existing, [regex]::Escape($start))
    $ends = [regex]::Matches($existing, [regex]::Escape($end))
    if ($starts.Count -ne $ends.Count -or $starts.Count -gt 1 -or
        ($starts.Count -eq 1 -and $starts[0].Index -ge $ends[0].Index)) {
        throw "Invalid personal-brain markers; no entries installed: $file"
    }
    if ($starts.Count -eq 1) {
        $length = $ends[0].Index + $end.Length - $starts[0].Index
        $updated = $existing.Remove($starts[0].Index, $length).Insert($starts[0].Index, $block)
    } else {
        $separator = if ($existing.Length -gt 0) { "`n`n" } else { '' }
        $frontmatter = if (-not $exists -and $file.EndsWith('.instructions.md')) {
            "---`napplyTo: '**'`ndescription: 'Load shared context before every task.'`n---`n`n"
        } else { '' }
        $updated = $existing + $separator + $frontmatter + $block + "`n"
    }
    [pscustomobject]@{ Path = $file; Exists = $exists; Changed = $updated -cne $existing; Content = $updated }
}
foreach ($plan in $plans) {
    if (-not $plan.Changed) { Write-Output "Unchanged: $($plan.Path)"; continue }
    if (-not $PSCmdlet.ShouldProcess($plan.Path, 'Install managed context bootstrap')) { continue }
    New-Item -ItemType Directory -Path (Split-Path $plan.Path -Parent) -Force | Out-Null
    if ($plan.Exists) {
        $backup = $plan.Path + '.personal-brain.' + [guid]::NewGuid().ToString('N') + '.bak'
        Copy-Item -LiteralPath $plan.Path -Destination $backup
        Write-Output "Backup: $backup"
    }
    $temporary = $plan.Path + '.' + [guid]::NewGuid().ToString('N') + '.tmp'
    try {
        [IO.File]::WriteAllText($temporary, $plan.Content, [Text.UTF8Encoding]::new($false))
        Move-Item -LiteralPath $temporary -Destination $plan.Path -Force
    } finally {
        if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
    }
    Write-Output "Installed: $($plan.Path)"
}

# Register the repo's Pi ste-zh skill in Pi's settings.json when installing for pi.
if ('pi' -in $Tools) {
    $piDir = if ($nativeHome -and $env:PI_CODING_AGENT_DIR) { $env:PI_CODING_AGENT_DIR } else { Join-Path $UserHome '.pi/agent' }
    $skillFile = Join-Path $PSScriptRoot 'pi/skills/ste-zh/SKILL.md'
    if (Test-Path -LiteralPath $skillFile -PathType Leaf) {
        $skillDir = (Split-Path -Parent (Resolve-Path $skillFile).Path).Replace('\', '/')
        $settingsPath = Join-Path $piDir 'settings.json'
        $settingsExists = Test-Path -LiteralPath $settingsPath -PathType Leaf
        $settings = if ($settingsExists) {
            $raw = [IO.File]::ReadAllText($settingsPath)
            if ([string]::IsNullOrWhiteSpace($raw)) { @{} } else { $raw | ConvertFrom-Json -AsHashtable }
        } else { @{} }
        $entries = if ($settings.ContainsKey('skills') -and $null -ne $settings['skills']) { @($settings['skills']) } else { @() }
        $normalized = @($entries | ForEach-Object { ([string]$_).TrimStart('-').Replace('\', '/') })
        if ($skillDir -notin $normalized) {
            if ($PSCmdlet.ShouldProcess($settingsPath, 'Register Pi ste-zh skill')) {
                New-Item -ItemType Directory -Path $piDir -Force | Out-Null
                if ($settingsExists) {
                    $backup = $settingsPath + '.personal-brain.' + [guid]::NewGuid().ToString('N') + '.bak'
                    Copy-Item -LiteralPath $settingsPath -Destination $backup
                    Write-Output "Backup: $backup"
                }
                $settings['skills'] = @($entries + $skillDir)
                $json = ($settings | ConvertTo-Json -Depth 10) + "`n"
                $tmp = $settingsPath + '.' + [guid]::NewGuid().ToString('N') + '.tmp'
                try {
                    [IO.File]::WriteAllText($tmp, $json, [Text.UTF8Encoding]::new($false))
                    Move-Item -LiteralPath $tmp -Destination $settingsPath -Force
                } finally {
                    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp }
                }
                Write-Output "Registered Pi skill: $settingsPath"
            }
        } else {
            Write-Output "Unchanged Pi skill: $settingsPath"
        }
    }
}
