#!/usr/bin/env python3
"""Firma una licencia de packs de idioma (herramienta del VENDEDOR).

Requiere la clave privada (de gen_keypair.py). La licencia resultante se da al
cliente y se activa en su dispositivo (interfaz web -> Ajustes, o POST /api/license).

Ejemplos:
  # cliente con 3 idiomas, 1 año de validez
  python3 scripts/make_license.py \
      --customer "Hotel Mar S.L." \
      --languages es,en,ru \
      --days 365 \
      --private-key-file vendor_private_key.txt

  # todos los idiomas, sin caducidad
  python3 scripts/make_license.py --customer "Cliente VIP" --languages "*" \
      --private-key-file vendor_private_key.txt
"""
import argparse
import datetime as dt
import os
import sys

# Permite importar app.licensing ejecutando desde la raíz del proyecto.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.licensing import sign_license  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Genera una licencia firmada de SeaSpeaker")
    ap.add_argument("--customer", required=True, help="Nombre del cliente")
    ap.add_argument("--languages", required=True,
                    help="Códigos separados por coma (es,en,ru) o '*' para todos")
    ap.add_argument("--days", type=int, default=0,
                    help="Días de validez (0 = sin caducidad)")
    ap.add_argument("--private-key", help="Clave privada en base64")
    ap.add_argument("--private-key-file", help="Fichero con la clave privada")
    ap.add_argument("--out", help="Guardar la licencia en este fichero")
    args = ap.parse_args()

    if args.private_key:
        priv = args.private_key.strip()
    elif args.private_key_file:
        with open(args.private_key_file, "r", encoding="utf-8") as fh:
            priv = fh.read().strip()
    else:
        ap.error("Indica --private-key o --private-key-file")

    langs = ["*"] if args.languages.strip() == "*" else \
        [c.strip() for c in args.languages.split(",") if c.strip()]

    payload = {
        "customer": args.customer,
        "languages": langs,
        "issued": dt.date.today().isoformat(),
    }
    if args.days > 0:
        payload["expires"] = (dt.date.today() + dt.timedelta(days=args.days)).isoformat()

    license_str = sign_license(payload, priv)

    print("=== Licencia generada ===")
    print(f"Cliente : {args.customer}")
    print(f"Idiomas : {', '.join(langs)}")
    print(f"Caduca  : {payload.get('expires', 'nunca')}")
    print("\nClave de licencia (dásela al cliente):\n")
    print(license_str)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(license_str + "\n")
        print(f"\nGuardada en {args.out}")


if __name__ == "__main__":
    main()
