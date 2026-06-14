# Análise Inicial da Revisão do Relatório CaRS

Data: 2026-06-13

Commit base observado: `5973321`.

## Escopo Inspecionado

Arquivos principais lidos ou inspecionados:

- `paper/sbc_cars_report/main.tex`
- `paper/sbc_cars_report/main_revised.tex`
- `paper/sbc_cars_report/references.bib`
- `paper/sbc_cars_report/sbc-template.sty`
- `paper/sbc_cars_report/sbc.bst`
- `paper/sbc_cars_report/tables/*.tex`
- `paper/sbc_cars_report/figures/*.pdf`
- `scripts/build_sbc_report_assets.py`
- `README.md`
- `docs/theory/cars_variant.md`
- `docs/reproducibility/original-benchmark-framing.md`
- `docs/reproducibility/sbc-report-v1-build-report.md`
- `docs/reproducibility/sbc-report-v2-build-report.md`
- `experiments/protocols/sbc_report_v1.json`
- `experiments/protocols/sbc_report_v2.json`
- arquivos de resultados agregados em `experiments/runs/` usados pelo gerador de tabelas.

Arquivos esperados que não aparecem como subdiretórios próprios dentro de
`paper/sbc_cars_report/`:

- `results/`
- `outputs/`

Os resultados existem em `experiments/runs/`, e as tabelas/figuras derivadas
existem em `paper/sbc_cars_report/tables/` e
`paper/sbc_cars_report/figures/`.

## Estado Inicial da Árvore Git

A árvore já estava suja antes das edições principais desta revisão. Foram
observados:

- `paper/sbc_cars_report/main_revised.tex` não rastreado;
- `paper/sbc_cars_report.zip` não rastreado;
- alterações em tabelas e figuras geradas;
- alteração em `paper/sbc_cars_report/sbc-template.sty`.

Esses arquivos não serão revertidos automaticamente. A revisão deve trabalhar
com esse estado preservando mudanças existentes e registrando qualquer
decisão que afete o pacote final.

## 1. Estrutura Atual do Relatório

O relatório atual em `main.tex` tem a seguinte estrutura:

1. resumo e abstract;
2. introdução;
3. trabalhos relacionados;
4. variante base do CaRS;
5. enquadramento experimental e evidência;
6. infraestrutura de benchmark;
7. metaheurísticas e buscas locais;
8. variações do problema;
9. metodologia experimental;
10. resultados e discussões;
11. ameaças à validade;
12. considerações finais;
13. referências.

A estrutura é coerente e já contém muitos elementos importantes: modelo
semântico, pseudocódigos, tabelas de resultados, gráficos e limites de
evidência. Porém, a ordem ainda pode ser fortalecida: perguntas de pesquisa,
contribuições, níveis de evidência, protocolo estatístico e artefatos de
reprodutibilidade devem aparecer de forma mais explícita e mais cedo.

## 2. Pontos Fortes

- O relatório já separa benchmark local, validação local e reprodução
  histórica.
- A variante base é explicada por rota, carros e segmentos de locação.
- A formulação semântica evita depender da formulação GLPK original.
- Há pseudocódigos para avaliador, programação dinâmica, GRASP, ILS, busca
  local, memético e variações.
- Os resultados principais são derivados de arquivos em `experiments/runs/`.
- A trilha Euclidiana já é tratada como benchmark local válido sob semântica
  documentada.
- O arquivo `references.bib` contém referências suficientes para trabalhos
  relacionados sem inventar novas citações.
- Os relatórios v1/v2 de build registram comandos reais para benchmarks,
  análise pareada, geração de ativos e compilação do PDF.

## 3. Pontos Fracos

- A introdução ainda não apresenta perguntas de pesquisa explícitas.
- As contribuições aparecem em prosa, mas não como lista clara e auditável.
- Falta uma tabela compacta de notação.
- A fundamentação teórica não traz proposição explícita de NP-dificuldade.
- A correção do avaliador é explicada operacionalmente, mas não como lema ou
  argumento formal por segmentos maximais.
- A correção e a complexidade da programação dinâmica precisam de justificativa
  mais explícita.
- A metodologia experimental ainda não define formalmente gap, unidade
  experimental, tratamento de empates e interpretação dos p-valores.
- Os p-valores nas tabelas pareadas aparecem como `0.0000`, o que deve ser
  substituído por notação científica ou por limite como `p < 1e-4`.
- As ameaças à validade existem, mas estão condensadas demais e não estão
  organizadas em validade interna, externa, construção, estatística e
  reprodutibilidade.
- A conclusão ainda não responde explicitamente às perguntas de pesquisa.

## 4. Redundâncias

- O aviso sobre não reproduzir o ambiente GLPK original aparece em várias
  partes do texto. Ele deve ser consolidado em uma tabela de níveis de
  evidência e retomado apenas quando necessário.
- A diferença entre trilha Euclidiana local e ambiente histórico aparece em
  introdução, enquadramento, metodologia, resultados e ameaças. A redação pode
  ficar mais enxuta se o enquadramento experimental concentrar a regra.
- Algumas descrições de GRASP/ILS repetem a ideia de reotimização de locações;
  isso pode ser mantido, mas com menos redundância e mais ligação com a tabela
  de parâmetros.

## 5. Problemas de Espaçamento

- O uso extensivo de `[H]` força muitos floats e pode gerar páginas com espaço
  branco ou quebras rígidas.
- O relatório atual tem muitos algoritmos longos próximos uns dos outros.
  Isso aumenta risco de páginas pouco equilibradas.
- `main_revised.tex` já adicionou `microtype`, `xurl`, `caption` e ajustes de
  espaçamento, mas esse arquivo não está rastreado e parece uma revisão
  parcial, não a versão final desejada.
- `sbc-template.sty` está modificado para uma versão mínima local. Isso é um
  risco para aderência ao template SBC se a alteração permanecer no pacote
  final sem justificativa.

## 6. Problemas de Tabelas

- As tabelas usam `booktabs`, o que é positivo.
- Algumas colunas ainda usam abreviações curtas: `Orç.`, `Config.`, `Exec.`,
  `Aval.`, `Exaust.`, `Prim.`, `Seg.`, `Emp.`. Elas cabem no layout, mas
  precisam de explicação em prosa.
- A tabela de variações mistura duas métricas na mesma coluna `Evidência`:
  diferença pareada de gap em alguns cenários e menor gap médio observado em
  outros. A tabela deve incluir coluna de métrica.
- P-valores `0.0000` aparecem nas tabelas `hard_budget_pairwise.tex` e
  `euclidean_hard_budget_pairwise.tex`.
- A tabela de protocolo é útil, mas poderia mencionar explicitamente
  unidade experimental, sementes e fontes exatas.

## 7. Problemas de Figuras

- As figuras principais são vetoriais em PDF e derivadas do script, o que é
  adequado.
- As legendas são legíveis, mas as figuras não têm barras de erro ou faixas de
  incerteza.
- O gerador atual não calcula intervalos para a suíte principal; portanto,
  não se deve adicionar barras de erro sem novo cálculo.
- As figuras de delta pareado devem explicar melhor o sinal: negativo
  favorece o primeiro algoritmo.
- Seria útil padronizar a paleta e aumentar fontes, se o script for alterado
  sem comprometer o layout.

## 8. Problemas Estatísticos

- A unidade pareada usada nas comparações é execução com mesma instância,
  orçamento e semente. Isso deve ser declarado.
- Múltiplas sementes na mesma instância não são completamente independentes.
  Os p-valores devem ser lidos como evidência operacional do protocolo, não
  como inferência populacional independente.
- Não há correção de múltiplas comparações na suíte principal. Há Holm e
  bootstrap em `return_set_variation_full17_statistical_summary.csv`, mas não
  nas tabelas principais.
- A análise por instância existe em arquivos `_by_instance.csv`, mas o corpo
  do relatório a usa pouco. A tabela de comportamento por classe é um começo,
  mas deve ser contextualizada como análise agregada por tamanho/carro.
- Não há intervalos de confiança na suíte principal. Não inventar; declarar
  limitação e propor extensão.
- Os p-valores não devem ser exibidos como zero.

## 9. Problemas de Narrativa

- A introdução precisa ficar mais direta e orientada por problema, lacuna,
  perguntas e contribuições.
- A seção de trabalhos relacionados está correta, mas pode explicitar melhor
  o papel de cada família: PCV/TSP, CaRS/TCRP, formulações, GRASP, ILS,
  VNS/VND/GVNS e meméticos.
- A seção de variante base é didática, mas precisa de tabela de notação e
  proposições/lemas curtos.
- A seção de resultados deve começar com um quadro de principais achados.
- A conclusão deve responder Q1, Q2 e Q3 explicitamente.

## 10. Problemas de Referências

- Todas as citações centrais parecem ter entradas em `references.bib`.
- Não foram buscadas novas referências externas nesta análise.
- Algumas entradas podem ser consideradas incompletas para submissão final se
  o padrão do evento exigir dados adicionais, mas as referências principais
  já possuem DOI, páginas, volume ou conferência quando disponíveis.
- `lima2025cars` depende de metadados locais já registrados; não adicionar
  campos sem verificação.

## 11. Lacunas de Reprodutibilidade

- O relatório atual ainda não tem uma subseção dedicada chamada `Artefatos e
  Reprodutibilidade`.
- O relatório não lista de forma compacta os caminhos reais de instâncias,
  resultados, tabelas, figuras, protocolos e gerador de ativos.
- O commit usado deve ser documentado no corpo ou em nota de reprodutibilidade.
- O ambiente local conhecido é Python 3.14.5, rustc 1.93.1 e cargo 1.93.1.
  Isso pode ser reportado como ambiente observado, não como requisito
  universal.
- Os comandos reais existem nos relatórios v1/v2 e protocolos JSON; o
  relatório deve referenciar esses artefatos e incluir comandos principais.

## 12. Riscos de Overclaim

- Não afirmar reprodução completa do artigo SBPO 2025.
- Não afirmar que o GLPK local é o GLPK histórico.
- Não afirmar que o comparador memético local é a implementação original.
- Não afirmar dominância universal do ILS ou de qualquer metaheurística.
- Não usar resultados Euclidianos locais para afirmar melhoria sobre as
  instâncias históricas do artigo.
- Não computar gap exato para a extensão Euclidiana 15--17 sem referência
  exata local.
- Não tratar smoke tests e variações de estresse como validação estatística
  ampla.

## 13. Plano Detalhado de Edição

1. Manter `main.tex` como referência principal e gerar uma versão revisada em
   `paper/sbc_cars_report/main_revised.tex`.
2. Ajustar preâmbulo de `main_revised.tex` com pacotes já disponíveis:
   `microtype`, `xurl`, `array`, `caption` e ajustes moderados de floats.
3. Reescrever resumo e abstract de forma mais curta, cobrindo contexto,
   lacuna, método, algoritmos, resultado, limitação e conclusão.
4. Reestruturar a introdução com perguntas Q1--Q3, contribuições explícitas e
   organização do relatório.
5. Expandir trabalhos relacionados sem novas citações, usando apenas
   `references.bib`.
6. Adicionar tabela de notação na seção da variante.
7. Adicionar proposição de NP-dificuldade com redução do PCV.
8. Adicionar lema de correção do avaliador por decomposição em segmentos
   maximais.
9. Adicionar argumento de correção e complexidade da programação dinâmica.
10. Criar tabela de níveis de evidência: reprodução histórica, validação
    local, contribuição heurística e variações.
11. Formalizar metodologia experimental: unidade experimental, orçamento, gap,
    referência exata, melhor observado, exaustão, empates, p-valores,
    múltiplas comparações, sementes e ambiente.
12. Adicionar subseção `Artefatos e Reprodutibilidade` com caminhos e
    comandos reais.
13. Adicionar tabela consolidada de parâmetros das metaheurísticas.
14. Revisar variações com motivação, mudança semântica, hipótese, métrica,
    resultado e interpretação; ajustar tabela para indicar métrica.
15. Adicionar quadro de principais achados antes dos resultados.
16. Corrigir o gerador de tabelas para não reportar `p = 0.0000` e regenerar
    ativos.
17. Melhorar captions e explicações em prosa das tabelas/figuras sem remover
    informação.
18. Reestruturar ameaças à validade por categoria.
19. Reescrever conclusão respondendo Q1--Q3.
20. Criar `revisao_relatorio_referencias_pendentes.md` e
    `revisao_relatorio_mudancas_realizadas.md`.
21. Compilar `main_revised.pdf`, gerar `cars_report_revised_source.zip` e
    validar LaTeX, referências, citações, p-valores e higiene.
