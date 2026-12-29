#!/bin/sh
# The city as plain files, for ordinary web hosting (Apache or LiteSpeed) with no server of its own and no live feeds:
#   tools/pack-static.sh [https://chicago.example.org]      makes release/<city>-site.zip; unzip it in the site's web folder
set -e
cd "$(dirname "$0")/.."; . tools/city.sh; URL=${1%/}
[ -f "$TILES/meta.json" ] && [ "$(tiles_city)" = "$CITY" ] || { echo "no baked $CITY in $TILES; run npm run bake"; exit 1; }
O=release/$CITY-site; rm -rf "$O" "$O.zip" release/static-dist; mkdir -p release
VITE_STATIC=1 npx vite build --config web/vite.config.ts --outDir "$(pwd)/release/static-dist" --emptyOutDir --logLevel warn
[ -f release/static-dist/index.html ] || { echo "the page was not built"; exit 1; }
mv release/static-dist "$O"
sed "s#%PUBLIC_URL%#$URL#g" "$O/index.html" > "$O/index.new" && mv "$O/index.new" "$O/index.html"
rm -rf "$O/city"; cp -R "$TILES" "$O/city"; find "$O" -name .DS_Store -exec rm -f {} +
# a file kept both ways needs only its compressed copy, but plain JSON is small and stays as a fallback
cp LICENSE "$O/LICENSE.txt"
[ -f "$O/media/social.jpg" ] || [ ! -f "docs/media/$CITY-cover.jpg" ] || { mkdir -p "$O/media"; cp "docs/media/$CITY-cover.jpg" "$O/media/social.jpg"; }
cat > "$O/.htaccess" <<'H'
# Map tiles are stored compressed: x.bin is answered with x.bin.gz
Options -Indexes
DirectoryIndex index.html
AddType application/octet-stream .bin
<IfModule mod_rewrite.c>
RewriteEngine On
RewriteCond %{HTTPS} !=on
RewriteCond %{HTTP:X-Forwarded-Proto} !=https
RewriteCond %{HTTP_HOST} !^(localhost|127\.)
RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]
RewriteCond %{REQUEST_FILENAME} !-f
RewriteCond %{REQUEST_FILENAME}.gz -f
RewriteRule ^(city/.+\.bin)$ $1.gz [L,E=no-gzip:1]
</IfModule>
<FilesMatch "\.bin\.gz$">
ForceType application/octet-stream
<IfModule mod_headers.c>
Header set Content-Encoding gzip
Header set Cache-Control "public, max-age=31536000, immutable"
</IfModule>
</FilesMatch>
<IfModule mod_mime.c>
RemoveEncoding .gz
RemoveType .gz
</IfModule>
<IfModule mod_headers.c>
Header set X-Content-Type-Options nosniff
Header set Referrer-Policy strict-origin-when-cross-origin
</IfModule>
H
(cd "$O" && zip -qr "../$CITY-site.zip" .)
echo "ready: release/$CITY-site.zip ($(du -h "release/$CITY-site.zip" | cut -f1 | tr -d ' '), $(find "$O" -type f | wc -l | tr -d ' ') files)"
