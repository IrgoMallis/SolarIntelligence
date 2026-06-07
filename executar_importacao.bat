@echo off
echo ========================================
echo Importacao de Dados - SolarIntelligence
echo ========================================
echo.

cd /d "%~dp0"
cd src

python importar_dados.py

echo.
echo Pressione qualquer tecla para fechar...
pause > nul
