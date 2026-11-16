@echo off
rem Lanceur de la commande sentiment : il appelle le Python embarque de son propre dossier,
rem jamais un autre Python de la machine.
"%~dp0python\python.exe" -m sentiment_app %*
exit /b %ERRORLEVEL%
