# Local Wardrobe — Escopo geral do projeto

**Versão:** 0.1 — proposta inicial | **Plataforma:** Android | **Nome:** provisório

> **Mudança de escopo (2026-12-24):** a plataforma passa a ser uma aplicação web local no PC, não mais um app Android. Onde este documento falar em celular, Android, APK ou Kotlin, vale o [ADR 0002](docs/adr/0002-app-web-local-no-pc.md). Os módulos F01 a F10 e os princípios de privacidade e custo zero continuam.

## 1. Visão

Criar uma aplicação de guarda-roupa digital, composição de conjuntos e provador virtual que execute todo o processamento visual no próprio celular. O usuário poderá cadastrar suas roupas, importar produtos de lojas, combinar peças próprias e desejadas, visualizar os conjuntos sobre suas fotografias e organizar suas compras. A evolução futura poderá incluir uma comunidade de moda e comércio por indicação, sem tornar o provador dependente de servidores.

## 2. Objetivos e princípios

- Local-first e offline-first: dados, fotos, modelos e resultados permanecem no aparelho por padrão.
- Zero custo de inferência remota: nenhuma API de IA, LLM, GPU cloud ou backend obrigatório na V1.
- Usar modelos pré-treinados quando necessário; não pressupor treinamento próprio. Manter alternativa geométrica sem IA generativa.
- Privacidade por design, portabilidade dos dados e independência de fornecedores.
- Validar a viabilidade do provador antes de desenvolver a plataforma completa.
- Internet opcional para importação de produtos, download inicial de modelos e compartilhamento escolhido pelo usuário. Offline após provisionamento dos recursos.

## 3. Escopo funcional da V1

| ID | Módulo | Requisitos |
|---|---|---|
| F01 | Perfil corporal | Cadastrar fotos de frente, lateral e costas; orientar enquadramento, iluminação e pose; permitir substituir e excluir fotos; calibrar pontos corporais quando necessário. |
| F02 | Guarda-roupa | Cadastrar, editar, excluir e pesquisar peças próprias; categorias, cores, marca, tamanho, imagens e notas. |
| F03 | Importador | Receber URL via colagem ou Android Share Sheet; tentar extrair nome, imagens, preço, moeda e loja; permitir preenchimento manual e importação de fotos. |
| F04 | Outfit Studio | Criar, editar, duplicar e salvar conjuntos misturando peças próprias e desejadas; ordenar camadas; adicionar título, ocasião e tags. |
| F05 | Provador | Aplicar uma peça à foto selecionada; evoluir para múltiplas peças e três vistas; apresentar progresso, cancelamento e erros; salvar resultados localmente. |
| F06 | Galeria | Consultar, comparar e excluir renderizações; reutilizar cache quando entradas e versão do motor coincidirem. |
| F07 | Coleções | Organizar conjuntos em coleções pessoais. |
| F08 | Wishlist e compras | Marcar peças desejadas/adquiridas; calcular custo conhecido total e custo restante; abrir links originais; sinalizar preços ausentes, antigos ou moedas diferentes. |
| F09 | Portabilidade | Exportar/importar backup versionado e conjuntos compartilháveis com imagens e links; excluir fotos corporais por padrão dos arquivos de compartilhamento. |
| F10 | Configurações | Gerenciar armazenamento, modelos instalados, privacidade e exclusão dos dados. |

### Fora da V1

Contas, autenticação remota, feed, seguidores, curtidas, comentários, remix público, sincronização cloud, afiliados, monitoramento automático de preços, pagamentos, iOS, simulação física precisa de tecido e recomendação de tamanho. Não implementar serviços remotos antecipadamente.

## 4. Fluxos principais

1. Perfil: fotografar/importar três vistas → validar qualidade → calibrar → salvar localmente.
2. Peça: fotografar ou compartilhar URL → extrair dados disponíveis → revisar → cadastrar como própria ou desejada.
3. Conjunto: selecionar peças → ordenar → calcular custos → salvar → experimentar vista escolhida → armazenar resultado.
4. Compartilhamento: selecionar conjunto → revisar conteúdo exportado → compartilhar arquivo pelo Android. O destinatário poderá importar e experimentar em suas próprias fotos.

## 5. Motor visual e hipóteses técnicas

O motor deve ser substituível. Avaliar FASHN VTON 1.5 (referência visual), Mobile-VTON (candidato móvel) e deformação geométrica 2D/2.5D (alternativa leve). Não assumir que exista porte Android pronto, que pesos estejam disponíveis ou que a licença permita redistribuição comercial. Verificar todos os componentes auxiliares.

- FASHN: https://github.com/fashn-AI/fashn-vton-1.5
- Mobile-VTON: https://github.com/tmllab/2026_CVPR_Mobile-VTON
- ExecuTorch: https://docs.pytorch.org/executorch/
- ONNX Runtime Mobile: https://onnxruntime.ai/docs/tutorials/mobile/

### Contrato conceitual

`VirtualTryOnEngine` expõe capacidades, preparação, geração cancelável e liberação de recursos. Entrada: foto corporal, vista, imagens das peças, categorias, ordem, parâmetros e versão do modelo. Saída: imagem, metadados, duração, avisos e status. Cada implementação declara categorias, resolução e hardware suportados. Não acoplar UI ao runtime.

Modo rápido geométrico e modo realista local são candidatos, não funcionalidades comprovadas. Começar por uma peça e uma vista. O suporte a três vistas exige validação independente; fotos frontais da roupa não revelam detalhes ocultos. Não prometer consistência angular, fidelidade de estampas, tamanho ou caimento físico. Marcar vistas indisponíveis ou aproximadas. A composição sequencial de peças pode modificar resultados anteriores.

## 6. Arquitetura proposta

Monólito modular Android, Kotlin e Jetpack Compose. Camadas UI → casos de uso/domínio → interfaces de repositório/motor → implementações locais. Room/SQLite para metadados; arquivos privados do app para imagens, modelos e cache. Coil para visualização; OpenCV/NDK apenas se necessário. Avaliar ExecuTorch, ONNX Runtime, QNN, Vulkan ou outros backends conforme compatibilidade medida. Python/PyTorch para experimentação e conversão no computador, não como dependência obrigatória do APK.

Estrutura inicial sugerida (evitar modularização Gradle excessiva antes da prova de conceito):

```text
project/
  android/       # aplicativo e testes
  experiments/   # conversão, benchmarks e protótipos
  docs/          # decisões, requisitos e resultados
  fixtures/      # imagens autorizadas e dados sintéticos
```

## 7. Modelo de dados conceitual

| Entidade | Conteúdo |
|---|---|
| BodyProfile / BodyPhoto | Perfil, vista, arquivo, calibração e versão |
| Garment / GarmentImage | Categoria, propriedade, atributos e imagens por ângulo |
| ProductSource | URL, loja, preço decimal, moeda, data de captura |
| Outfit / OutfitItem | Metadados, peças, ordem e posição |
| Collection / CollectionItem | Agrupamento de conjuntos |
| OutfitRender | Vista, entradas, versão do motor, arquivo e avisos |
| RenderJob | Estado, progresso, erro e cancelamento |
| ModelPackage | Versão, licença, checksum, tamanho e capacidades |

Usar UUIDs, migrações de schema, integridade referencial e valores monetários decimais ou em unidades menores. Wishlist pode ser derivada do estado da peça. Definir política de exclusão e dependências; não apagar arquivos ainda referenciados. Cache identificado por hash das entradas, parâmetros e versão do motor.

## 8. Requisitos não funcionais

- Testar em modo avião após instalação dos recursos; nenhuma transmissão de fotos ou telemetria obrigatória.
- Processar fora da thread de UI; controlar concorrência, memória, temperatura e bateria; lidar com interrupção e falta de espaço.
- Armazenamento privado, permissões mínimas, exclusão efetiva, política explícita de backup do Android (evitar backup cloud involuntário das fotos).
- Validar arquivos importados, limites de tamanho, MIME, caminhos e integridade de modelos; não executar código recebido. Evitar scraping que viole termos; respeitar direitos de imagens e licenças.
- Acessibilidade, estados vazios, recuperação de falhas e mensagens claras.
- Sem promessa de ajuste real de tamanho. Resultados são visualizações aproximadas.

## 9. Roadmap e gates

| Fase | Entrega | Gate |
|---|---|---|
| 0 | Viabilidade técnica | Pelo menos um motor VTON executado offline em Android físico; relatório de qualidade, memória, latência e licença. |
| 1 | Fundação | APK mínimo, navegação, persistência e testes de migração. |
| 2 | Perfil | Três fotos persistidas, calibradas e excluíveis. |
| 3 | Guarda-roupa | CRUD de peças e imagens funcionando offline. |
| 4 | Importador | URLs de lojas selecionadas e fallback manual; preços datados. |
| 5 | Outfit Studio | Conjuntos persistidos, coleções e custos corretos. |
| 6 | Provador | Uma peça/vista validada; expansão para conjuntos e três vistas somente após testes de qualidade. |
| 7 | Portabilidade | Exportação/importação com round-trip, validação e privacidade. |
| 8 | Release | Testes físicos, estabilidade, licenças e distribuição APK. |

### Fase 0 — primeira tarefa de desenvolvimento

- Identificar aparelho Android, SoC, RAM, versão do sistema e aceleradores.
- Fixar versões dos repositórios e verificar pesos/licenças.
- Executar referência desktop com imagens autorizadas e medir baseline.
- Escolher candidato e exportar operadores/modelos auxiliares; comparar saída com baseline.
- Criar harness Android mínimo: duas imagens → inferência → arquivo de saída; sem UI elaborada.
- Medir latência fria/quente, pico de memória do processo, tamanho dos modelos, falhas e comportamento térmico em dez execuções consecutivas.
- Testar modo avião e documentar hardware, versões, resolução, passos e quantização.
- Gate: PASS somente com execução física reproduzível e qualidade aceitável; caso contrário, registrar bloqueios e decidir otimização, modelo alternativo ou redução de escopo. Não declarar sucesso com teste desktop ou emulador.

Metas exploratórias (não benchmarks): resolução inicial 384×512 ou superior, até 30 s desejáveis e até 120 s toleráveis por imagem no protótipo, pico de memória desejável de até 2 GB, dez gerações sem crash. Revisar após baseline e conforme aparelho. Avaliar visualmente rosto, silhueta, cores, estampas, logotipos, artefatos e consistência entre vistas com conjunto de casos autorizado.

## 10. Custos e evolução

Infraestrutura recorrente obrigatória da V1: meta R$ 0/mês. Exclui desenvolvimento, energia, aparelhos, distribuição em lojas e manutenção. Distribuição direta por APK é possível; publicação comercial pode ter taxas e requisitos. Downloads de modelos e produtos dependem de disponibilidade e condições de terceiros.

V2 poderá adicionar backend para catálogo, contas, comunidade, remix, links de compra e afiliados. O provador deve continuar local e as fotos corporais privadas por padrão. Reavaliar custos e privacidade antes de qualquer integração remota.

## 11. Decisões em aberto

Nome final; aparelho de referência e Android mínimo; modelo e licença; runtime; categorias suportadas; qualidade e tempo aceitáveis; necessidade de modo geométrico; formato de compartilhamento; política de armazenamento. Registrar decisões em ADRs. Este documento é uma proposta inicial, não evidência de que o motor já funcione em Android.
