@echo off
REM Inicializa o cliente de estação do ScanBars neste PC.
REM Uso: iniciar-estacao.bat [URL_DO_SERVIDOR] [NOME_DA_ESTACAO]
REM Exemplo: iniciar-estacao.bat http://192.168.0.10:5000 "PC do Caixa"
set SERVER=%1
if "%SERVER%"=="" set SERVER=http://127.0.0.1:5000
set NOME=%2
if "%NOME%"=="" set NOME=%COMPUTERNAME%
"%~dp0scanbars-estacao.exe" "%SERVER%" --name "%NOME%"
pause
