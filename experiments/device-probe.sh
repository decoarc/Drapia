#!/usr/bin/env bash
# Fase 0, passo 1: registra aparelho, SoC, RAM, Android e aceleradores do celular conectado via adb.
# Uso: ./experiments/device-probe.sh  → grava docs/devices/<modelo>.md
set -euo pipefail
adb get-state >/dev/null 2>&1 || { echo "Nenhum aparelho no adb. Ative a depuração USB e rode 'adb devices'." >&2; exit 1; }
p() { adb shell getprop "$1" | tr -d '\r'; }
if [ "$(p ro.kernel.qemu)$(p ro.boot.qemu)" != "" ] && [ "${1:-}" != "--emulador" ]; then
  echo "Isto é um emulador: a ficha não vale como evidência da Fase 0 (PROJECT_SCOPE.md §9). Use --emulador só para testar o script; nada é gravado." >&2; exit 2
fi
model="$(p ro.product.model)"
if [ "${1:-}" = "--emulador" ]; then
  out="$(mktemp)"
else
  out="$(dirname "$0")/../docs/devices/$(tr ' /' '__' <<<"$model").md"
  mkdir -p "$(dirname "$out")"
fi
{
  echo "# $(p ro.product.manufacturer) $model"
  echo
  echo "Coletado em $(date -u +%Y-%m-%dT%H:%MZ) por experiments/device-probe.sh."
  echo
  echo "| Campo | Valor |"
  echo "|---|---|"
  echo "| Android | $(p ro.build.version.release) (API $(p ro.build.version.sdk)) |"
  echo "| SoC | $(p ro.soc.manufacturer) $(p ro.soc.model) / $(p ro.board.platform) |"
  echo "| ABIs | $(p ro.product.cpu.abilist) |"
  echo "| RAM total | $(adb shell 'grep MemTotal /proc/meminfo' | tr -d '\r' | awk '{printf "%.1f GB", $2/1048576}') |"
  echo "| GPU (EGL) | $(p ro.hardware.egl) |"
  echo "| Vulkan | $(p ro.hardware.vulkan) |"
  echo "| NNAPI/NPU (vendor) | $(adb shell 'ls /vendor/lib64 2>/dev/null' | tr -d '\r' | grep -iE 'qnn|htp|hexagon|neuron|apu|npu|eden' | head -5 | paste -sd ' ' - || true) |"
  echo "| Armazenamento livre /data | $(adb shell 'df -h /data' | tr -d '\r' | awk 'NR==2{print $4}') |"
} >"$out"
echo "Gravado: $out"; cat "$out"
