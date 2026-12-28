param([string]$Root="G:\Atelier",[string]$Library="E:\AI\models")
$ErrorActionPreference='Stop'
$repo=(Resolve-Path "$PSScriptRoot\..").Path
$bin="$Root\bin"
New-Item -ItemType Directory -Path $bin -Force|Out-Null
@"
@echo off
setlocal
set "ATELIER_HOME=$Root"
set "ATELIER_LIBRARY=$Library"
"$Root\env\Scripts\python.exe" "$repo\atelier.py" %*
exit /b %errorlevel%
"@|Set-Content "$bin\atelier.cmd" -Encoding ascii
$marker='<!-- local-atelier -->'
$guide=@"

$marker
## Local content creation

For image, video, 3D, texture, VFX, original music and sound work, consider the local RTX 4090 setup first across projects. Respect the requested tool, project requirements and applicable content rules. Use the local-atelier skill or read "$repo\agents\local-atelier\SKILL.md". Run "$bin\atelier.cmd" doctor to check readiness. The server starts on demand. Keep prompts and unpublished inputs private. Review the actual result before integration and use each project's own release process.
<!-- /local-atelier -->
"@
foreach($agent in '.codex','.claude','.gemini'){
    if (!(Test-Path "$HOME\$agent")) {continue}
    $doc=switch ($agent){'.codex' {'AGENTS.md'} '.claude' {'CLAUDE.md'} '.gemini' {'GEMINI.md'}}
    $file=Join-Path "$HOME\$agent" $doc
    $target="$HOME\$agent\skills\local-atelier"
    New-Item -ItemType Directory -Force "$target\agents" |Out-Null
    (Get-Content -LiteralPath "$repo\agents\local-atelier\SKILL.md" -Raw).Replace("G:\Atelier", $Root) | Set-Content -LiteralPath "$target\SKILL.md" -Encoding utf8
    Copy-Item -LiteralPath "$repo\agents\local-atelier\agents\openai.yaml" -Destination "$target\agents\openai.yaml"
    if (!(Test-Path $file) -or !(Select-String -LiteralPath $file -Pattern $marker -SimpleMatch -Quiet)) {
        Add-Content -LiteralPath $file -Value $guide -Encoding utf8
    }
    Write-Host "Installed $agent skill and guide"
}
