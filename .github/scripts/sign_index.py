#!/usr/bin/env python3
"""Sign index.json into index.signed.json, the file Bludit downloads.

    INDEX_SIGNING_KEY=<base64 ed25519 secret key> \\
    INDEX_SIGNING_KEY_ECDSA=<PEM ECDSA P-256 secret key> \\
        python3 .github/scripts/sign_index.py published/index.json published/index.signed.json

The signed file is

    {"payload": base64, "signatures": [{"alg": "ed25519", "signature": base64},
                                       {"alg": "ecdsa-p256-sha256", "signature": base64}]}

Bludit verifies it with the PHP extension sodium (ed25519) or openssl (ecdsa),
whichever the host has, with the public keys it ships
(PLUGINS_DIRECTORY_PUBLIC_KEYS), before reading anything inside.

INDEX_SIGNING_KEY is the 64 bytes libsodium format, seed + public key, base64.
Only the openssl command line is used, no package is installed next to the keys.
"""

import base64
import json
import os
import subprocess
import sys
import tempfile

# ASN.1 prefix of a PKCS#8 Ed25519 private key, followed by the 32 bytes seed
PKCS8_PREFIX = bytes.fromhex("302e020100300506032b657004220420")


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 1
    source, target = sys.argv[1], sys.argv[2]

    secret = base64.b64decode(os.environ.get("INDEX_SIGNING_KEY", "").strip() or "AA==")
    if len(secret) != 64:
        print("INDEX_SIGNING_KEY is missing or is not an Ed25519 secret key.", file=sys.stderr)
        return 1
    seed, public_key = secret[:32], secret[32:]

    ecdsa_key = os.environ.get("INDEX_SIGNING_KEY_ECDSA", "").strip()
    if "PRIVATE KEY" not in ecdsa_key:
        print("INDEX_SIGNING_KEY_ECDSA is missing or is not a PEM secret key.", file=sys.stderr)
        return 1

    with open(source, "rb") as fh:
        payload = fh.read()

    with tempfile.TemporaryDirectory() as tmp:
        def private(name, data):
            path = os.path.join(tmp, name)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            return path

        def openssl(*args):
            return subprocess.run(["openssl", *args], check=True, capture_output=True).stdout

        ed_path = private("ed25519.der", PKCS8_PREFIX + seed)
        ec_path = private("ecdsa.pem", (ecdsa_key + "\n").encode())
        payload_path = private("payload", payload)

        ed_signature = openssl("pkeyutl", "-sign", "-rawin", "-keyform", "DER",
                               "-inkey", ed_path, "-in", payload_path)

        # The public key derived from the seed must be the one Bludit ships,
        # a wrong secret would publish an index every site refuses
        derived = openssl("pkey", "-inform", "DER", "-in", ed_path, "-pubout", "-outform", "DER")[-32:]
        if len(ed_signature) != 64 or derived != public_key:
            print("The signature could not be created with INDEX_SIGNING_KEY.", file=sys.stderr)
            return 1

        # Only P-256 is verified by Bludit, refuse another curve
        if b"prime256v1" not in openssl("pkey", "-in", ec_path, "-noout", "-text"):
            print("INDEX_SIGNING_KEY_ECDSA is not an ECDSA P-256 key.", file=sys.stderr)
            return 1
        ec_signature = openssl("dgst", "-sha256", "-sign", ec_path, payload_path)

        # Verify what was just signed, as Bludit will
        ec_public = private("ecdsa.pub", openssl("pkey", "-in", ec_path, "-pubout"))
        sig_path = private("ecdsa.sig", ec_signature)
        openssl("dgst", "-sha256", "-verify", ec_public, "-signature", sig_path, payload_path)
        ec_public_b64 = base64.b64encode(openssl("pkey", "-in", ec_path, "-pubout", "-outform", "DER")).decode()

    with open(target, "w") as fh:
        json.dump({
            "payload": base64.b64encode(payload).decode(),
            "signatures": [
                {"alg": "ed25519", "signature": base64.b64encode(ed_signature).decode()},
                {"alg": "ecdsa-p256-sha256", "signature": base64.b64encode(ec_signature).decode()},
            ],
        }, fh, indent=2)
        fh.write("\n")

    print("Signed %s into %s" % (source, target), file=sys.stderr)
    print("  ed25519           %s" % base64.b64encode(public_key).decode(), file=sys.stderr)
    print("  ecdsa-p256-sha256 %s" % ec_public_b64, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
