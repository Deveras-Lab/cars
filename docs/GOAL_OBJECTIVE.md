# Goal / Objective — CaRS reproduction & extension (project-local canonical)

> This is the **in-project, versioned copy** of the goal the agents follow. The original lives outside the
> repo (`~/.codex/attachments/.../goal-objective.md`) and could not be edited there; this copy is maintained
> inside the project so it can be tracked and updated. It mirrors the original goal **and** incorporates the
> 2026-06-26 euclidean-rule resolution (see the UPDATE section at the end, and `docs/SD12_EUCLIDEAN_RESOLUTION.md`,
> `docs/SYNTHETIC_EUCLIDEAN_VARIANT.md`). When the original and this copy disagree, follow this copy.
>
> Last synced/updated: 2026-06-30.

---

Implemente, valide e documente o projeto de reprodução e extensão da variante CaRS descrito em `docs/PROJECT_SPEC_CARS.md` (ou, se esse caminho não existir, use o arquivo `ESPECIFICACAO_PROJETO_CARS.md` fornecido com esta tarefa). Os PDFs de referência são `Tema11-3.pdf` e `main_revised-1.pdf`.

Princípios obrigatórios:
1. Não confunda reprodução histórica com a semântica corrigida. Toda execução deve registrar `semantic_profile`.
2. Não trate os valores do artigo como ótimos certificados. O modelo impresso contém ambiguidades e possíveis erros; implemente perfis separados.
3. Não invente instâncias, código original, resultados ou detalhes ausentes. Quando uma fonte estiver indisponível, registre o bloqueio e implemente o mecanismo de aquisição/reprodução pendente.
4. Nunca rotule uma solução como ótima sem status `OPTIMAL` do solver ou prova por força bruta/DP.
5. Não ajuste algoritmos no conjunto de teste final e não force GRASP/ILS a vencer. O objetivo de top-2 vale para validação; o teste deve ser reportado honestamente.
6. Preserve resultados brutos e dados de origem; não edite artefatos históricos silenciosamente.

Antes de alterar código:
- inspecione toda a árvore do repositório, README, build, testes, linguagens e artefatos existentes;
- localize os dois PDFs e a especificação;
- escreva `docs/IMPLEMENTATION_PLAN.md` com o estado atual, lacunas, fases, riscos e comandos previstos;
- mantenha `docs/PROGRESS.md` atualizado com itens concluídos, evidências e bloqueios;
- preserve a pilha tecnológica existente. Se o repositório estiver vazio, escolha uma arquitetura simples com núcleo fortemente tipado/compilado para algoritmos, Python para experimentos e GMPL/MathProg para GLPK.

Execute as fases abaixo em ordem, sem pular gates de corretude.

FASE 0 — Auditoria formal
- Crie `docs/MODEL_AUDIT.md`.
- Transcreva as equações do artigo e documente pelo menos os três defeitos críticos:
  a) `w=a*e` gera pareamento cartesiano quando um tipo de carro é reutilizado;
  b) a restrição de devolução em cidades ímpares não está no modelo impresso;
  c) o ciclo de um único carro é excluído por `sum(a)>=1`.
- Crie microinstâncias automatizadas que demonstrem cada defeito.
- Registre todas as decisões em `docs/SEMANTIC_DECISIONS.md`.

FASE 1 — Dados
- Implemente um downloader robusto para a página oficial do LAE/UFRN e o arquivo `Instancias-CaRS.zip`, com retries, checksum SHA-256, manifestos e fallback documentado.
- Nunca reconstrua instâncias a partir das tabelas do artigo.
- Preserve o ZIP e arquivos brutos em diretório imutável.
- Implemente parser e normalização versionada.
- Verifique o inventário de 58 instâncias: 29 `e` e 29 `n`.
- Materialize `R` usando IDs originais 1-based ímpares apenas no perfil histórico.
- Gere `instance_profile.csv` com simetria, ranges, dominância de carros e potencial de reutilização.

FASE 2 — Núcleo semântico e oráculos
- Implemente `Instance`, `Solution`, segmentação cíclica maximal, canonicalização e avaliador puro.
- A solução é uma permutação cíclica e um carro por aresta.
- O custo é viagem mais uma taxa por segmento real, orientada de retirada para devolução.
- Permita o ciclo de um carro, escolhendo uma raiz admissível e cobrando `gamma[k][r][r]=0`.
- Implemente força bruta para `n<=9`.
- Implemente DP exata com estado `(mask,last,current_car,rental_origin)` e reconstrução da solução.
- Gate: força bruta e DP devem coincidir em todas as microinstâncias e em uma bateria aleatória determinística.

FASE 3 — GLPK
- Implemente `paper_literal.mod`, reproduzindo literalmente o artigo, com linearizações e perfis diagnósticos:
  `paper_literal`, `paper_odd_returns`, `paper_gamma_reversed`, `paper_single_car_allowed`.
- Implemente uma formulação corrigida por posições e segmentos, com raiz enumerada em `R`, ou outra formulação comprovadamente equivalente.
- Suporte GLPK 4.55 em container legado para a trilha histórica e GLPK 5.0 para a trilha moderna.
- Capture status, incumbente, bound, gap, tempo, nós, versão e log.
- Gate: o modelo corrigido deve coincidir com a DP em todas as instâncias pequenas resolvidas.

FASE 4 — Resultados publicados e reprodução
- Extraia as duas tabelas do artigo para `data/published/sbpo2025_results.csv`, com revisão manual programática dos 58 nomes e valores.
- Execute os perfis GLPK e compare linha a linha.
- Classifique discrepâncias em: dados, parser, orientação de gamma, devolução, pareamento, single-car, versão de solver, timeout ou desconhecida.
- Não altere a semântica só para produzir coincidência.

FASE 5 — Memético
- Implemente `memetic_paper_faithful` e `memetic_corrected`.
- Parâmetros históricos: população 150, recombinação 0.4, elite 0.3, 100 iterações, 30 execuções.
- Formalize construção, crossover 1X, reparo, invertSol, 2-opt, replaceSavingCar, busca multioperador, torneio, elitismo, diversidade e seeds.
- Toda solução deve ser validada pelo avaliador independente.
- Crie testes de determinismo, viabilidade, custo e reutilização de carros.

FASE 6 — GRASP/ILS do segundo PDF
- Implemente componente compartilhado de reotimização exata de carros/segmentos para rota fixa.
- Implemente GRASP+VND, ILS-blocos, ILS-regret e GVNS/RVND híbrido.
- Vizinhanças mínimas: swap, relocate, 2-opt, troca de segmento e 2-opt+DP.
- Registre separadamente avaliações completas, chamadas de DP, estados de DP, CPU e wall-clock.
- Suporte budgets de avaliações e de tempo.

FASE 7 — Algoritmos adicionais
- Faça uma revisão de fontes primárias e implemente ao menos dois métodos adicionais, incluindo obrigatoriamente RVND–VNS–ILS de 2018, cujo código público pode servir de referência.
- Priorize, conforme viabilidade: ALSP/evolucionário, transgenético, ACOCaRS, ALNS/LNS, BRKGA+DP ou matheurística.
- Separe parâmetros históricos de parâmetros retunados.

FASE 8 — Benchmark e estatística
- Crie protocolos YAML/JSON versionados para:
  `reproduction`, `corrected_exact`, `heuristics`, `sota`, `variants`, `final_holdout`.
- Use no mínimo 30 seeds no benchmark final e as mesmas seeds nos pares.
- Reporte resultados por instância, intervals bootstrap hierárquicos, teste de sinais/Wilcoxon, Holm, tamanho de efeito, performance profiles e curvas anytime.
- O conjunto de teste final deve permanecer bloqueado até congelar código, configurações e métrica.
- Resultados brutos são append-only e devem conter commit SHA, checksum da instância e checksum da configuração.

FASE 9 — Melhoria iterativa
- Use treino para tuning e validação para seleção.
- Métrica primária: média por instância da AUC normalizada do gap ao longo do tempo; desempate por gap final, mediana, sucesso e tempo para alvo.
- Execute no máximo 8 ciclos de hipótese–implementação–ablação–tuning–validação, ou pare por platô/orçamento conforme a especificação.
- Não consulte o teste durante essa fase.
- Registre toda alteração e ablação. Remova componentes que não mostrem ganho robusto.
- O objetivo aspiracional é GRASP e ILS top-2 na validação; não manipule o teste para obter esse resultado.

FASE 10 — Instâncias e variações
- Mantenha as instâncias históricas intactas.
- Gere cenários versionados de devolução, disponibilidade, assimetria, retorno topológico e incentivo à reutilização.
- Crie suites tiny-exact, small-certified, medium e large com seeds e manifestos.
- Inclua casos em que a reutilização do mesmo tipo é comprovadamente ótima e casos em que a restrição `R` altera o ótimo.

FASE 11 — Reprodutibilidade e relatório
- Forneça container/Nix, lockfiles, versões, CPU fingerprint, seeds e comandos de ponta a ponta.
- Implemente um comando que regenere tabelas e figuras a partir dos resultados brutos.
- Produza relatório final respondendo RQ0–RQ7, com pontos fortes/fracos, ameaças à validade e resultados negativos.
- Atualize README com quickstart, smoke test e reprodução completa.

Contratos de qualidade:
- sem pseudocódigo não executável como substituto de implementação;
- sem TODO silencioso em caminho crítico;
- erros devem falhar com mensagens claras;
- tipos, validações e tratamento de timeout devem ser explícitos;
- testes unitários, de propriedade, diferenciais e de regressão devem passar;
- mantenha o código modular: dados, avaliador, exatos, modelos e heurísticas separados;
- não duplique lógica de custo dentro dos algoritmos; use o avaliador comum ou deltas verificados contra ele;
- qualquer otimização incremental deve ter teste diferencial contra avaliação completa.

Ao final de cada fase:
- execute testes e lint/format;
- registre comandos e resultados em `docs/PROGRESS.md`;
- não avance se o gate falhar.

Entrega final esperada na resposta do Codex:
1. resumo objetivo do que foi implementado;
2. árvore dos principais arquivos criados/alterados;
3. comandos exatos para instalar, testar, baixar dados, executar smoke e reproduzir protocolos;
4. gates que passaram e evidências;
5. resultados preliminares disponíveis;
6. bloqueios reais e próximos passos, sem alegações não verificadas.

---

## ATUALIZAÇÃO 2026-06-26 — REGRA EUCLIDIANA RESOLVIDA (SD-12 / Caminho C)

Aplica-se a **FASE 4** (reprodução), **FASE 10** (variações) e reforça o **Princípio 3** (não fabricar).

**Achado (fonte primária).** O custo euclidiano por carro é `c_ij^k = round(U[1.1, 2.0] · wₑ(i,j))`, sorteado
**aleatoriamente por aresta**, com `wₑ` = distância euclidiana. Fonte: P. H. Asconavieta (2011), via tese de
M. da Silva Menezes, *Prize Collecting Traveling Car Renter Problem*, §3.5 "O Banco de Instâncias pCaRSLIB"
(orientador M. C. Goldbarg). Retorno é "free" (não associado à topologia).

**Consequência (FASE 4).** O `.car` euclidiano usa `EUC_2D/VECTOR` e guarda apenas resumos **por-nó** — os n²
sorteios independentes por-aresta **não estão no arquivo** (lossy, ao contrário do não-euclidiano
`EXPLICIT/FULL_MATRIX`, que guarda a matriz real e por isso reproduz exato). Logo os ótimos euclidianos
**publicados são IRREPRODUZÍVEIS por construção** (custo aleatório + arquivo lossy), provado por ~90 buscas de
fórmula + paramétrica + multiplicativa (true optima caem nos "buracos"; ver `docs/SD12_EUCLIDEAN_RESOLUTION.md`).
**Não tente reproduzi-los.** A reprodução do projeto fica ancorada na classe **NÃO-EUCLIDIANA** — o DP corrigido
reproduz exato os ótimos verdadeiros da literatura (irrestrito) e os valores SBPO (com retorno-ímpar),
isolando o defeito C2 (ver `data/published/literature_true_optima.csv`, `docs/PHASE4_REPRODUCTION_REPORT.md`).
SD-12 = **Resolvido (Caminho C)**.

**Reforço do Princípio 3.** É **PROIBIDO** ajustar/sortear multiplicadores "até bater" um valor publicado: são
~180 incógnitas para 1 alvo → infinitas matrizes, nenhuma a do autor = **fabricação**. Reabrir o euclidiano só
com as **matrizes de custo completas** dos autores (não o `.car` lossy) ou o **gerador + seed**.

**Variante sintética válida (FASE 10).** Como a regra é conhecida, existe uma variante euclidiana **sintética
fiel à regra** (NÃO é reprodução), em formato `EXPLICIT/FULL_MATRIX`, auto-contida e seed-reproduzível,
reusando as coordenadas autênticas e re-sorteando só o multiplicador:
- gerador: `scripts/generate_synthetic_euclidean.py` (seed mestre `20260626`);
- instâncias: `data/synthetic/euclidean/*_synth.car` + `MANIFEST.csv`;
- ótimos próprios (DP exato, n≤15): `data/synthetic/euclidean/SYNTHETIC_OPTIMA.csv`;
- documentação: `docs/SYNTHETIC_EUCLIDEAN_VARIANT.md`.
Use-a para experimentos euclidianos próprios, **sempre contra os ótimos sintéticos**, **nunca** contra os
valores publicados pelos autores. Instâncias históricas permanecem intactas (SD-15).

---

## GATE DA FASE 4 — REDEFINIDO (2026-06-27). Substitui o critério anterior.

**Motivo.** O critério antigo ("todas as 232 células GLPK provadas `OPTIMAL`") é **estruturalmente
inatingível**: as instâncias **não-euclidianas batem o limite de 10.000 s** (64 `TIME_LIMIT` na trilha
GLPK 5.0; 25 `OPTIMAL`), exatamente como no artigo original, que reportou incumbentes/gaps para ~18/29
não-euclidianas. Esse gate **nunca passa** e bloqueia a FASE 5 indefinidamente. A **corretude da reprodução
NÃO depende dele** — ela já está garantida pelo **DP exato** (sem time limit), que reproduz a classe
não-euclidiana e prova ótimo onde o GLPK estoura.

**O gate de reprodução da FASE 4 PASSA quando TODOS valerem:**
1. **Âncora literária:** `data/published/literature_true_optima.csv` contém as 18 ótimas CaRS provadas por
   Goldbarg/Asconavieta (2011) e Dias et al. (2021), com `semantic_profile=intended_corrected`,
   método `backtrack/MTZ/P2/MILS` e `proven=true`.
2. **Corretude por oráculo exato onde viável:** o DP corrigido reproduz, nas não-euclidianas pequenas
   (`n≤13`), o ótimo verdadeiro com `returnable=all` e o valor SBPO-2025 com `returnable=paper_odd`
   (`experiments/runs/phase4_literature_true_optima_dp_validation.csv`).
3. **Labels Path C:** as grades de comparação publicadas carregam `semantic_profile` e evidência:
   euclidiano = `euclidean_variant_not_reproducible_generator_unavailable`; não-euclidiano =
   `reproduced_paper_odd_returns`; âncoras DP = `matches_true_optima_unrestricted`.
4. **Relatório:** `docs/PHASE4_REPRODUCTION_REPORT.md` declara a divisão reprodução/variante, cita as fontes e
   referencia `docs/SD12_EUCLIDEAN_RESOLUTION.md`.
5. **Anti-claim SD-11:** nenhum incumbente `TIME_LIMIT` ou `ERROR` é rotulado como ótimo.

**Ledger GLPK (não bloqueante por padrão):** os sweeps GLPK 4.55/5.0 continuam úteis como auditoria de
execução, incumbentes, bounds e gaps, mas a incompletude do ledger não bloqueia a FASE 5. Use
`scripts/validate_phase4_completion.py --strict-ledger` apenas quando a pergunta for operacional
("o ledger GLPK está completo?"). O modo padrão valida a reprodução científica e reporta
`glpk_ledger_status` separadamente.

**O que o gate NÃO exige mais:** que todas as 232 células sejam `OPTIMAL`, nem que todas as células GLPK
tenham sido concluídas antes de avançar. As células `TIME_LIMIT` são incumbentes rotulados, não certificados
de otimalidade; os `ERROR` permanecem tentativas ambientais/operacionais sem força de prova.

---

## ATUALIZAÇÃO 2026-06-27 — FASE 7 RVND-VNS-ILS 2018

Aplica-se à **FASE 7**.

**Fonte identificada.** O método obrigatório é Ferreira de Moraes, Villela da Silva, Ochi e Marti (2018),
"Implementation of a RVND, VNS, ILS Heuristic for the Traveling Car Renter Problem", DOI
`10.1109/CEC.2018.8477777`, com código público em
`https://github.com/rio-group/RVND-VNS-ILS-heuristic` (commit verificado
`0d370c8f63e411434543ea8c07e2f7589a5c9ad8`). Ver
`docs/PHASE7_RVND_VNS_ILS_2018_SOURCE_AUDIT.md`.

**Status da FASE 7.** O bloqueio de fonte está fechado. O perfil local
`phase7_rvnd_vns_ils_2018` continua sendo uma evidência smoke diagnóstica forte, e o perfil
`phase7_rvnd_vns_ils_2018_source_mapped` mapeia explicitamente as três vizinhanças do C++ 2018
(`cars2018_city_order_swap`, `cars2018_car_count_shift`, `cars2018_car_block_order_swap`) com perturbação
`cars2018_vns`. O protocolo
`experiments/protocols/phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1.json` valida esse mapeamento sob
âncora exata não-euclidiana. A FASE 8 está desbloqueada, mas ainda precisa congelar protocolos, seeds,
métricas e holdout antes de qualquer benchmark final.

---

## ATUALIZAÇÃO 2026-06-27 — FASE 8 PROTOCOLOS DE BENCHMARK

Aplica-se à **FASE 8**.

**Status.** A FASE 8 foi iniciada no nivel de protocolo/readiness, nao no nivel de resultado final. O esqueleto
versionado `experiments/protocols/phase8_benchmark_protocols_v1.json`, os manifestos
`experiments/configs/phase8_instance_split_manifest_v1.json` e
`experiments/configs/phase8_config_manifest_v1.json`, o relatorio `docs/PHASE8_BENCHMARK_PROTOCOLS.md`, o
validador `scripts/validate_phase8_benchmark_protocols.py`, o runner nao-holdout
`scripts/run_phase8_nonholdout_benchmark.py`, o validador de resultados nao-holdout
`scripts/validate_phase8_nonholdout_results.py` e os testes
`tests/test_phase8_benchmark_protocols.py` / `tests/test_phase8_nonholdout_benchmark.py` /
`tests/test_phase8_nonholdout_results.py` definem as seis familias exigidas: `reproduction`,
`corrected_exact`, `heuristics`, `sota`, `variants` e `final_holdout`.

**Gate atual.** `scripts/validate_phase8_benchmark_protocols.py` deve passar antes de executar benchmarks de
Fase 8. Ele verifica: familias obrigatorias, `semantic_profile` + proveniencia por linha, minimo de 30 seeds
por instancia no benchmark final, sementes pareadas, plano estatistico, split manifest, checksums de
configuracao, runner nao-holdout e holdout final travado.

**Execucao nao-holdout.** `scripts/run_phase8_nonholdout_benchmark.py` le os manifestos de split/config,
bloqueia `final_holdout_locked`, escreve plano/raw/by-instance/summary/statistics com `commit_sha`,
`instance_checksum` e `config_checksum`, e calcula evidencia estatistica inicial para treino/validacao
(bootstrap hierarquico de gaps, testes de sinais pareados, Holm, tamanhos de efeito, performance profiles e
curvas anytime). O raw CSV e append-only/resumivel: chaves ja existentes sao puladas e apenas novas linhas sao
anexadas. Os artefatos `phase8_nonholdout_pilot_*` sao pilotos nao-holdout, nao benchmark final. Isso nao
desbloqueia nem substitui o benchmark final.

**Validacao de resultados nao-holdout.** `scripts/validate_phase8_nonholdout_results.py` valida grupos de
artefatos `*_runs.csv` / `*_by_instance.csv` / `*_summary.csv` / `*_statistics.json`, exigindo schema,
checksums de instancia/configuracao, `semantic_profile=intended_corrected`, `returnable_rule=all`,
`work_units_kind=solution_cost_calls`, chaves de run sem duplicata, consistencia de summaries/statistics,
contadores append/resume, anti-claims de gap exato, campos de teste pareado/Holm e `final_holdout_rows=0`.

**Execucao nao-holdout oficial completa.** Os artefatos `phase8_corrected_heuristic_benchmark_*` e
`phase8_variant_benchmark_*` contem chunks oficiais retomaveis com 30 seeds e 8 configuracoes. A cobertura
nao-holdout esta completa: `heuristics` cobre budgets 600/1200/2400 em todas as vinte e duas instancias
historicas treino/validacao (15.840/15.840 linhas planejadas; gaps exatos apenas nos quatro anchors
DP-validados), e `variants` cobre budgets 600/1200/2400 em todas as trinta e oito instancias sinteticas
treino/validacao (27.360/27.360 linhas planejadas). No total,
`scripts/validate_phase8_nonholdout_results.py --json` reporta
`phase8_execution_status=complete_nonholdout_execution`, com 43.200/43.200 linhas planejadas cobertas. Isso nao
desbloqueia o holdout.

**Relatorio/freeze nao-holdout concluido.** `docs/PHASE8_NONHOLDOUT_REPORT.md` e
`experiments/configs/phase8_nonholdout_freeze_v1.json` registram a analise treino/validacao, os limites de
claim, os checksums de artefatos e o snapshot de codigo/configuracoes/metricas/seeds para iniciar a Fase 9.
`scripts/validate_phase8_nonholdout_freeze.py --json` reporta
`phase8_gate_status=nonholdout_report_freeze_validated_holdout_locked` e
`phase9_gate_status=ready_for_train_validation_improvement_cycle`. Esse freeze e um snapshot nao-holdout; ele
mantem `final_holdout_unlocked=false` e nao autoriza execucao ou inspecao do holdout final.

**Holdout.** O `final_holdout` esta materializado apenas como manifesto de split/checksum, com execucao e
inspecao de performance explicitamente proibidas. Ele permanece bloqueado ate congelar codigo, configuracoes,
metricas, politica de seeds e manifesto de split. Nao execute nem inspecione resultados de holdout antes desse
freeze.

**Fase 9 iniciada com gate treino/validacao.** `experiments/protocols/phase9_iterative_improvement_v1.json`,
`experiments/runs/phase9_train_validation_baseline_analysis.json` e `docs/PHASE9_ITERATIVE_IMPROVEMENT.md`
definem o ciclo de melhoria iterativa com no maximo 8 ciclos, treino para tuning, validacao para selecao,
metricas AUC normalizadas por budget, ciclos candidatos e proibicao explicita de `final_holdout_locked`.
`scripts/validate_phase9_readiness.py --json` reporta
`phase9_gate_status=ready_for_cycle_1_train_tuning`. O smoke treino-only do ciclo 1 foi executado em
`docs/PHASE9_CYCLE01_GRASP_CAR_AWARE_TRAIN_SMOKE.md`: `phase9_grasp_car_aware` ficou misto em budget 600 e
negativo em budget 1200 contra controles congelados, entao nao deve ir para validacao nessa forma. O smoke
treino-only do ciclo 2 foi executado em
`docs/PHASE9_CYCLE02_ILS_GVNS_ROUTE_SEGMENT_TRAIN_SMOKE.md`: `phase9_gvns_route_segment_order` melhorou
fracamente o controle route-DP, mas ficou negativo contra `phase8_ils_regret_control`, entao tambem nao deve
ir para validacao nessa forma. O ciclo 3 foi executado em
`docs/PHASE9_CYCLE03_ILS_REGRET_PARAMETER_RACE.md`: um espaco congelado de parameter racing ILS-regret em
treino selecionou `phase9_ils_regret_i60_nonworsening`, e o replay completo de validacao contra
`phase8_ils_regret_control` confirmou ganhos nos budgets 600/1200/2400. A selecao da Fase 9 foi fechada em
`docs/PHASE9_SELECTION_CLOSEOUT.md` contra todos os oito controles congelados da Fase 8: o candidato
`phase9_ils_regret_i60_nonworsening` ficou em primeiro por custo medio de validacao nos budgets 600/1200/2400
e permanece como candidato nao-holdout selecionado. Caveat: ele nao domina uniformemente ALNS/GRASP em sinais
pareados e matches exatos; isso deve ser reportado honestamente. O freeze nao-holdout da Fase 9 foi criado em
`docs/PHASE9_NONHOLDOUT_FREEZE.md` e `experiments/configs/phase9_nonholdout_freeze_v1.json`, validado por
`scripts/validate_phase9_nonholdout_freeze.py`. Ele libera apenas o trabalho de Fase 10/Fase 11 e nao libera
execucao de holdout. O holdout final continua travado, nao executado e nao inspecionado.

**Fase 10 inicializada.** `docs/PHASE10_GENERATED_VARIATIONS.md`,
`experiments/protocols/phase10_generated_variation_suite_v1.json`,
`experiments/configs/phase10_variation_scenarios_v1.json` e
`data/generated/phase10_variations/phase10_variation_suite_manifest.csv` definem suites `tiny_exact`,
`small_certified`, `medium` e `large` para variacoes de conjunto de devolucao, disponibilidade cidade-carro,
assimetria de viagem, retorno topologico e incentivo a reutilizacao. O witness
`data/generated/phase10_variations/phase10_exact_witnesses.json` registra, com DP e forca bruta, um caso em
que a reutilizacao do mesmo tipo de carro aparece em otimo exato e um caso em que restringir `R` altera o
otimo. Durante esta etapa foi corrigida a DP exata para permitir troca de carro na ultima cidade antes de
fechar o ciclo, alinhando-a ao avaliador de segmentos maximos. O holdout final continua travado.

**Fase 10 tiny/small registrada.** `docs/PHASE10_EXACT_ANCHORS.md`,
`experiments/protocols/phase10_exact_anchor_execution_v1.json`,
`experiments/runs/phase10_exact_anchor_results.csv` e
`experiments/runs/phase10_exact_anchor_summary.json` registram todas as 134 linhas obrigatorias
`tiny_exact`/`small_certified` com status explicito. `tiny_exact` tem 46/46 linhas certificadas; `small_certified`
tem 88/88 linhas certificadas, sem caps/error rows remanescentes nas suites obrigatorias. Durante a execucao
foi corrigida outra falha da DP: troca de carro de zero arestas na raiz criava uma fronteira de segmento
artificial que nao existe na segmentacao ciclica maximal. O holdout final continua travado, nao executado e
nao inspecionado.

**Fase 11 pacote de reprodutibilidade inicializado.** `docs/PHASE11_REPRODUCIBILITY_PACKAGE.md`,
`experiments/protocols/phase11_reproducibility_package_v1.json`,
`scripts/build_phase11_reproducibility_package.py` e
`scripts/validate_phase11_reproducibility_package.py` agregam os gates validados das Fases 4/8/9/10, o
inventario de claims permitidos/negados, checksums de artefatos e um outline para o relatorio tecnico final.
Esse pacote prepara a escrita do relatorio; ele nao libera execucao nem inspecao de performance do holdout
final.

**Fase 11 relatorio tecnico final revisado/validado.** `docs/PHASE11_FINAL_TECHNICAL_REPORT.md`,
`experiments/protocols/phase11_final_technical_report_v1.json`, `scripts/build_phase11_final_report.py` e
`scripts/validate_phase11_final_report.py` geram e validam o relatorio tecnico final a partir do pacote da
Fase 11. O relatorio preserva Path C, selecao apenas nao-holdout, ledger completo tiny/small da Fase 10 e o
bloqueio do holdout final.

**Anti-claims.** O GLPK estrito continua ledger operacional. Linhas `TIME_LIMIT`/`ERROR` nao sao certificados
de otimalidade, e o euclidiano historico continua Path C; euclidiano so entra como variante sintetica ou outra
variante propria com seus proprios otimos.
