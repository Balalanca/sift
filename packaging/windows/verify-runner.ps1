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
# Exercise the exact installer copy routine only on the disposable hosted desktop.
$installerSource = Get-Content packaging/windows/setup.nsi -Raw
$copyRoutine = [regex]::Match($installerSource, '(?ms)^Function CopyFolderPath\r?\n.*?^FunctionEnd').Value
if (!$copyRoutine) { throw 'Missing folder copy routine' }
@"
Unicode true
RequestExecutionLevel user
SilentInstall silent
!include "WinMessages.nsh"
!include "LogicLib.nsh"
OutFile "clipboard-test.exe"
$copyRoutine
Section
 StrCpy `$INSTDIR "C:\Sift test # café"
 Call CopyFolderPath
SectionEnd
"@ | Set-Content artifacts/clipboard-test.nsi -Encoding utf8BOM
$env:NSISDIR=(Resolve-Path 'artifacts/tools/nsis-3.13').Path
& "$env:NSISDIR/Bin/makensis.exe" /V2 artifacts/clipboard-test.nsi
if ($LASTEXITCODE) {throw 'Failed to compile installer clipboard test'}
$copyTest = Start-Process -FilePath 'artifacts/clipboard-test.exe' -WindowStyle Hidden -Wait -PassThru
if ($copyTest.ExitCode -ne 0 -or (Get-Clipboard -Raw) -cne 'C:\Sift test # café\extension') {throw 'Incorrect extension folder copy'}
function Test-SiftRegistration([bool]$installed) {
    foreach ($vendor in 'Microsoft\Edge','Google\Chrome') {
        $key="HKEY_CURRENT_USER\Software\$vendor\NativeMessagingHosts\app.sift.engine"
        $path=[Microsoft.Win32.Registry]::GetValue($key, '', $null)
        if ($installed) {
            if ($path -ne (Join-Path $env:SIFT_BUNDLE 'native.json')) {throw 'Unexpected native host registration'}
            if (-not (Test-Path -LiteralPath $path)) {throw 'Missing native host manifest'}
        } elseif ($path) {throw 'Native host registration survived uninstall'}
    }
}
function Install-SiftPreview {
    $setup = Start-Process -FilePath 'artifacts/Sift-0.9.7-Setup.exe' -WindowStyle Hidden -ArgumentList '/S' -Wait -PassThru
    if ($setup.ExitCode -ne 0) {throw 'Setup failed'}
    if (-not (Test-Path "$env:SIFT_BUNDLE/Sift.exe")) {throw 'Missing launcher'}
    Test-SiftRegistration $true
    if ((Get-FileHash "$env:SIFT_BUNDLE/Setup.html").Hash -ne (Get-FileHash "packaging/windows/Setup.html").Hash) {throw 'Unexpected setup guide'}
    if (!(Test-Path "$env:APPDATA/Microsoft/Windows/Start Menu/Programs/Sift Setup.lnk")) {throw 'Missing setup shortcut'}
    $expected = '"' + (Join-Path $env:SIFT_BUNDLE 'Sift.exe') + '" --auto'
    if ((Get-SiftStartup) -ne $expected) {throw 'Incorrect startup registration'}
}
Install-SiftPreview
if ((Get-Clipboard -Raw) -cne 'C:\Sift test # café\extension') {throw 'Silent install changed clipboard'}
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

Test-SiftRegistration $false
if (Test-Path "$env:APPDATA/Microsoft/Windows/Start Menu/Programs/Sift Setup.lnk") {throw 'Setup shortcut was not removed'}
