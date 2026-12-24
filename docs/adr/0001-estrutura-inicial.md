# ADR 0001: Estrutura inicial do repositório e do app

- Status: aceito (provisório até o gate da Fase 0)
- Data: 2026-12-15

## Contexto

O PROJECT_SCOPE.md §6 pede um monólito modular Android em Kotlin e Compose, sem modularização Gradle excessiva antes da prova de conceito, e §8 pede armazenamento privado sem backup em nuvem involuntário.

## Decisão

- Repositório com `android/`, `experiments/`, `docs/`, `fixtures/`, como no §6.
- Um único módulo Gradle `:app`. Camadas (UI, domínio, repositórios/motor) começam como pacotes. Separar em módulos só quando um limite real aparecer, por exemplo o runtime do motor.
- Versões fixadas em `android/gradle/libs.versions.toml`: Gradle 9.9.1, AGP 9.5.1 (Kotlin embutido), Kotlin 2.4.21, Compose BOM 2026.09.00.
- `applicationId` e namespace `app.drapia`. Trocar antes de qualquer publicação se o nome final mudar.
- `minSdk 29` (Android 10), `compileSdk`/`targetSdk 37`. O mínimo é provisório: a Fase 0 pode subi-lo conforme o runtime de inferência escolhido.
- Sem permissão `INTERNET` e com `allowBackup=false`. `android/check-privacy.sh` falha o APK que violar qualquer um dos dois. A permissão `INTERNET` entra só com um ADR na Fase 4 (importador) ou no download de modelos.

## Consequências

- Nada de Room, navegação ou injeção de dependência ainda. Entram na Fase 1, depois do gate da Fase 0.
- Experimentos Python ficam em `experiments/` com ambiente próprio (`uv`) e não podem ser exigidos pelo build do APK.
