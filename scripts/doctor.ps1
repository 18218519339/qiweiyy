$ErrorActionPreference = "Stop"

try {
    Get-ChildItem Env: | Out-Null
    Write-Host "[OK] PowerShell environment variable table is readable."
    exit 0
}
catch {
    $message = $_ | Out-String

    if (
        $message -match "same key" -or
        $message -match "already been added" -or
        $message -match "Key in dictionary" -or
        $message -match "An item with the same key"
    ) {
        Write-Host "[ERROR] Duplicate Path/PATH environment variables detected in the current PowerShell session."
        Write-Host "        Open a fresh cmd.exe window and run scripts\doctor.cmd or scripts\start-*.cmd there."
        exit 1
    }

    Write-Host "[ERROR] Failed to inspect the current PowerShell environment."
    Write-Host "        $($_.Exception.Message)"
    exit 1
}
