# Installs and removes Sift only on a fresh disposable GitHub-hosted runner.
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Only run this script on a disposable hosted CI runner.'
}
Set-Location "$PSScriptRoot/../.."
$env:SIFT_BUNDLE = Join-Path $env:LOCALAPPDATA 'Programs/Sift'
$runKey = 'HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run'
function Get-SiftStartup {
    # A missing value is expected before setup and after removal.
    [Microsoft.Win32.Registry]::GetValue($runKey, 'Sift', $null)
}
if ((Test-Path $env:SIFT_BUNDLE) -or (Get-SiftStartup)) {throw 'Expected a clean profile.'}
function Install-SiftPreview {
    $setup = Start-Process -FilePath 'artifacts/Sift-0.5.1-Setup.exe' -WindowStyle Hidden -ArgumentList '/S' -Wait -PassThru
    if ($setup.ExitCode -ne 0) {throw 'Setup failed'}
    if (-not (Test-Path "$env:SIFT_BUNDLE/Sift.exe")) {throw 'Missing launcher'}
    $expected = '"' + (Join-Path $env:SIFT_BUNDLE 'Sift.exe') + '"'
    if ((Get-SiftStartup) -ne $expected) {throw 'Incorrect startup registration'}
}
Install-SiftPreview
$probe = Join-Path $env:SIFT_BUNDLE 'unrelated.txt'
Set-Content -LiteralPath $probe -Value 'must survive uninstallation'
Install-SiftPreview
$env:SIFT_TEST_LAUNCHER = '1'
node tests/smoke.mjs
if ($LASTEXITCODE) {throw 'Installed smoke test failed'}
$remove = Start-Process -FilePath "$env:SIFT_BUNDLE/Uninstall.exe" -WindowStyle Hidden -ArgumentList '/S' -Wait -PassThru
$deadline = [DateTime]::UtcNow.AddSeconds(60)
while ((Test-Path "$env:SIFT_BUNDLE/Uninstall.exe") -and [DateTime]::UtcNow -lt $deadline) {
    Start-Sleep -Milliseconds 250
}
if ($remove.ExitCode -ne 0 -or (Get-SiftStartup)) {throw 'Uninstall failed'}
if (Test-Path "$env:SIFT_BUNDLE/Uninstall.exe") {throw 'Uninstaller did not remove itself'}
if (Test-Path "$env:SIFT_BUNDLE/Sift.exe") {throw 'Launcher still installed'}
if (-not (Test-Path -LiteralPath $probe)) {throw 'Uninstaller removed unrelated files'}
