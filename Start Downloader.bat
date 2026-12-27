@echo off
rem Opens the downloader without a black console window.
where pythonw >nul 2>nul && (start "" pythonw "%~dp0youtube_downloader.pyw" & exit /b)
where pyw >nul 2>nul && (start "" pyw "%~dp0youtube_downloader.pyw" & exit /b)
start "" python "%~dp0youtube_downloader.pyw"
