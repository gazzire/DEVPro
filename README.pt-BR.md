# DEVPro

[![Read in English](https://img.shields.io/badge/Read%20in-English-2ea44f)](README.md)

Revisor de código que roda no seu computador. Python 3.10+, sem instalar mais nada.

O código revisado nunca é executado, e senhas e chaves encontradas aparecem escondidas.

## Usar

```powershell
python -m devpro C:\path\to\project
```

Acha chaves e senhas escritas no código. A linha com `devpro: ok` é aceita.

- Python: injeção de SQL, `eval`, `shell=True`, certificado desligado, `pickle`, `yaml.load`.
- `--changes` olha só o que mudou desde o último commit; `--changes main`, o ramo todo.
- Sites (JS, TS, HTML, Vue): XSS, SQL montado com texto, `eval`, certificado desligado, `debugger`.
- Arduino, ESP32, C, C++ e Kotlin: chaves e senhas escritas no código, inclusive a do Wi-Fi.
- PHP e WordPress: injeção de SQL, saída sem limpar (XSS), gravação sem nonce (CSRF), REST e AJAX sem conferir permissão, envio de arquivo sem conferir o tipo.
- GitHub Actions: ação de terceiro sem commit fixo, `write-all`, falta de `permissions`, `secrets: inherit`, texto de fora dentro de comando (injeção), `pull_request_target` rodando código de quem mandou, download rodado direto, máquina própria em pedidos, tarefa sem limite de tempo, comandos aposentados.
- PowerShell: texto rodado como código, baixar e executar, apagar pasta a partir de variável vazia, laço sem saída, script que reabre a si mesmo, certificado desligado, erro de escrita (o PowerShell só lê o arquivo).
- Java e Android: SQL montado com texto, certificado aceito sem conferir, WebView exposta, comando montado com texto, hash e criptografia fracos, erro engolido, `AndroidManifest.xml` inseguro.

## Skills e MCP

```powershell
python -m devpro C:\caminho\da\skill --agents
```

Confere o que um assistente obedece ou roda. Aponta:

- caracteres invisíveis que escondem uma ordem.
- ordens para largar as regras ou agir sem contar ao usuário, mesmo em comentário escondido.
- comandos que baixam e já executam, comandos embaralhados, apagar tudo, leitura de chaves guardadas e endereços usados para levar dados.
- configuração MCP arriscada: abre pelo terminal, pacote sem versão fixa, http sem proteção, ferramenta que roda sem pedir.

Uma ferramenta pode mudar depois que você confiou nela. Guarde como está agora, e o `--agents` lista o que mudou:

```powershell
python -m devpro C:\caminho\da\skill --pin
```

## JSON e SARIF

`--format json` ou `--format sarif` entrega os mesmos apontamentos para outras ferramentas.

## Bibliotecas

```powershell
python -m devpro C:\path\to\project --deps
```

Lista as bibliotecas e versões exatas de `requirements*.txt`, `poetry.lock`, `uv.lock`, `package-lock.json` e `composer.lock`.

Falhas conhecidas dessas bibliotecas, e a versão que corrige:

```powershell
python -m devpro C:\path\to\project --advisories
```

Esta usa a internet: só nomes e versões das bibliotecas, nunca o código, vão para a base pública [OSV](https://osv.dev).

Nomes que não existem (invenção comum de IA), versões que não estão fixas e bibliotecas abandonadas (marcadas como obsoletas ou sem lançamento há dois anos):

```powershell
python -m devpro C:\path\to\project --exists
```

Lê `requirements*.txt`, `pyproject.toml` e `package.json`. Só os nomes vão para o PyPI e o npm.

## Olhar um projeto público

```powershell
python -m devpro --github dono/nome
```

Baixa uma cópia (precisa do git), revisa, confere as bibliotecas e diz se o projeto aceita denúncia em particular. Nada é executado nem atacado. Apontamento é suspeita, não prova.

## Avisar uma falha com responsabilidade

```powershell
python -m devpro C:\path\to\project --draft app/login.py:42
```

Escreve o rascunho (em inglês) de uma denúncia particular para um apontamento. Nada é enviado. Confirme a falha à mão antes, e avise em particular.

## Ligar ao assistente

```powershell
pip install .
```

```powershell
claude mcp add devpro -- devpro-mcp
```

Para o servidor usar uma cópia fixa, que não muda quando o ramo muda (rode de novo após atualizar; ele mostra o comando para ligar):

```powershell
python -m devpro.install
```

As regras não acham erro de lógica: a [skill](skills/devpro/SKILL.md) faz o assistente ler o código também.

## Conferir a documentação

```powershell
python -m devpro C:\path\to\project --docs
```

Compara os arquivos `.md` com o projeto: links quebrados e arquivos ou pastas que não existem mais, e comandos (`python`, `node`, `npm run`) que apontam para o nada. Também lista opções dos exemplos que o programa não aceita e opções do programa que nenhuma página explica. Links da internet não são abertos.

## Sobras antes de entregar

```powershell
python -m devpro C:\path\to\project --leftovers   # também função vazia, "não implementado" e código cortado
python -m devpro C:\path\to\project --translations   # texto faltando, {nome} perdido, arquivo que não abre
```

Pendências anotadas (`TODO`, `FIXME`), endereços de exemplo (`example.com`), texto de enchimento e espaços que ficaram por preencher. Pastas de teste e de exemplo não são conferidas.

## A mesma versão em todo lugar

```powershell
python -m devpro C:\path\to\project --versions
```

Compara a versão no CHANGELOG, no `pyproject.toml`, no `package.json`, no `__version__` e na linha de versão do README.

## Arquivos grandes e código repetido

```powershell
python -m devpro C:\path\to\project --big
```

Arquivos com mais de 500 linhas e trechos de 12 linhas ou mais escritos duas vezes. Pastas de cópia e de backup ficam de fora. Nada é alterado.

## Variáveis que faltam no arquivo de exemplo

```powershell
python -m devpro C:\path\to\project --env
```

Variáveis de ambiente que o código lê e o `.env.example` não declara. O `.env` de verdade nunca é aberto.

## Salvar o relatório

```powershell
python -m devpro C:\path\to\project --out relatorio.txt
```

Grava o relatório em um arquivo novo. Arquivo que já existe nunca é sobrescrito.

`--format json` (ou `sarif`) também vale com `--docs`.

## Login

Em Python (Flask e FastAPI), avisa endereços que gravam ou apagam sem sinal de conferir quem está logado. É suspeita: confira no código.

A mesma conferência vale para Node com Express (`app.post`, `router.delete`...).

## Programas que usam IA

- Texto do usuário misturado nas instruções do modelo (injeção de comando na IA), em Python e JavaScript.

- Resposta do modelo rodada como código ou comando, usada em consulta ao banco ou mostrada como HTML.

- Modelo de IA carregado de um jeito que pode rodar código escondido (`torch.load`, `joblib.load`, `trust_remote_code`).

## Consultas lentas

Avisa consulta ao banco repetida dentro de laço (Python e JavaScript).

## Comparar rodadas de teste

```powershell
python -m devpro --compare-tests antes.xml agora.xml
```

Lê dois relatórios JUnit XML (`pytest --junitxml=agora.xml`) e lista falhas novas, testes que passaram a ser pulados, casos que sumiram e os que voltaram a passar. Nenhum teste é rodado.

O `--docs` também avisa link para uma seção (`pagina.md#titulo`) que não existe.

## Descrição da API

```powershell
python -m devpro C:\path\to\project --api openapi.json
```

Compara os endereços do código (Flask, FastAPI, Express) com a descrição OpenAPI em JSON: o que falta de cada lado.

## Bibliotecas novas numa mudança

```powershell
python -m devpro C:\path\to\project --new-deps main
```

Lista as bibliotecas incluídas ou com versão trocada desde `main` (arquivos de trava e `package.json`).

## Risco de uma mudança

```powershell
python -m devpro C:\path\to\project --risk main   # também lista função pública removida ou mudada
```

Diz risco alto, médio ou baixo e o porquê: apontamentos graves, arquivos de login, automação, servidor ou banco, bibliotecas novas, tamanho. Não substitui ler o código.

## Problemas de tela

Em arquivos HTML e Vue a revisão também avisa imagem sem `alt`, botão e link sem nome, página sem idioma, zoom bloqueado e `tabindex` maior que zero.

## Conferir antes de cada commit

```powershell
python -m devpro C:\path\to\project --hook
```

Instala um gancho do git que para o commit com chave exposta ou outro problema grave. Um gancho que já existe nunca é trocado. `--staged` faz a mesma conferência na hora.

## Revisar um pedido (pull request)

```powershell
python -m devpro --pr dono/nome#12
```

Baixa uma cópia de um projeto público, revisa só o que o pedido traz e diz o risco. Nada é rodado e nada é publicado.

## Revisar todos os pedidos abertos

```powershell
python -m devpro --prs dono/nome --out relatorio.md
```

Um relatório só, do mais arriscado ao menos, com até 20 pedidos abertos de um projeto público. Sem token, nada é publicado.

## Nota

Uma nota de 0 a 100 e os cinco problemas que mais tiram ponto. Só conta o que as regras fixas acham.

```
python -m devpro C:\path\to\project --score
```

## Erros de lógica em Python

A revisão também aponta laço `while` que não tem como terminar e função que devolve valor num caminho e nada no outro.

## Registro de um build que falhou

Junta as falhas iguais e diz qual linha ler primeiro, além do que foi pulado ou repetido. Senhas ficam ocultas.

```
python -m devpro --log build.log
```

## Saída curta de um comando

Linhas repetidas viram uma e uma saída muito longa fica com o começo, o fim e as falhas, para o assistente gastar menos tokens. Senhas ficam ocultas. Use `-` para receber de outro comando.

```
python -m devpro --short saida.txt
npm test 2>&1 | python -m devpro --short -
```

## Licenças das bibliotecas

Agrupa as bibliotecas pelo que a licença exige: abrir o seu código, abrir o que mudar na biblioteca, manter o aviso, ou não identificada. Lê só o que está no disco. Não é parecer jurídico.

```
python -m devpro pasta/do/projeto --licenses
python -m devpro lancamento.zip --licenses    # quais avisos faltam no pacote
```

## Erros de um registro JSONL

Os cinco códigos de erro mais repetidos e a primeira linha de cada um.

```
python -m devpro --jsonl app.jsonl
```

## Escrever o texto do pedido

Título e descrição a partir dos commits e arquivos do ramo, com o risco e os testes mexidos.

```
python -m devpro C:\path\to\project --pr-text main
```

## Segredo que vai ao navegador

A revisão avisa quando uma variável com prefixo público (`VITE_`, `NEXT_PUBLIC_`, `REACT_APP_`, `EXPO_PUBLIC_`, `NUXT_PUBLIC_`, `PUBLIC_`) tem nome de segredo, senha ou chave de serviço: o valor dela é copiado para a página.

## Endereços e funções sem explicação

Lista cada endereço Flask, FastAPI e Express, diz quais não mostram sinal de login e aponta funções públicas sem docstring.

```
python -m devpro C:\path\to\project --routes
```

## Código de servidores MCP

O `--agents` também lê o código de servidores MCP (Python, JavaScript, TypeScript) e avisa quando o que o assistente manda vai direto para um arquivo, um endereço ou um comando, ou quando o servidor escuta em `0.0.0.0`.

## Arquivos que mudam juntos

```
python -m devpro C:\caminho\do\projeto --pairs main
```

Lê o histórico do git e avisa quando ficou de fora um arquivo que costuma mudar junto com os que você mexeu. Sem mudança, lista os pares mais fortes.

## Testes que nunca falham

A revisão aponta teste em Python sem conferência, ou conferindo algo que é sempre verdadeiro.


O `--translations` também lê arquivos `.arb` do Flutter e aponta textos vazios.

## Títulos

O `--docs` também avisa título repetido dentro da mesma parte e seção sem nada embaixo.
