# Shared helpers for Super Web Scrapper PowerShell scripts.
# Dot-source from other scripts:  . "$PSScriptRoot\_ps_util.ps1"

function Get-PythonLauncher {
    if (Get-Command python -ErrorAction SilentlyContinue) { return "python" }
    if (Get-Command py -ErrorAction SilentlyContinue) { return "py" }
    throw "Python not found. Install from https://www.python.org/downloads/ and enable 'Add to PATH', or install the Windows 'py' launcher."
}
