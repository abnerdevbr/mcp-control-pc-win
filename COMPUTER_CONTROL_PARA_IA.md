# Guia das ferramentas Computer Control para IA

Este documento define como uma IA deve usar o servidor MCP
`computer-control` deste projeto para observar e controlar o computador
Windows.

## Resumo

O servidor usa PyAutoGUI e pywinauto para controlar a tela principal e janelas
reais já abertas no Windows.

- Funciona apenas no Windows.
- Controla a tela visível ao usuário.
- Não inicia programas fechados.
- Não executa comandos de shell.
- Não acessa arquivos diretamente.
- Não controla uma tela remota que não seja visível no ambiente.

## Regras operacionais

1. Antes de interagir, obtenha `get_screen_size`.
2. Para trabalhar em uma aplicação específica, execute
   `list_open_windows`, escolha o `handle` correto e execute
   `focus_window`.
3. Use `take_screenshot` antes e depois de ações importantes para confirmar o
   estado da interface.
4. Use coordenadas dentro da resolução obtida.
5. Prefira `move_mouse` antes de clicar quando o objetivo for verificar o
   posicionamento ou preparar uma interação.
6. Sempre confirme o resultado visual após clicar, digitar ou pressionar teclas.
7. Não repita automaticamente uma ação que produziu erro ou estado inesperado.
8. Não tente realizar uma ação sem supervisão humana quando ela puder alterar,
   enviar, apagar, comprar, publicar ou confirmar dados.

## Sistema de coordenadas

- A origem `(0, 0)` é o canto superior esquerdo da tela principal.
- `x` cresce da esquerda para a direita.
- `y` cresce de cima para baixo.
- As coordenadas devem ser números inteiros.
- `x` deve estar entre `0` e `width - 1`.
- `y` deve estar entre `0` e `height - 1`.

Exemplo para uma tela de `1920x1080`:

- Centro: `(960, 540)`
- Canto superior esquerdo: `(0, 0)`
- Canto inferior direito: `(1919, 1079)`

## Fluxo recomendado

```text
1. get_screen_size
2. list_open_windows
3. focus_window(handle)
4. take_screenshot
5. move_mouse / click / type_text / press_key / scroll
6. take_screenshot
```

Use esse fluxo como padrão. Quando não houver necessidade de uma aplicação
específica, ainda obtenha o tamanho da tela antes das ações por coordenadas.

## Catálogo das ferramentas

### `get_screen_size`

Consulta a resolução da tela principal.

Parametros:

- Nenhum.

Retorno:

```json
{
  "width": 1920,
  "height": 1080
}
```

Uso:

- Executar primeiro em cada nova sessão de controle.
- Validar todas as coordenadas antes de usar `move_mouse` ou `click`.

Anotação: operação somente leitura.

### `take_screenshot`

Captura a tela principal como uma imagem PNG.

Parametros:

- Nenhum.

Retorno:

- Uma imagem PNG.

Uso:

- Observar a interface.
- Identificar elementos antes de calcular coordenadas.
- Confirmar o resultado de uma ação.

Anotação: operação somente leitura.

### `list_open_windows`

Lista somente janelas visíveis do Windows.

Parametros:

- Nenhum.

Retorno esperado:

```json
[
  {
    "title": "Editor",
    "handle": 123,
    "process_id": 456,
    "is_minimized": false
  }
]
```

Campos:

- `title`: texto visível no título da janela.
- `handle`: identificador inteiro usado por `focus_window`.
- `process_id`: identificador do processo associado à janela.
- `is_minimized`: indica se a janela está minimizada.

Uso:

- Atualize a lista imediatamente antes de escolher uma janela.
- Não reutilize um `handle` de uma consulta antiga.
- Janelas sem título não são incluídas.
- Uma janela fechada não pode ser ativada por esta ferramenta.

Anotação: operação somente leitura.

### `focus_window`

Restaura uma janela minimizada e a ativa.

Parametros:

```json
{
  "handle": 123
}
```

Validacoes:

- `handle` deve ser um inteiro positivo.
- O handle deve pertencer a uma janela ainda aberta e visível.

Retorno:

- Texto confirmando o título da janela ativada.

Uso:

- Passe apenas um `handle` retornado por `list_open_windows`.
- Se a janela não for encontrada, execute `list_open_windows` novamente.
- Esta ferramenta ativa uma janela existente; não abre ou cria o programa.

Anotação: pode alterar o foco da janela, mas não modifica dados da aplicação.

### `move_mouse`

Move o cursor do mouse para uma coordenada visível.

Parametros:

```json
{
  "x": 960,
  "y": 540,
  "duration": 0.2
}
```

Regras:

- `x` e `y`: inteiros dentro da tela.
- `duration`: número entre `0` e `2.0` segundos.
- `duration` pode ser omitida; o padrão é `0.2`.

Uso:

- Posicionamento preventivo.
- Hover em menu ou tooltip.
- Preparação para uma ação visual.

Não use `move_mouse` para arrastar elementos; não existe uma ferramenta
específica de arrastar na implementação atual.

Anotação: não destrutiva, mas não idempotente.

### `click`

Clica em uma coordenada da tela principal.

Parametros:

```json
{
  "x": 960,
  "y": 540,
  "button": "left",
  "clicks": 1
}
```

Regras:

- `x` e `y`: inteiros dentro da tela.
- `button`: `left`, `right` ou `middle`.
- `clicks`: somente `1` ou `2`.
- `button` pode ser omitido; o padrão é `left`.
- `clicks` pode ser omitido; o padrão é `1`.

Uso:

- Clique simples: `clicks: 1`.
- Duplo clique: `clicks: 2`.
- Menu de contexto: `button: "right"`.

Anotação: operação potencialmente destrutiva e não idempotente. Clique apenas
após confirmar que a coordenada corresponde ao elemento correto.

### `type_text`

Digita texto na janela que estiver com o foco.

Parametros:

```json
{
  "text": "exemplo",
  "interval": 0.02
}
```

Regras:

- `text` deve ter entre `1` e `500` caracteres.
- Aceita somente caracteres ASCII imprimíveis.
- Não aceita acentos, caracteres Unicode ou caracteres de controle.
- `interval`: número entre `0` e `0.2` segundos.
- `interval` pode ser omitido; o padrão é `0.02`.

Caracteres inválidos incluem `á`, `ç`, `~`, quebra de linha e emoji.

Uso:

- Digite em campos já focados e verificados.
- Prefira textos curtos e seguros.
- Quando houver campo de seleção, use o clique apropriado antes de digitar.
- Confirme o texto digitado por captura da tela.

Anotação: operação potencialmente destrutiva e não idempotente.

### `press_key`

Pressiona uma tecla permitida.

Parametros:

```json
{
  "key": "enter"
}
```

Valores permitidos:

```text
enter
tab
esc
backspace
delete
space
up
down
left
right
home
end
pageup
pagedown
```

Regras:

- O valor é normalizado para letras minúsculas.
- Teclas como `f12`, `ctrl`, `alt` e combinações não são permitidas.
- Não existe suporte à execução de combinações de teclas.

Uso seguro:

- Navegação com `tab`, setas, `home` e `end`.
- Confirmação somente após o contexto ser verificado.
- `esc` para cancelar uma ação ou fechar um popup quando apropriado.

Anotação: operação potencialmente destrutiva e não idempotente.

### `scroll`

Rola a janela que estiver com o foco.

Parametros:

```json
{
  "amount": 3
}
```

Regras:

- `amount` deve ser diferente de zero.
- Valor mínimo: `-5`.
- Valor máximo: `5`.
- Valor positivo: normalmente rola para cima.
- Valor negativo: normalmente rola para baixo.

Uso:

- Aumentar ou diminuir gradualmente o conteúdo visível.
- Evite valores maiores que `5`; repita a rolagem em passos menores.

Anotação: operação potencialmente destrutiva e não idempotente.

## Tratamento de erros

Se uma ferramenta retornar erro:

- Leia a mensagem antes de repetir.
- Corrija o parâmetro invalido.
- Atualize a resolução ou a lista de janelas quando o erro mencionar isso.
- Não aumente coordenadas ou repita o clique sem novo contexto visual.
- Use `take_screenshot` para verificar se o estado da interface mudou.

Erros comuns:

- Coordenada fora da tela.
- Coordenada fora do intervalo de `0` até `width - 1` ou
  `height - 1`.
- Texto Unicode ou não imprimível em `type_text`.
- Texto vazio ou maior que 500 caracteres.
- Tecla não permitida em `press_key`.
- Handle positivo que não pertence mais a uma janela aberta.
- Rolagem igual a zero ou com módulo maior que `5`.
- Duração de movimento maior que `2.0` segundos.
- Intervalo de digitação maior que `0.2` segundos.

## Ferramentas para ler documentos

O servidor oferece leitura local somente leitura para os formatos abaixo.

### `list_document_files`

Lista documentos suportados em uma pasta.

Parametros:

```json
{
  "directory": ".",
  "recursive": false
}
```

- `directory`: pasta local, relativa ou absoluta.
- `recursive`: inclui subpastas quando verdadeiro.

Retorno:

- `path`: caminho completo do arquivo.
- `name`: nome do arquivo.
- `extension`: extensão normalizada.
- `size_bytes`: tamanho em bytes.

### `read_document`

Le o conteúdo textual de um documento local.

Parametros:

```json
{
  "path": "C:\\Users\\Usuario\\Documents\\relatorio.pdf",
  "sheet": null,
  "page_start": 1,
  "page_end": null
}
```

- `path`: caminho relativo ou absoluto do documento.
- `sheet`: nome da aba para arquivos Excel; omitido le todas as abas.
- `page_start`: primeira página PDF; começa em `1`.
- `page_end`: última página PDF; omitido le até a última página.

Retorno:

- `path`, `name`, `extension` e `size_bytes`.
- `text`: texto extraído.
- `truncated`: indica se o texto ultrapassou o limite.
- PDF: `pages` e `selected_pages`.
- Excel: `sheet_names`.

Formatos suportados:

| Categoria | Extensões |
|---|---|
| Texto | `.txt`, `.csv`, `.tsv`, `.md`, `.markdown`, `.json` |
| Estruturado | `.xml`, `.html`, `.htm` |
| PDF | `.pdf` |
| Word | `.docx`; `.doc` usa LibreOffice |
| Excel | `.xlsx`, `.xls` |
| Office aberto | `.rtf`, `.ods`, `.odt`; usam LibreOffice |

Observações:

- O limite de arquivo é `100 MB`.
- O texto retornado é limitado a `250.000` caracteres.
- PDF pode ser lido por intervalo de páginas.
- Excel pode ser filtrado pelo nome exato da aba.
- `.xlsx` usa `openpyxl`.
- `.xls` usa `xlrd`.
- `.docx` preserva parágrafos e linhas de tabelas.
- `.doc`, `.rtf`, `.ods` e `.odt` usam LibreOffice em modo headless quando
  `soffice` está disponível no computador.
- Documentos protegidos por senha ou com texto apenas como imagem podem não
  produzir conteúdo extraível.
- XML retorna tags e textos principais; não preserva todo o layout original.

Fluxo recomendado para documentos:

```text
1. list_document_files(directory="C:\\caminho", recursive=false)
2. Escolher o campo path do resultado
3. read_document(path=path)
4. Para PDF: informar page_start e page_end
5. Para Excel: informar sheet com o nome exato da aba
```

Anotação: operações somente leitura.

## Segurança

- O PyAutoGUI possui fail-safe ativado.
- Mover o cursor para um canto da tela pode interromper uma ação.
- Não use as ferramentas para dados confidenciais sem autorização explícita.
- Não envie formulários, execute pagamentos ou confirme exclusões sem supervisão.
- Não considere o sucesso do servidor como confirmação visual da tarefa.
- Sempre capture a tela para confirmar ações relevantes.

## Exemplo de sequência segura

Objetivo: abrir o campo de busca de uma janela já conhecida.

```text
1. get_screen_size
2. list_open_windows
3. Escolher o handle da janela desejada
4. focus_window(handle)
5. take_screenshot
6. move_mouse(x, y)
7. click(x, y)
8. type_text(text="texto ASCII")
9. press_key(key="enter")
10. take_screenshot
```

As coordenadas devem ser calculadas a partir da captura mais recente e devem
estar dentro da resolução da tela principal.
