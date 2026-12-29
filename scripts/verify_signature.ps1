param([Parameter(Mandatory=$true)][string]$Path)
# Windows PowerShell / .NET Framework. Validate signed OPC parts only.
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName WindowsBase
$file = Get-Item -LiteralPath $Path
if ($file.Extension -notin ".docx",".xlsx",".pptx" -or $file.Length -gt 20MB) { throw "Expected a local OOXML file up to 20 MiB." }
$package = [System.IO.Packaging.Package]::Open($file.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
try {
    $manager = [System.IO.Packaging.PackageDigitalSignatureManager]::new($package)
    $rows = foreach ($sig in $manager.Signatures) {
        $result = $sig.Verify()
        [pscustomobject]@{
            signature = $sig.SignaturePart.Uri.ToString()
            verification = $result.ToString()
            subject = if ($sig.Signer) {$sig.Signer.Subject} else {$null}
            signedParts = @($sig.SignedParts | ForEach-Object {$_.ToString()})
        }
    }
    [pscustomobject]@{
        sha256 = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
        signed = $manager.IsSigned
        certificateTrust = "not_checked"
        signatures = @($rows)
    } | ConvertTo-Json -Depth 6
} finally {
    $package.Close()
}
