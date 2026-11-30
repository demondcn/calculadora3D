# Ejecutar desde PowerShell: .\build.ps1
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $taskPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $taskPython)) {
        throw 'Primero crea el entorno: py -3.12 -m venv .venv'
    }
    & $taskPython -m pip install -r requirements-build.txt
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
    & $taskPython -m unittest discover -v
    if ($LASTEXITCODE -ne 0) { throw 'Las pruebas no pasaron; no se generó el ejecutable.' }
    & $taskPython -m PyInstaller --noconfirm --clean --onefile --windowed --name CalculadoraCostos3D --icon assets\app.ico main.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller no pudo generar el ejecutable.' }
    Write-Host 'Listo: dist\CalculadoraCostos3D.exe'
}
finally {
    Pop-Location
}
