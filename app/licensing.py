"""Sistema de licencias de packs con verificación OFFLINE (Ed25519).

Modelo de negocio "cobrar por idioma":
  - El VENDEDOR tiene una clave privada (secreta) y firma licencias que
    enumeran los idiomas que el cliente ha pagado (scripts/make_license.py).
  - El DISPOSITIVO (Raspberry) lleva solo la clave PÚBLICA (en config.yaml) y
    verifica la firma sin conexión. No se puede falsificar sin la clave privada.

Formato de una licencia (texto en una línea):
    SEASPK1.<payload_b64url>.<firma_b64url>

payload = JSON:
    {
      "customer": "Cliente S.L.",
      "languages": ["es","en","ru"],   # códigos de pack permitidos ("*" = todos)
      "issued":  "2026-12-03",
      "expires": "2027-12-03"           # opcional (null = sin caducidad)
    }
"""
from __future__ import annotations

import base64
import datetime as _dt
import json
import os
from dataclasses import dataclass
from typing import List, Optional

PREFIX = "SEASPK1"


# --------------------------------------------------------------------------- #
# Utilidades base64url
# --------------------------------------------------------------------------- #
def _b64e(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64d(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


# --------------------------------------------------------------------------- #
# Resultado de verificación
# --------------------------------------------------------------------------- #
@dataclass
class LicenseInfo:
    valid: bool
    reason: str = ""
    customer: str = ""
    languages: List[str] = None          # type: ignore
    expires: Optional[str] = None

    def allows(self, code: str) -> bool:
        if not self.valid:
            return False
        langs = self.languages or []
        return "*" in langs or code in langs


# --------------------------------------------------------------------------- #
# Firma (lado vendedor) y verificación (lado dispositivo)
# --------------------------------------------------------------------------- #
def sign_license(payload: dict, private_key_b64: str) -> str:
    """Genera una licencia firmada. Usado por scripts/make_license.py."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    priv = Ed25519PrivateKey.from_private_bytes(base64.b64decode(private_key_b64))
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    sig = priv.sign(payload_bytes)
    return f"{PREFIX}.{_b64e(payload_bytes)}.{_b64e(sig)}"


def verify_license(license_str: str, public_key_b64: str) -> LicenseInfo:
    """Verifica una licencia con la clave pública. Nunca lanza excepción."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    try:
        parts = (license_str or "").strip().split(".")
        if len(parts) != 3 or parts[0] != PREFIX:
            return LicenseInfo(False, "Formato de licencia no válido")

        payload_bytes = _b64d(parts[1])
        sig = _b64d(parts[2])

        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64))
        try:
            pub.verify(sig, payload_bytes)
        except InvalidSignature:
            return LicenseInfo(False, "Firma inválida")

        payload = json.loads(payload_bytes.decode())
        expires = payload.get("expires")
        if expires:
            try:
                exp = _dt.date.fromisoformat(expires)
                if _dt.date.today() > exp:
                    return LicenseInfo(False, f"Licencia caducada ({expires})")
            except ValueError:
                return LicenseInfo(False, "Fecha de caducidad no válida")

        return LicenseInfo(
            valid=True,
            customer=payload.get("customer", ""),
            languages=list(payload.get("languages", [])),
            expires=expires,
        )
    except Exception as exc:  # noqa: BLE001
        return LicenseInfo(False, f"Error al leer la licencia: {exc}")


# --------------------------------------------------------------------------- #
# Almacén de la licencia activada en el dispositivo
# --------------------------------------------------------------------------- #
def _license_path(settings) -> str:
    base = os.path.dirname(os.path.dirname(__file__))
    lf = settings.license_file or "license.key"
    return lf if os.path.isabs(lf) else os.path.join(base, lf)


def load_active(settings) -> LicenseInfo:
    """Carga y verifica la licencia guardada en disco (si la hay)."""
    if not settings.licensing_enabled:
        # Licencias desactivadas: todo permitido.
        return LicenseInfo(True, "Licencias desactivadas", languages=["*"])
    path = _license_path(settings)
    if not os.path.exists(path):
        return LicenseInfo(False, "Sin licencia activada", languages=[])
    with open(path, "r", encoding="utf-8") as fh:
        return verify_license(fh.read(), settings.public_key)


def activate(settings, license_str: str) -> LicenseInfo:
    """Verifica y, si es válida, guarda la licencia en disco."""
    info = verify_license(license_str, settings.public_key)
    if info.valid:
        with open(_license_path(settings), "w", encoding="utf-8") as fh:
            fh.write(license_str.strip() + "\n")
    return info
