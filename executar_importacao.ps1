# Script PowerShell para executar importação de dados
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Importacao de Dados - SolarIntelligence" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Muda para o diretório do script
Set-Location $PSScriptRoot
Set-Location src

# Executa o script Python
python importar_dados.py

Write-Host ""
Write-Host "Pressione qualquer tecla para continuar..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
