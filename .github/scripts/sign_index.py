#!/usr/bin/env python3
"""Sign index.json into index.signed.json, the file Bludit downloads.

    INDEX_SIGNING_KEY=<base64 secret key> \\
        python3 .github/scripts/sign_index.py published/index.json published/index.signed.json

The signed file is {"alg": "ed25519", "payload": base64, "signature": base64},
Bludit verifies the signature of the payload with the public key it ships
(PLUGINS_DIRECTORY_PUBLIC_KEY) before reading anything inside. Ed25519 is
deterministic, the same index always gives the same signed file.

The secret key is the 64 bytes libsodium format, seed + public key, base64.
Only the openssl command line is used, no package is installed next to the key.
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

    with open(source, "rb") as fh:
        payload = fh.read()

    with tempfile.TemporaryDirectory() as tmp:
        key_path = os.path.join(tmp, "key.der")
        fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(PKCS8_PREFIX + seed)

        payload_path = os.path.join(tmp, "payload")
        with open(payload_path, "wb") as fh:
            fh.write(payload)

        signature = subprocess.run(
            ["openssl", "pkeyutl", "-sign", "-rawin", "-keyform", "DER",
             "-inkey", key_path, "-in", payload_path],
            check=True, capture_output=True).stdout

        # The public key derived from the seed must be the one Bludit ships,
        # a wrong secret would publish an index every site refuses
        derived = subprocess.run(
            ["openssl", "pkey", "-inform", "DER", "-in", key_path, "-pubout", "-outform", "DER"],
            check=True, capture_output=True).stdout[-32:]

    if len(signature) != 64 or derived != public_key:
        print("The signature could not be created with INDEX_SIGNING_KEY.", file=sys.stderr)
        return 1

    with open(target, "w") as fh:
        json.dump({
            "alg": "ed25519",
            "payload": base64.b64encode(payload).decode(),
            "signature": base64.b64encode(signature).decode(),
        }, fh, indent=2)
        fh.write("\n")

    print("Signed %s into %s, public key %s" % (source, target, base64.b64encode(public_key).decode()),
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
