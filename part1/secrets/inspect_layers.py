import json
import sys
import tarfile
from pathlib import Path

archive = sys.argv[1]
secret = Path("secret.txt").read_bytes().strip()

if not secret:
    raise SystemExit("Demo secret is empty")

matches = 0

with tarfile.open(archive, "r:*") as image:
    manifest = json.load(image.extractfile("manifest.json"))[0]

    config = image.extractfile(manifest["Config"]).read()

    print("===== IMAGE CONFIG =====")
    if secret in config:
        print("Secret found in image config")
        matches += 1
    else:
        print("Secret not found in image config")

    print("\n===== FILESYSTEM LAYERS =====")
    print("Total layers:", len(manifest["Layers"]))

    for index, layer in enumerate(manifest["Layers"], 1):
        print(f"\nLayer {index}: {layer}")

        with image.extractfile(layer) as stream:
            with tarfile.open(fileobj=stream, mode="r|*") as filesystem:
                for member in filesystem:
                    if ".wh.secret.txt" in member.name:
                        print("Deletion marker:", member.name)

                    if not member.isfile():
                        continue

                    with filesystem.extractfile(member) as file:
                        previous = b""

                        while chunk := file.read(1024 * 1024):
                            data = previous + chunk
                            position = data.find(secret)

                            if position != -1:
                                found = data[
                                    position:position + len(secret)
                                ]

                                print("SECRET FOUND!")
                                print("File:", member.name)
                                print("Recovered value:", found.decode())
                                matches += 1
                                break

                            previous = data[-(len(secret) - 1):]

print("\n===== RESULT =====")
print("Total secret matches:", matches)

if matches:
    print("RESULT: Secret exists inside the image")
else:
    print("RESULT: Secret was not found in the image")
