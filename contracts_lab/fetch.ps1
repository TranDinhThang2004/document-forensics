$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$index = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'sources.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$folder = Join-Path (Split-Path -Parent $PSScriptRoot) 'outputs\contracts\sources'
[void](New-Item -Path $folder -ItemType Directory -Force)
foreach ($item in $index.PSObject.Properties.Value) {
    $target = Join-Path $folder $item.file
    if (-not (Test-Path -LiteralPath $target)) {
        $temp = $target + '.' + [guid]::NewGuid().ToString() + '.part'
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $item.url -OutFile $temp -TimeoutSec 60
            if ((Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash -ne $item.sha256) {
                throw "Source has changed. Review before use: $($item.url)"
            }
            Move-Item -LiteralPath $temp -Destination $target
        } finally {
            if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
        }
    }
    if ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -ne $item.sha256) {
        throw "Local file mismatch: $target"
    }
    Write-Output "OK $($item.file)"
}
