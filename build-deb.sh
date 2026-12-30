#!/bin/bash
# Build dist/mousetrail_<version>_all.deb from pyproject.toml.
set -euo pipefail
umask 022
cd "$(dirname "$0")"

version=$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
author=$(sed -n 's/.*name = "\(.*\)", email = "\(.*\)".*/\1 <\2>/p' pyproject.toml)

root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
chmod 755 "$root"
mkdir -p "$root"/{DEBIAN,usr/bin}

install -Dm644 -t "$root/usr/lib/python3/dist-packages/mousetrail" src/mousetrail/{*.py,*.desktop}
# Read by importlib.metadata for the About dialog.
info="$root/usr/lib/python3/dist-packages/mousetrail-$version.dist-info"
mkdir "$info"
printf 'Metadata-Version: 2.1\nName: mousetrail\nVersion: %s\n' "$version" > "$info/METADATA"
install -Dm644 -t "$root/usr/share/applications" src/mousetrail/mousetrail.desktop
install -Dm644 LICENSE "$root/usr/share/doc/mousetrail/copyright"

cat > "$root/usr/bin/mousetrail" <<'EOF'
#!/usr/bin/python3
from mousetrail.__main__ import main

main()
EOF
chmod 755 "$root/usr/bin/mousetrail"

cat > "$root/DEBIAN/control" <<EOF
Package: mousetrail
Version: $version
Architecture: all
Maintainer: $author
Depends: python3, python3-pyqt6 | python3-pyqt5, x11-utils
Description: Mouse trail for Linux (X11 session with a compositor)
EOF

mkdir -p dist
dpkg-deb --root-owner-group --build "$root" "dist/mousetrail_${version}_all.deb"
