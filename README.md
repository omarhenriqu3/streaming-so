# Streaming sob Contenção de Recursos (Linux, Nginx)

**Sistemas Operacionais — IFPB** · Omar Henrique e Davi Patrício · Prof. Paulo Ditarso Maciel Jr.

## Objetivo

Estudar o impacto da contenção de CPU sobre um servidor de streaming de vídeo (Nginx), comparar mecanismos de
isolamento do Linux e avaliar uma **mitigação adaptativa**: um controlador que mede a espera do Nginx na fila de
execução do escalonador e ajusta, em laço fechado, os limites de CPU da carga concorrente.

O experimento roda em máquina física com Linux nativo (sem VM). Os resultados valem para essa plataforma e não
representam um provedor real de streaming.

### Questões de pesquisa e hipóteses

| | Questão | Hipótese |
|---|---|---|
| RQ1 | Como a contenção de CPU afeta a latência (P95/P99) e o rebuffering? | H1: P99 e rebuffering aumentam com a contenção |
| RQ2 | Os mecanismos estáticos (afinidade, cgroups, prioridade) reduzem o impacto? | H2: ao menos um reduz o P99 sob contenção alta |
| RQ3 | A espera do Nginx na fila de execução explica a latência? | H3: a espera cresce com a contenção e acompanha o P99 |
| RQ4 | Uma mitigação adaptativa reduz a latência com menos custo para a carga que o isolamento estático? | H4: sim |

## Estado atual (leia primeiro)

| Item | Situação |
|---|---|
| Ambiente, scripts, execução automatizada, coleta | Pronto; roda na máquina Linux do Davi |
| Estudo piloto (rodada 5: 60 execuções, 3 repetições) | Concluído; resultados em `analise/saida/piloto_rodada5/` |
| Rodadas 7 e 8 (11/11): `--cpus 4`, governador `performance`, controlador em duas fases; 60 execuções cada, 3 repetições × 8 s | Concluídas; análise em `analise/saida/rodada7/` e `rodada8/`. A rodada 6 foi um teste rápido |
| Tratamento estatístico e gráficos | Pronto (`analise/estatistica.py`), aplicado ao piloto |
| Artigo | Estrutura completa em `latex/artigo.tex`; usa os resultados do **piloto** |
| **Coleta definitiva** (30 repetições × 30 s) | **Concluída** em 22/11/2026 (rodada 10: 600 execuções, 0 descartadas). Análise em `analise/saida/definitiva/`; figuras e tabelas do artigo em `latex/figuras/` (`analise/figuras_artigo.py --rodadas 10`) |
| Confinamento a 4 CPUs e controlador em duas fases | Avaliados nas rodadas 7 e 8: com o confinamento o P99 passou a subir com a contenção (Spearman espera × P99 = 0,58 e 0,66) |
| Papel do eBPF | O controlador lê `/proc/PID/schedstat`; o eBPF (`fila_cpu.bt`) mede a mesma espera de forma independente (validação) |

### O que o piloto mostrou (rodada 5, 12 CPUs livres, sem confinamento)

- A espera do Nginx na fila cresce cerca de 200× (0,6 → 123 ms/s) com 24 processos de estresse.
- Todos os mecanismos reduzem essa espera (5 a 15×); o eBPF e o `schedstat` medem o mesmo valor (19,2 × 18,8 ms/s).
- O P99 **não** acompanhou a espera (Spearman ρ = −0,03). H1 e a segunda metade de H3 não se confirmaram nesse cenário.
- O controlador adaptativo reagiu em ~0,5 s após o início do tráfego, mas, na versão do piloto, reduziu a carga de
  ~10 para ~2,7 CPUs; o `cgroup` por pesos protegeu o Nginx sem esse custo. H4 não foi sustentada.
- Com 3 repetições nenhum teste estatístico pode ser significativo (menor p possível = 0,1).

Detalhes e problemas metodológicos: `docs/relatorio_piloto.md`.

## Desenho experimental (coleta definitiva)

| Item | Valor |
|---|---|
| Modos | sem isolamento; afinidade (`taskset`); cgroups por pesos; prioridade (`nice`); **adaptativo** |
| Níveis de contenção | 0, K/2, K, 2K processos do `stress-ng`; com K = 4 CPUs: **0, 2, 4, 8** |
| Confinamento | Nginx, cliente e `stress-ng` restritos às CPUs 0..K−1 (`--cpus 4`); orquestrador e monitor nas demais |
| Governador de CPU | `performance` durante a rodada (restaurado ao final) |
| Configurações | 5 × 4 = 20 |
| Repetições | 30 por configuração, 30 s cada, 600 execuções (~6 h; com janela de 10 s, ~2 h) |
| Carga | 20 espectadores, ~5 req/s cada, 20 segmentos de 400 KB (aleatórios; **não** é HLS/DASH real) |
| Ordem | sorteada com semente registrada; aquecimento 2 s; resfriamento entre execuções; nenhuma rodada sobrescreve outra |

### Métricas

Latência (média, P95, P99), vazão, rebuffering (fração de segmentos acima de 20 ms; limites menores podem ser
recalculados a partir de `resultados/brutos/amostras/`), **espera do Nginx na fila** (`run_delay` em ms/s), **CPU obtida
pela carga** (custo da mitigação), uso de CPU, trocas de contexto, PSI, ações e tempo de reação do controlador.

### Estatística

Unidade de análise = execução. Mediana, IQR e IC 95% da mediana (bootstrap, 10 000 reamostragens); cada modo contra
"sem isolamento" no mesmo nível por Mann–Whitney bilateral, delta de Cliff e correção de Holm; correlação de Spearman
entre espera e P99.

## Mitigação adaptativa (modo `adaptativo`)

`orquestrador/controlador.py`, a cada 200 ms: lê a espera do worker do Nginx na fila (`/proc/PID/schedstat`); se passar do
limiar por 2 janelas seguidas, sobe um degrau; se ficar abaixo do limiar baixo por 10 janelas, relaxa. Degraus:

| Degrau | Peso do Nginx | Peso da carga | Teto da carga |
|---|---|---|---|
| 0 | 100 | 100 | — |
| 1 | 400 | 10 | — |
| 2 | 400 | 10 | 50% das CPUs |
| 3 | 400 | 10 | 25% |
| 4 | 400 | 10 | 10% |

Só atua nos grupos do experimento (`so_servidor`, `so_carga`). `--ctl-observar` só registra a decisão.
Limiares: `--ctl-alto` (0,02) e `--ctl-baixo` (0,005), valores iniciais **a calibrar** na máquina de coleta com
`--ctl-observar` e `analise/resumo_controlador.py`.

`workloads/fila_cpu.bt` (bpftrace, opcional, `--ebpf`) mede a mesma espera por tracepoints do escalonador. Hoje serve para
**validar** o `schedstat`; alimentar o controlador com ele é trabalho futuro. O `sched_ext` é suportado pelo kernel do Davi,
mas não é usado.

## Como executar

Passo a passo completo, calibração e solução de problemas: **`docs/como_rodar.md`**. Resumo (Linux, `sudo`, internet):

```bash
sudo CPUS=4 ESPECTADORES=20 NIVEIS="0 8" bash executar_piloto.sh 1 6    # teste rápido (~3 min)
sudo CPUS=4 ESPECTADORES=20 bash executar_piloto.sh 30 30                # coleta definitiva (~6 h)
python3 analise/estatistica.py --rodadas N --nome definitiva             # estatística e figuras
```

## Estrutura do repositório

```
orquestrador/   run_experimento.py (orquestração), controlador.py (mitigação adaptativa)
workloads/      cliente_streaming.py, gerar_segmentos.sh, fila_cpu.bt (eBPF)
configs/        nginx.conf.tpl
analise/        analisar.py (figuras do piloto), estatistica.py (tratamento final), resumo_controlador.py
resultados/     brutos/ (CSV por rodada, amostras por requisição, logs do controlador)
docs/           como_rodar.md, ambiente.md, relatorio_piloto.md
latex/          artigo.tex, artigo.pdf, figuras/
executar_piloto.sh
```

Dados: `resultados/brutos/rodadaN_<data>.csv` (uma linha por execução; colunas incluem `descartada` e `obs`),
`..._meta.json` (semente, argumentos, kernel), `amostras/rN_xxx.csv.gz` (latência de cada requisição),
`controlador/rN_xxx.csv` (sinal e degrau a cada 200 ms). Rodadas nunca são sobrescritas.

## Limitações conhecidas

Cliente sintético na mesma máquina; uma única máquina e kernel; limiares do controlador ainda não calibrados para a
máquina de coleta; sobrecarga do eBPF não medida; `stress-ng` é carga puramente de CPU; execuções de rodadas com
parâmetros diferentes (ex.: intervalo entre requisições) não são comparáveis. Ver "Ameaças à Validação" no artigo.
