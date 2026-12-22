"""Create service-specific self-signed leaf certificates inside the setup container."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def issue(name, host):
    path = Path("/state") / name
    path.mkdir(exist_ok=True)
    certificate = path / (name + ".crt")
    key = path / (name + ".key")
    if certificate.exists() and key.exists():
        current = x509.load_pem_x509_certificate(certificate.read_bytes())
        if current.not_valid_after_utc > datetime.now(UTC) + timedelta(days=14):
            return
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name(
        [
            x509.NameAttribute(x509.NameOID.ORGANIZATION_NAME, "LifeSync Local"),
            x509.NameAttribute(x509.NameOID.COMMON_NAME, host),
        ]
    )
    now = datetime.now(UTC)
    leaf = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(private.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False
        )
        .add_extension(
            x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),
            critical=False,
        )
        .sign(private, hashes.SHA256())
    )
    key.write_bytes(
        private.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    key.chmod(0o600)
    certificate.write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
    if name == "site":
        (path / "localhost.cer").write_bytes(
            leaf.public_bytes(serialization.Encoding.DER)
        )


for name, host in [("site", "localhost"), ("web", "web"), ("db", "db")]:
    issue(name, host)
