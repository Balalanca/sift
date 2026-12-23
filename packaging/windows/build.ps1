param([switch]$ReuseEngine)
$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot/../.."
$env:PYTHONPATH="backend"
$env:PYINSTALLER_CONFIG_DIR="$pwd/artifacts/pycache"
npm.cmd run build
if ($LASTEXITCODE) {throw 'Extension build failed'}
.venv/Scripts/python scripts/fetch_encoder.py
if ($LASTEXITCODE) {throw 'Encoder verification failed'}
if (-not $ReuseEngine) {
 # Avoid reusing a stale module archive across incremental builds.
 $work = "artifacts/v097/build-$([guid]::NewGuid())"
 .venv/Scripts/python -m PyInstaller --name Sift --windowed --onedir --paths backend --specpath artifacts --workpath $work --distpath artifacts/v097/dist --add-data "../backend/sift/starter.csv:sift" --collect-submodules ijson.backends --collect-binaries onnxruntime --exclude-module huggingface_hub --exclude-module pytest --exclude-module mypy --log-level WARN packaging/windows/launch.py
 if ($LASTEXITCODE) {throw 'Windows build failed'}
}
$destination = "artifacts/v097/dist/Sift"
if (-not (Test-Path "$destination/Sift.exe")) {throw 'Missing engine'}
.venv/Scripts/python packaging/windows/check_engine.py "$destination/Sift.exe"
if ($LASTEXITCODE) {throw 'Engine source check failed'}
New-Item -ItemType Directory -Force "$destination/extension","$destination/encoder/onnx" | Out-Null
.venv/Scripts/python scripts/build_wordnet.py
if ($LASTEXITCODE) {throw 'WordNet build failed'}
Copy-Item artifacts/wordnet.sqlite,artifacts/WORDNET-LICENSE.txt $destination -Force
Copy-Item packaging/windows/Setup.html $destination -Force
Copy-Item packaging/windows/native.json $destination -Force
Copy-Item extension/dist/* "$destination/extension" -Force
Copy-Item artifacts/encoder/onnx/model_quint8_avx2.onnx "$destination/encoder/onnx" -Force
Copy-Item artifacts/encoder/tokenizer.json "$destination/encoder" -Force
Copy-Item docs/INSTALLATION.md "$destination/START-HERE.txt" -Force
.venv/Scripts/python packaging/windows/notices.py $destination
if ($LASTEXITCODE) {throw 'Notice collection failed'}
.venv/Scripts/python packaging/windows/manifest.py
if ($LASTEXITCODE) {throw 'Uninstall manifest failed'}
.venv/Scripts/python -m zipfile -c artifacts/Sift-0.9.7.zip $destination
if ($LASTEXITCODE) {throw 'Archive creation failed'}
.venv/Scripts/python -m zipfile -t artifacts/Sift-0.9.7.zip
if ($LASTEXITCODE) {throw 'Archive verification failed'}
$compiler="artifacts/tools/nsis-3.13/Bin/makensis.exe"
if (Test-Path $compiler) {
 $env:NSISDIR=(Resolve-Path "artifacts/tools/nsis-3.13").Path
 & $compiler /V2 packaging/windows/setup.nsi
 if ($LASTEXITCODE) {throw 'Installer compilation failed'}
} else {Write-Warning 'Only the portable archive was built. NSIS 3.13 missing.'}
.venv/Scripts/python packaging/windows/release.py
if ($LASTEXITCODE) {throw 'Release verification failed'}
