# Test the installer payload and manifest without changing Windows integration.
param([switch]$Upgrade)
$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot/../.."
$env:NSISDIR=(Resolve-Path 'artifacts/tools/nsis-3.13').Path
$folder=(New-Item -ItemType Directory -Path "artifacts/v097/check-$([guid]::NewGuid())").FullName
if ($folder.Contains('$')) {throw 'Use a build path without dollar signs'}
& "$env:NSISDIR/Bin/makensis.exe" /V2 "/DSIFT_TEST_DIR=$folder" packaging/windows/setup.nsi
if ($LASTEXITCODE) {throw 'Test compilation failed'}
if ($Upgrade) {
 $prior = 'artifacts/Sift-0.2.0.zip'
 if ((Get-FileHash -LiteralPath $prior).Hash -ne '37b858be1887f3d7b75a4bbc1f679dce519db3a6f44ffde8394fd8a3e4073001') {throw 'Expected verified 0.2.0 archive'}
 .venv/Scripts/python -m zipfile -e $prior $folder
 if ($LASTEXITCODE) {throw 'Old archive extraction failed'}
 Rename-Item -LiteralPath "$folder/Sift" -NewName "payload"
 Set-Content -LiteralPath "$folder/payload/preserve.txt" -Value 'sentinel'
}
$install=Start-Process -FilePath "$folder/sandbox.exe" -WindowStyle Hidden -ArgumentList '/S' -Wait -PassThru
if ($install.ExitCode) {throw 'Test installation failed'}
$root=(Resolve-Path 'artifacts/v097/dist/Sift').Path
$files=Get-ChildItem -LiteralPath $root -File -Recurse
foreach ($file in $files) {
 $target=Join-Path "$folder/payload" $file.FullName.Substring($root.Length+1)
 if ((Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $file.FullName).Hash) {throw "Mismatch $target"}
}
if ($Upgrade) {
 if ((Get-Content -LiteralPath "$folder/payload/preserve.txt") -ne 'sentinel') {throw 'Upgrade damaged unrelated files'}
} else {
 Set-Content -LiteralPath "$folder/payload/preserve.txt" -Value 'sentinel'
}
$uninstall=Start-Process -FilePath "$folder/payload/Uninstall.exe" -WindowStyle Hidden -ArgumentList "/S _?=$folder\payload" -Wait -PassThru
if ($uninstall.ExitCode) {throw 'Test removal failed'}
$left=Get-ChildItem -LiteralPath "$folder/payload" -Recurse -Force
if (($left | Where-Object Name -NotIn 'preserve.txt','Uninstall.exe') -or (Get-Content -LiteralPath "$folder/payload/preserve.txt") -ne 'sentinel') {throw 'Unexpected files after removal'}
Write-Output "Verified $($files.Count) file hashes and removal with unrelated file preserved."
