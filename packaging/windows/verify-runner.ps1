# Installs and removes Sift only on a fresh disposable GitHub-hosted runner.
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Only run this script on a disposable hosted CI runner.'
}
Set-Location "$PSScriptRoot/../.."
$env:SIFT_BUNDLE = Join-Path $env:LOCALAPPDATA 'Programs/Sift'
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
function Get-SiftStartup {
    Get-ItemPropertyValue -Path $runKey -Name Sift -ErrorAction SilentlyContinue
}
if ((Test-Path $env:SIFT_BUNDLE) -or (Get-SiftStartup)) {throw 'Expected a clean profile.'}
function Install-SiftPreview {
    $setup = Start-Process -FilePath 'artifacts/Sift-0.3.0-Setup.exe' -WindowStyle Hidden -ArgumentList '/S' -Wait -PassThru
    if ($setup.ExitCode -ne 0) {throw 'Setup failed'}
    if (-not (Test-Path "$env:SIFT_BUNDLE/Sift.exe")) {throw 'Missing launcher'}
    if (-not (Get-SiftStartup)) {throw 'Missing startup registration'}
}
Install-SiftPreview
$probe = Join-Path $env:SIFT_BUNDLE 'unrelated.txt'
Set-Content -LiteralPath $probe -Value 'must survive uninstallation'
Install-SiftPreview
$env:SIFT_TEST_LAUNCHER = '1'
node tests/smoke.mjs
if ($LASTEXITCODE) {throw 'Installed smoke test failed'}
$remove = Start-Process -FilePath "$env:SIFT_BUNDLE/Uninstall.exe" -WindowStyle Hidden -ArgumentList "/S _?=$env:SIFT_BUNDLE" -Wait -PassThru
if ($remove.ExitCode -ne 0 -or (Get-SiftStartup)) {throw 'Uninstall failed'}
if (Test-Path "$env:SIFT_BUNDLE/Sift.exe") {throw 'Launcher still installed'}
if (-not (Test-Path -LiteralPath $probe)) {throw 'Uninstaller removed unrelated files'}
