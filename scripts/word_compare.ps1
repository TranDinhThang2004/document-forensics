# Run only on the bundled synthetic DOCX files, in a private Word instance.
$ErrorActionPreference = 'Stop'
$base = (Resolve-Path "$PSScriptRoot/../person2").Path
$copy = Join-Path $env:TEMP ("control-" + [guid]::NewGuid() + ".docx")
$word = New-Object -ComObject Word.Application
try {
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $index = "$base/frontend/public/fixtures/week05"
    $rows = foreach ($case in (Get-Content "$index/index.json" -Raw -Encoding UTF8 | ConvertFrom-Json).fixtures) {
        $ref = Get-Content "$index/$($case.url)" -Raw -Encoding UTF8 | ConvertFrom-Json
        $dir = if ($case.id -eq 'appendix-page') {"$base/artifacts/week_05/multipage/pair"} else {"$base/data/week_01/fixtures"}
        $a=$null
        $b=$null
        $diff=$null
        try {
            foreach ($side in 'original','modified') {
                $path = Join-Path $dir $ref.documents.$side.name
                if ((Get-FileHash -LiteralPath $path).Hash -ne $ref.documents.$side.sha256) { throw "Input mismatch" }
                if ($side -eq 'original') {
                    $a = $word.Documents.Open($path,$false,$true,$false)
                } else {
                    if ($case.id -eq 'unchanged') {
                        Copy-Item -LiteralPath $path -Destination $copy
                        $path=$copy
                    }
                    $b = $word.Documents.Open($path,$false,$true,$false)
                }
            }
            $diff=$word.CompareDocuments($a,$b,2)
            [pscustomobject]@{case=$case.id; version=$word.Version; revisions=$diff.Revisions.Count}
        } finally {
            if ($null -ne $diff) {$diff.Close(0)}
            if ($null -ne $b) {$b.Close(0)}
            if ($null -ne $a) {$a.Close(0)}
        }
    }
    $rows | ConvertTo-Json | Set-Content "$PSScriptRoot/../outputs/word-comparison.json" -Encoding UTF8
    $rows
} finally {
    $word.Quit(0)
    if (Test-Path -LiteralPath $copy) {Remove-Item -LiteralPath $copy}
}
