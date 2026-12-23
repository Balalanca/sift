$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot/../.."
New-Item -ItemType Directory -Force artifacts/tools | Out-Null
$archive = 'artifacts/tools/nsis-3.13.zip'
Invoke-WebRequest -Uri 'https://downloads.sourceforge.net/project/nsis/NSIS%203/3.13/nsis-3.13.zip' -OutFile $archive
if ((Get-FileHash $archive -Algorithm SHA256).Hash -ne 'ba63dffc4410ee89193e1cb5a41989991bd77c61068da17e3156d136b7b0b3d8') { throw 'NSIS checksum mismatch' }
Expand-Archive -LiteralPath $archive -DestinationPath artifacts/tools -Force
