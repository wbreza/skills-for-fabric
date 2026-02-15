@echo off
REM Wrapper to run testFabricSkills.ps1 from the command line
powershell -ExecutionPolicy Bypass -File "%~dp0testFabricSkills.ps1" %*
