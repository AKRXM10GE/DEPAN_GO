"""Generate an RSA 2048-bit keypair (PEM) outside Git for RS256 JWT signing/verification."""
import argparse
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_keypair(output_dir: Path, *, force: bool = False) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    private_path = output_dir / "jwt-private.pem"
    public_path = output_dir / "jwt-public.pem"

    if not force and (private_path.exists() or public_path.exists()):
        raise FileExistsError(
            f"Keys already exist in {output_dir}. Pass --force to overwrite."
        )

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    private_path.write_bytes(private_pem)
    public_path.write_bytes(public_pem)
    return private_path, public_path


def main():
    default_dir = Path(__file__).resolve().parent.parent / ".keys"
    parser = argparse.ArgumentParser(description="Generate RSA keys for DepanneGo RS256 JWTs.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=default_dir,
        help="Directory where jwt-private.pem and jwt-public.pem will be written.",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing key files.")
    args = parser.parse_args()

    priv, pub = generate_keypair(args.output_dir, force=args.force)
    print(f"Private key: {priv}")
    print(f"Public key : {pub}")


if __name__ == "__main__":
    main()
