#!/bin/bash
# Construit dist/mousetrail_<version>_all.deb à partir de pyproject.toml.
set -euo pipefail
umask 022
cd "$(dirname "$0")"

version=$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
auteur=$(sed -n 's/.*name = "\(.*\)", email = "\(.*\)".*/\1 <\2>/p' pyproject.toml)

racine=$(mktemp -d)
trap 'rm -rf "$racine"' EXIT
chmod 755 "$racine"
mkdir -p "$racine"/{DEBIAN,usr/bin,usr/share/applications}

install -Dm644 -t "$racine/usr/lib/python3/dist-packages/mousetrail" src/mousetrail/*.py
install -Dm644 LICENSE "$racine/usr/share/doc/mousetrail/copyright"

cat > "$racine/usr/bin/mousetrail" <<'FIN'
#!/usr/bin/python3
from mousetrail.__main__ import main

main()
FIN
chmod 755 "$racine/usr/bin/mousetrail"

cat > "$racine/usr/share/applications/mousetrail.desktop" <<'FIN'
[Desktop Entry]
Type=Application
Name=Mousetrail
Comment=Traînée de souris
Exec=mousetrail
Icon=input-mouse
Categories=Utility;
FIN

cat > "$racine/DEBIAN/control" <<FIN
Package: mousetrail
Version: $version
Architecture: all
Maintainer: $auteur
Depends: python3, python3-pyqt6 | python3-pyqt5
Description: Traînée de souris pour Linux (session X11 avec compositeur)
FIN

mkdir -p dist
dpkg-deb --root-owner-group --build "$racine" "dist/mousetrail_${version}_all.deb"
