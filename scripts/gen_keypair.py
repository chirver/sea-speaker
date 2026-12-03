#!/usr/bin/env python3
"""Genera un par de claves Ed25519 para el sistema de licencias.

  - La clave PÚBLICA se pega en config.yaml -> licensing.public_key
    (va en los dispositivos; sirve para verificar licencias).
  - La clave PRIVADA se guarda EN SECRETO (solo el vendedor); sirve para
    firmar licencias con make_license.py. NUNCA la publiques ni la subas a git.

Uso:
    python3 scripts/gen_keypair.py
"""
import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def main() -> None:
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()

    priv_raw = priv.private_bytes(
        serialization.Encoding.Raw,
        serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    )
    pub_raw = pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)

    priv_b64 = base64.b64encode(priv_raw).decode()
    pub_b64 = base64.b64encode(pub_raw).decode()

    with open("vendor_private_key.txt", "w", encoding="utf-8") as fh:
        fh.write(priv_b64 + "\n")

    print("=== Par de claves generado ===\n")
    print("CLAVE PÚBLICA (pégala en config.yaml -> licensing.public_key):")
    print(f"  {pub_b64}\n")
    print("CLAVE PRIVADA (guárdala en secreto; se ha escrito en vendor_private_key.txt):")
    print(f"  {priv_b64}\n")
    print("⚠️  NO subas vendor_private_key.txt a git ni la compartas.")


if __name__ == "__main__":
    main()
