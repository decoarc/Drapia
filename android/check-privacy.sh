#!/usr/bin/env bash
# Reprova o APK se ele violar as regras de privacidade do PROJECT_SCOPE.md §8:
#   - sem permissão INTERNET (até a Fase 4 decidir o contrário, em ADR);
#   - android:allowBackup=false (fotos corporais fora do backup em nuvem).
# Uso: ./check-privacy.sh [caminho.apk]   (padrão: APK debug)
set -euo pipefail
apk="${1:-$(dirname "$0")/app/build/outputs/apk/debug/app-debug.apk}"
sdk="${ANDROID_HOME:-${LOCALAPPDATA:-$HOME/AppData/Local}/Android/Sdk}"
aapt2="$(ls -d "$sdk"/build-tools/*/ | sort -V | tail -1)aapt2"

perms="$("$aapt2" dump permissions "$apk")"
manifest="$("$aapt2" dump xmltree "$apk" --file AndroidManifest.xml)"
fail=0
if grep -q "android.permission.INTERNET" <<<"$perms"; then
  echo "FALHA: APK pede android.permission.INTERNET"; fail=1
fi
if ! grep -q "allowBackup(0x01010280)=false" <<<"$manifest"; then
  echo "FALHA: android:allowBackup não está false"; fail=1
fi
[ "$fail" = 0 ] && echo "OK: $apk sem INTERNET e com allowBackup=false"
exit "$fail"
