# Drapia (nome provisório: Local Wardrobe)

Guarda-roupa digital e provador virtual: aplicação web que roda no próprio PC, sem enviar fotos para a nuvem. O escopo completo está em [PROJECT_SCOPE.md](PROJECT_SCOPE.md).

## Estado

Fase 0 (viabilidade técnica) em andamento. O que foi feito, o que falta e o próximo passo estão em [docs/SPEC.md](docs/SPEC.md). Veja também a [mudança de Android para web local](docs/adr/0002-app-web-local-no-pc.md).

## Usar

Abra `iniciar.bat`. Detalhes em [app/README.md](app/README.md).

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `app/` | Aplicação web local: servidor Python e página. |
| `android/` | Esqueleto do app Android. **Parado** desde o ADR 0002. |
| `experiments/` | Conversão de modelos, benchmarks e scripts da Fase 0. Nunca é dependência do APK. |
| `docs/` | ADRs (`docs/adr/`), plano da Fase 0, fichas de aparelhos (`docs/devices/`). |
| `fixtures/` | Imagens autorizadas e dados sintéticos. Fotos reais ficam fora do git. |

## Comandos (Android, parado)

Requer JDK 21 e Android SDK com a plataforma 37.

```bash
cd android
./gradlew assembleDebug      # gera app/build/outputs/apk/debug/app-debug.apk
./check-privacy.sh           # reprova o APK se pedir INTERNET ou permitir backup
./gradlew installDebug       # instala no aparelho conectado

../experiments/device-probe.sh   # Fase 0: grava a ficha do aparelho em docs/devices/
```
