# Controle do computador via MCP

Servidor MCP local em Python que permite a uma IA observar e controlar a tela
visível usando PyAutoGUI. As ferramentas disponíveis são: capturar a tela,
consultar resolução, mover o cursor, clicar, digitar texto ASCII, pressionar
teclas de navegação e rolar a janela em foco.

## Requisitos

- Windows
- Python 3.10 ou superior
- `pip` (incluído com Python)
- VS Code com suporte a servidores MCP

## Instalação

No terminal, na pasta do projeto:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

O arquivo `.vscode/mcp.json` registra o servidor para o VS Code. Depois da
instalação, reinicie ou inicie o servidor `computer-control` na interface MCP.

## Segurança e limitações

- O servidor só atua na tela visível; não executa comandos de shell nem acessa
  arquivos por conta própria.
- O PyAutoGUI mantém o fail-safe ativo: mover o cursor para um canto da tela
  interrompe uma ação em andamento. Encerre o servidor para interromper o uso.
- Revise cada ação proposta pela IA e não o deixe operar sem supervisão.
- As ferramentas de leitura são marcadas como somente leitura; ações que podem
  alterar a janela são sinalizadas ao host MCP como potencialmente destrutivas.
  Essa sinalização não substitui a revisão humana.
- Cliques, digitação e rolagem podem alterar dados na janela em foco. O servidor
  limita algumas ações, mas não consegue determinar se uma tela está segura.
- `type_text` aceita apenas ASCII, pois `pyautogui.write` não oferece digitação
  confiável de caracteres Unicode.

## Execução manual

```powershell
.\.venv\Scripts\python.exe -m computer_mcp.server
```

O processo usa o transporte MCP `stdio`; normalmente ele é iniciado pelo host
MCP (como o VS Code), não por um terminal interativo.
