# Fontes consultadas em 04/12/2026

- Alpine releases: https://alpinelinux.org/releases/ — série 3.25 lançada 03/12/2026, suporte main/community até 01/11/2028.
- Alpine Security Tracker: https://security.alpinelinux.org/ — informa origem secdb e atualização a partir de secfixes; índice consultado ainda lista 3.24, não 3.25.
- SecDB direta: https://secdb.alpinelinux.org/v3.25/main.json — HTTP 403 no shell; web também não acessou. Não utilizado mirror alternativo não autorizado.
- Aports oficial espelhado no GitHub: https://github.com/alpinelinux/aports/tree/543186372fc844828ba9569eff60253161ff6975/main — receitas APKBUILD fixadas pelo commit da branch 3.25-stable obtido via git ls-remote; secfixes de todas as dez origens armazenados. As 16 versões instaladas correspondem às receitas. Fonte direta da distribuição.
- OpenSSL oficial: https://openssl-library.org/news/vulnerabilities-3.5/index.html — advisories de 24/11/2026 e 01/12/2026 listam, entre outros, CVE-2026-107494 e CVE-2026-120666 como corrigidos em 3.5.10; 3.5.9 upstream pertence ao intervalo afetado. Gravidade do fornecedor pode diferir do Trivy; não reclassificar os resultados do scanner.
- zlib oficial: https://zlib.net/ChangeLog.txt — 1.4 (04/11/2026) registra correção de CVE-2026-4738 em infback9; a fonte de build Node consultada não lista infback9. Não inferir ausência de todos os problemas para o fork integrado.
- Node oficial: https://nodejs.org/en/blog/release/v22.23.5 — lançamento de segurança 11/11/2026; inclui CVE-2026-123862 na integração zlib. Não prova correção dos advisories OpenSSL posteriores.
- Node anúncio: https://nodejs.org/en/blog/vulnerability/december-2026-security-releases — em 02/12/2026 anunciou atualização de segurança da linha 22.x para 09/12/2026, gravidade máxima alta; detalhes específicos ainda não disponíveis nesta data. Não presumir que corrigirá todos os itens desta análise.
- Node fonte fixada v22.23.5: https://github.com/nodejs/node/tree/v22.23.5/deps — VERSION.dat (OpenSSL 3.5.9), zlib.h (1.3.1) e zlib.gyp recuperados via raw.githubusercontent.com; verificar também process.versions e node_shared_* do binário efetivo.
