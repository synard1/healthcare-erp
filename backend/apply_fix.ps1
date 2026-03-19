# PowerShell script to fix datetime imports

Get-ChildItem -Path "E:\Project\docker\hospital-erp-base\backend\app" -Filter "*.py" -Recurse | ForEach-Object {
    $content = Get-Content $_.FullName -Raw

    # Pattern: from typing import ... date, datetime ... or from typing import ... datetime, date ...
    # This regex captures the import line and captures the date/detime references
    $original = $content

    # Remove date and datetime from typing imports
    $content = $content -replace 'from typing import ([^(\r\n)]*)(date|datetime)([^(\r\n)]*)', 'from typing import $1$3'

    # Clean up any leftover comma mess (multiple commas, trailing commas)
    $content = $content -replace 'from typing import\s*,', 'from typing import'
    $content = $content -replace 'from typing import\s+$', ''

    # Add datetime import if needed
    $needsDate = $original -match '\bdate\b'
    $needsDateTime = $original -match '\bdatetime\b'

    if ($needsDate -or $needsDateTime) {
        $types = @()
        if ($needsDate) { $types += 'date' }
        if ($needsDateTime) { $types += 'datetime' }
        $datetimeImport = "from datetime import $($types -join ', ')`n"

        # Insert after the first import or at the top
        $lines = $content -split "`n"
        $insertIndex = 0

        # Find where to insert (after standard library imports, before typing imports)
        for ($i=0; $i -lt $lines.Count; $i++) {
            $line = $lines[$i]
            if ($line -match '^from typing import') {
                $insertIndex = $i
                break
            }
            if ($line -match '^import ' -and $insertIndex -eq 0) {
                $insertIndex = $i + 1
            }
        }

        $lines = $lines[0..($insertIndex-1)] + @($datetimeImport) + $lines[$insertIndex..($lines.Count-1)]
        $content = $lines -join "`n"
    }

    # Remove duplicate lines
    $uniqueLines = @()
    $seen = @{}
    foreach ($line in $content -split "`n") {
        if (-not $seen.ContainsKey($line)) {
            $seen[$line] = $true
            $uniqueLines += $line
        }
    }
    $content = $uniqueLines -join "`n"

    # Only save if changed
    if ($content -ne $original) {
        $content | Set-Content $_.FullName -Encoding UTF8
        Write-Host "Fixed: $($_.FullName.Replace('E:\Project\docker\hospital-erp-base\backend\', ''))"
    }
}

Write-Host "`nDone! Rebuild Docker containers: docker-compose build && docker-compose up -d"
