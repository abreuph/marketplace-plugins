# Contribuir com plugins

Este é um catálogo público. Quem puder ler o repositório poderá acessar os arquivos publicados.

## Fluxo atual pelo GitHub

1. Colaboradores com permissão de escrita podem publicar conforme as regras da branch.
2. Os demais participantes criam um fork, adicionam o plugin em uma branch e abrem um pull request para `main`.
3. Uma contribuição só entra no catálogo após ser integrada. Pull requests em rascunho devem ser marcadas como prontas antes de solicitar revisão.

Usar o Bithub não concede permissão de escrita no GitHub. Não existe token compartilhado do mantenedor.

## Formato

Copie os arquivos do plugin para `plugins/<nome>/` e adicione uma entrada no array `plugins` de `.bithub-plugin/marketplace.json`, com nome, descrição, versão e `source` apontando para `./plugins/<nome>`.

Preserve arquivos de licença e autoria. Publique apenas conteúdo que você pode redistribuir.

## Revisão de conteúdo

Não inclua `.git`, `node_modules`, links simbólicos, credenciais ou arquivos privados. Nomes como `.env*`, `*.pem`, `*.key`, `id_rsa*`, `*.p12` e `credentials*` exigem remoção antes de publicar. Verificar nomes não substitui revisar o conteúdo.

Cada snapshot é limitado a 2.000 arquivos, 100 MiB de conteúdo e 25 MiB compactados. O workflow de validação verifica manifesto, caminhos, nomes duplicados, arquivos sensíveis, links e limites sem executar recursos dos plugins. Execute localmente com Python 3.12:

```sh
python -m unittest discover -s scripts -p 'test_*.py'
python scripts/validate_catalog.py
```

A validação automática não substitui a revisão de conteúdo, autoria e licença.

Hooks e servidores MCP podem executar código na máquina de quem instalar. Isso deve estar claro na descrição e na revisão. Não execute código do plugin para validar uma contribuição.

## Atualizações e retirada

Mudanças devem preservar os outros plugins e entradas. Não substitua um plugin de outra origem apenas porque tem o mesmo nome. Atribuição de autor não concede nem retira permissões do repositório.

Retirar uma entrada impede novas instalações pelo catálogo; não remove cópias já instaladas. Arquivos removidos podem continuar no histórico Git.
