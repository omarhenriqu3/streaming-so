# Registro do ambiente

Só constam valores efetivamente observados. Campos "não registrado" devem ser preenchidos com os comandos do passo 2
de `docs/como_rodar.md` antes da coleta definitiva.

## Máquina de coleta (piloto rodada 5 e coleta definitiva): notebook Linux do Davi

| Item | Valor |
| --- | --- |
| Ambiente | Linux nativo (sem VM), máquina física |
| Notebook | Lenovo IdeaPad 1 15IAU7 |
| CPU | Intel Core i5-1235U, 12ª geração (confirmado com `lscpu`): 2 núcleos P com SMT + 8 núcleos E = 12 CPUs lógicas |
| Topologia | CPUs 0–1 e 2–3 são irmãs SMT (núcleos P, até 4,4 GHz); CPUs 4–11 são núcleos E (até 3,3 GHz). Região experimental = CPUs 0–3 |
| Versões | nginx 1.28.3, stress-ng 0.20.01, Python 3.14.4, bpftrace v0.25.0, cgroups v2 |
| Memória | 8 GB |
| Sistema operacional | Ubuntu 26.04.1 LTS (resolute) |
| Kernel | 7.0.0-43-generic (rodadas 4 a 8); 7.0.0-38-generic (rodadas 2 e 3) |
| `sched_ext` | suportado (`/sys/kernel/sched_ext` existe); `scx_lavd` não instalado |
| Governador de frequência | `performance` (registrado no `_meta.json` da rodada 5) |
| cgroups | não registrado (`stat -fc %T /sys/fs/cgroup`) |
| Nginx / stress-ng / Python / bpftrace | não registrado (`nginx -v`, `stress-ng --version`, `python3 --version`, `bpftrace --version`) |
| bpftrace | funcionou (rodada 60 de 08/11 gerou `controlador/r60_001_ebpf.csv`) |

| Rodada | Data | Responsável | Condições |
| --- | --- | --- | --- |
| 2 e 3 | 17/10/2026 | Davi | 20 espectadores, 8 s, 3 repetições, 4 modos, 12 CPUs livres |
| 4 | 08/11/2026 | Davi | teste rápido, 5 modos |
| 5 | 08/11/2026 | Davi | 60 execuções (5 modos × 4 níveis × 3), 20 espectadores, 8 s, 12 CPUs livres, intervalo 0,2 s |
| 7, 8 | 11/11/2026 | Davi | `--cpus 4`, 3 repetições × 8 s, níveis 0/2/4/8, 60 execuções válidas cada; base do artigo |
| 50, 60 | 08/11/2026 | Davi | calibração e execução com eBPF (intervalo padrão antigo 0,25 s; não comparáveis com a rodada 5) |
| 6, 7, 50, 60 (10/11) | 10/11/2026 | Davi | **todas falharam** (Nginx não iniciou); causa não confirmada; removidas do repositório |

## Container de desenvolvimento (rodada 1)

Usado só para validar o pipeline: container Linux na nuvem, 2 vCPUs (Intel Xeon 2,1 GHz), 8 GB, Ubuntu 24.04,
kernel 6.18, cgroups v1, Nginx 1.24, stress-ng 0.17. Também é onde o modo adaptativo e o `--cpus` foram testados.

## Tentativa em VM VirtualBox (descartada)

VM Ubuntu, 4 vCPUs, 2,6 GB de RAM, cgroups v2. As rodadas completas travaram por espera de E/S (problema 9 em
`docs/relatorio_piloto.md`). Nenhum dado dessa VM entrou nas análises.
