# Mudanças Realizadas na Revisão do Relatório CaRS

Data: 2026-06-13

## 1. Mudanças Estruturais

- Criada a versão revisada `paper/sbc_cars_report/main_revised.tex`.
- Compilado o PDF revisado `paper/sbc_cars_report/main_revised.pdf`.
- Adicionada tabela de níveis de evidência para separar reprodução histórica,
  validação local, contribuição heurística e variações do problema.
- Adicionada subseção `Artefatos e Reprodutibilidade`.
- Adicionada tabela de parâmetros dos algoritmos avaliados.
- Adicionadas tabelas pareadas por instância para as trilhas não Euclidiana e
  Euclidiana.

## 2. Mudanças Textuais

- Resumo e abstract foram reescritos para ficarem mais curtos e informativos.
- A introdução foi reorganizada em contexto, lacuna de reprodução,
  reconstrução semântica, perguntas de pesquisa, contribuições e organização.
- A seção de trabalhos relacionados foi reestruturada para separar PCV/TSP,
  CaRS/TCRP, formulações, GRASP, ILS, VNS/VND/GVNS e algoritmos meméticos.
- A seção da variante base foi ampliada com notação, interpretação didática e
  ressalvas de semântica.
- A conclusão foi reescrita para responder explicitamente Q1, Q2 e Q3.

## 3. Mudanças Metodológicas

- Formalizada a unidade operacional de execução e a unidade mais cautelosa de
  generalização por instância.
- Definida a fórmula de gap percentual contra referência exata local.
- Explicitado que a extensão Euclidiana 15--17 usa custo observado, não gap.
- Reforçada a separação entre benchmark local e reprodução fonte-a-fonte do
  artigo original.
- Incluídos caminhos reais de instâncias, resultados, protocolos, tabelas,
  figuras e script gerador.

## 4. Mudanças Estatísticas

- P-valores antes exibidos como `0.0000` foram substituídos por `< 1e-4`.
- Tabelas pareadas em nível de instância foram geradas a partir dos arquivos
  `_pairwise_by_instance.csv`.
- As novas tabelas por instância incluem teste de sinais por instância e
  ajuste de Holm para as comparações exibidas.
- O texto passou a declarar que p-valores em nível de execução são
  descritivos, pois múltiplas sementes pertencem à mesma instância.
- A redação foi ajustada para não tratar ausência de rejeição como evidência de
  equivalência estatística.

## 5. Mudanças Visuais

- O gerador de figuras foi ajustado para usar paleta consistente e amigável a
  daltônicos.
- Tabelas geradas passaram a usar alinhamento por tipo de coluna.
- A tabela de variações foi redesenhada com colunas de métrica, valor,
  algoritmo favorecido e interpretação.
- Tabelas largas no LaTeX revisado foram encapsuladas em `resizebox` quando
  necessário para evitar overfull boxes.
- Caminhos longos foram formatados com `\path{}` ou removidos do fluxo de
  texto para preservar a diagramação.

## 6. Arquivos Alterados ou Criados

- `paper/sbc_cars_report/main_revised.tex`
- `paper/sbc_cars_report/main_revised.pdf`
- `paper/sbc_cars_report/tables/asset_metadata.tex`
- `paper/sbc_cars_report/tables/hard_budget_pairwise.tex`
- `paper/sbc_cars_report/tables/hard_budget_instance_pairwise.tex`
- `paper/sbc_cars_report/tables/euclidean_hard_budget_pairwise.tex`
- `paper/sbc_cars_report/tables/euclidean_hard_budget_instance_pairwise.tex`
- `paper/sbc_cars_report/tables/variant_summary.tex`
- demais tabelas regeneradas em `paper/sbc_cars_report/tables/`
- figuras regeneradas em `paper/sbc_cars_report/figures/`
- `scripts/build_sbc_report_assets.py`
- `research/occa-optimizer/reports/revisao_relatorio_analise_inicial.md`
- `research/occa-optimizer/reports/revisao_relatorio_referencias_pendentes.md`
- `research/occa-optimizer/reports/revisao_relatorio_mudancas_realizadas.md`

## 7. Limitações Restantes

- Não foram executados novos benchmarks pesados nesta revisão; os resultados
  usados são os arquivos já existentes no repositório.
- A suíte principal ainda não possui intervalos de confiança bootstrap para
  médias de gap; isso foi documentado como trabalho futuro.
- A extensão Euclidiana 15--17 não possui referência exata local.
- Os metadados bibliográficos não foram verificados externamente.
- O ambiente LaTeX local ainda emite aviso não fatal sobre padrões de
  hifenização em português.
- A revisão preserva a distinção entre benchmark local e reprodução histórica;
  nenhuma conclusão afirma equivalência com o ambiente GLPK original.

## 8. Validação Executada

- `MPLCONFIGDIR=/tmp/cars_sbc_report_mplconfig paper/sbc_cars_report/.venv/bin/python scripts/build_sbc_report_assets.py`
- `latexmk -pdf -interaction=nonstopmode main_revised.tex`: PDF gerado com 34
  páginas;
- inspeção do log para erros críticos, citações indefinidas, referências
  indefinidas e overfull boxes;
- extração textual do PDF para confirmar presença de Q1--Q3, NP-dificuldade,
  definição de gap, artefatos e ameaças à validade.
- `paper/sbc_cars_report/.venv/bin/python -m pytest`: 421 testes passaram.
- `cargo test --release`: 6 testes Rust passaram.
- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`:
  `error_count = 0`.
- `git diff --check`: sem problemas de whitespace.
