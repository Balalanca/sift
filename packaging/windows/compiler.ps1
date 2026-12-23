$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot/../.."
New-Item -ItemType Directory -Force artifacts/tools | Out-Null
$archive = 'artifacts/tools/nsis-3.13.zip'
$mirrors = 'downloads.sourceforge.net','deac-fra.dl.sourceforge.net','netix.dl.sourceforge.net','deac-riga.dl.sourceforge.net'
$verified = $false
foreach ($mirror in $mirrors) {
    & curl.exe --fail --silent --show-error --location --proto '=https' --max-time 60 --max-filesize 3000000 --output $archive "https://$mirror/project/nsis/NSIS%203/3.13/nsis-3.13.zip"
    if ($LASTEXITCODE) {continue}
    $actual = (Get-FileHash $archive -Algorithm SHA256).Hash
    if ($actual -eq 'ba63dffc4410ee89193e1cb5a41989991bd77c61068da17e3156d136b7b0b3d8') {
        $verified = $true
        break
    }
    Write-Warning "Rejected NSIS download from $mirror with SHA256 $actual"
}
if (-not $verified) {throw 'No verified NSIS download available'}
Expand-Archive -LiteralPath $archive -DestinationPath artifacts/tools -Force
