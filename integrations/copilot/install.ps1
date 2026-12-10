[CmdletBinding(SupportsShouldProcess)]
param()
$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot '..\install.ps1'
if ($WhatIfPreference) {
    & $installer -Tools copilot -WhatIf
    return
}
if (-not $PSCmdlet.ShouldProcess('Copilot', 'Register native brain skill and install global bootstrap')) { return }
& copilot skill add (Join-Path $PSScriptRoot 'skills')
if ($LASTEXITCODE -ne 0) { throw 'Native skill registration failed.' }
& $installer -Tools copilot
