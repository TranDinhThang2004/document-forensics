"""Verify only the signed PDF byte range using a temporary test certificate."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization.pkcs12 import (
    serialize_key_and_certificates,
)
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign import signers

from docforensics.formats import read_document


def test_offline_pdf_integrity(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Local test")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=1))
        .add_extension(
            x509.KeyUsage(True, True, False, False, False, False, False, False, False),
            critical=True,
        )
        .sign(key, hashes.SHA256())
    )
    bundle = tmp_path / "test.pfx"
    bundle.write_bytes(
        serialize_key_and_certificates(
            b"local", key, cert, None, serialization.NoEncryption()
        )
    )
    signer = signers.SimpleSigner.load_pkcs12(str(bundle))
    result = tmp_path / "signed.pdf"
    with (
        (Path(__file__).resolve().parents[1] / "fixtures/office/original.pdf").open(
            "rb"
        ) as source,
        result.open("wb") as out,
    ):
        signers.sign_pdf(
            IncrementalPdfFileWriter(source),
            signers.PdfSignatureMetadata(field_name="Sig"),
            signer=signer,
            output=out,
        )
    data = read_document(result)
    report = data["signature_check"]
    assert report["certificateTrust"] == "not_checked"
    assert report["signatures"][0]["verification"] == "Success"
    assert report["signatures"][0]["signedParts"] == ["ENTIRE_FILE"]
    assert data["counts"]["pdf_revision"] == 1
    raw = result.read_bytes()
    assert b"Author" in raw
    result.write_bytes(raw.replace(b"Author", b"Writer", 1))
    assert (
        read_document(result)["signature_check"]["signatures"][0]["verification"]
        == "InvalidSignature"
    )
