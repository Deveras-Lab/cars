# CaRS — Benchmark Reprodutível para uma Variante do Problema do Caixeiro Alugador

Plataforma auditável e reprodutível para uma variante do **Problema do Caixeiro
Alugador** (CaRS), inspirada no trabalho de Lima et al. (SBPO 2025). O projeto
**não** reproduz o ambiente original fonte-a-fonte (código, modelo do solver e
gerador Euclidiano históricos indisponíveis); em vez disso, ele **reconstrói a
variante semanticamente**, **audita a formulação impressa** e **compara famílias
metaheurísticas sob um protocolo comum** com conjunto de teste reservado.

O relatório técnico final e os slides estão em
[`paper/final-report/`](paper/final-report/) (`main.pdf` e `slides.pdf`).

## Principais resultados (honestos)

- **Reprodução compatível (não Euclidiana):** o oráculo exato sob devolução em
  cidades ímpares reproduz **exatamente** os valores publicados do SBPO 2025 nas
  instâncias DP-viáveis, e o oráculo corrigido atinge os ótimos verdadeiros da
  literatura. A diferença mede o **custo da restrição de devolução**, não uma
  superação algorítmica (semânticas distintas).
- **Benchmark de metaheurísticas:** o candidato **ILS-regret** venceu por custo
  médio nos três orçamentos do conjunto reservado, executado **uma única vez**,
  **mas não é dominador estocástico uniforme** — o controle ALNS vence a maioria
  das instâncias Euclidianas no confronto pareado e atinge ótimos exatos onde o
  candidato não atinge.
- **Interpretação:** a eficácia relativa depende de **semântica, instância e
  orçamento**; o candidato atua como *redutor de risco médio*, e não como
  *caçador de ótimos*.

## Limitações centrais

- A trilha **Euclidiana histórica não é reproduzível** (os sorteios de custo por
  aresta se perderam); as instâncias Euclidianas sintéticas são **evidência de
  variante local**, não reprodução histórica.
- O memético local é uma **tentativa de reprodução**, não o código original dos
  autores.
- Valores publicados com folga positiva são **incumbentes**, não ótimos
  certificados.

## Estrutura do repositório

```
src/graph_optimization/   Biblioteca Python (modelo, avaliador, exato, heurísticas)
rust/                     Implementação Rust espelhada (paridade de núcleo)
scripts/                  Scripts executáveis (benchmark, análise, geração)
data/                     Instâncias, tabelas publicadas e manifests
experiments/
  configs/                Manifests de split e de configuração
  protocols/              Protocolos machine-readable dos experimentos
  runs/                   Resultados brutos do holdout final (evidência)
paper/
  final-report/           Relatório SBC final (LaTeX + PDF) e slides
  extracted/, source/     Texto extraído e PDF de referência do artigo-base
docs/                     Auditoria, decisões semânticas, relatórios-chave, teoria e literatura
PROJECT_SPEC_CARS.md      Especificação de correção (auditoria do modelo)
```

Ver [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) para a arquitetura de código.

## Como usar

Testes Python (unittest):

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

Implementação Rust:

```bash
cargo test --release
```

Compilar o relatório e os slides:

```bash
cd paper/final-report
latexmk -pdf main.tex      # relatório
latexmk -pdf slides.tex    # apresentação
```

## Reprodutibilidade do holdout

O conjunto de teste reservado (20 instâncias) foi executado **uma única vez**,
sob autorização humana, produzindo 16.200 execuções sem erros. A fidelidade da
execução paralela foi verificada contra os números congelados de validação antes
do disparo. Os resultados brutos estão em
`experiments/runs/phase11_final_holdout_runs.csv`; a leitura completa está em
[`docs/PHASE11_FINAL_HOLDOUT_REPORT.md`](docs/PHASE11_FINAL_HOLDOUT_REPORT.md).

## Autor

Carlos Eduardo Veras Gomes — Universidade Federal Fluminense (UFF).
