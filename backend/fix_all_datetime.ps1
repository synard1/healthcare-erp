# Batch fix for all datetime imports in services and routers
$backendDir = "E:\Project\docker\hospital-erp-base\backend\app"

# Files to fix: services
$serviceFiles = @(
    "domain/departments/services.py",
    "domain/patients/services.py",
    "domain/products/services.py",
    "domain/rbac/services.py",
    "domain/rooms/services.py",
    "domain/shifts/services.py",
    "domain/staff/services.py",
    "domain/tariffs/services.py",
    "domain/tenants/services.py",
    "domain/users/services.py"
)

# Files to fix: routers
$routerFiles = @(
    "domain/departments/router.py",
    "domain/licenses/router.py",
    "domain/patients/router.py",
    "domain/products/router.py",
    "domain/rbac/router.py",
    "domain/rooms/router.py",
    "domain/shifts/router.py",
    "domain/staff/router.py",
    "domain/tariffs/router.py",
    "domain/tenants/router.py",
    "domain/users/router.py"
)

$allFiles = $serviceFiles + $routerFiles

foreach ($relPath in $allFiles) {
    $fullPath = Join-Path $backendDir $relPath
    if (Test-Path $fullPath) {
        $content = Get-Content $fullPath -Raw

        # Check if file uses date/datetime but doesn't import them
        if ($content -match '\b(date|datetime)\b' -and $content -notmatch 'from datetime import') {
            $newContent = $content -replace '^(import uuid|from typing import|from sqlalchemy import|from sqlalchemy\.ext\.asyncio import|from app\.)', "from datetime import date, datetime`n`$1"
            if ($newContent -ne $content) {
                $newContent | Set-Content $fullPath -Encoding UTF8
                Write-Host "Fixed: $relPath"
            }
        }
    } else {
        Write-Host "Not found: $relPath" -ForegroundColor Yellow
    }
}

Write-Host "`nDone! Rebuild Docker: docker-compose build --no-cache api"
