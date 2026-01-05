# Gnome Linux Migration Tool

Ferramenta baseada em TUI (Terminal User Interface) para automatizar o inventário, backup e restauração de um ambiente GNOME Linux. Facilita a migração entre instalações Debian/Ubuntu, preservando aplicações, configurações de sistema e dados pessoais.

## Funcionalidades

*   **Inventário Automático**: Detecta pacotes APT, Flatpaks, fontes de usuário, scripts Nautilus e chaves SSH/GPG.
*   **Backup Seletivo**: Permite escolher exatamente quais pastas da `home` e quais configurações de sistema incluir.
*   **Interface Gráfica no Terminal**: Navegação fácil via abas e mouse.
*   **Restauração Autônoma**: Gera um script `restore.py` independente dentro do backup, eliminando a necessidade de instalar a ferramenta na máquina de destino.

## Instalação

Pré-requisitos: Python 3.10+ e `venv`.

1. Clone o repositório e entre na pasta:
   ```bash
   git clone <URL-DO-REPO>
   cd linux-gnome-migration
   ```

2. Crie um ambiente virtual Python:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

## Uso

### Backup (Máquina de Origem)

A ferramenta requer privilégios de `sudo` para ler configurações de sistema (como `/etc/NetworkManager`) e garantir acesso completo aos arquivos do usuário.

1. Execute a aplicação apontando para o Python do ambiente virtual:
   ```bash
   sudo ./venv/bin/python main.py
   ```

2. **Navegue pela Interface**:
   A interface é dividida em Abas:
   *   **System & Apps**: Selecione pacotes (APT/Flatpak), configurações de sistema (Rede, Fontes APT) e credenciais (SSH/GPG).
   *   **Personal Data (Home)**: Veja o caminho detectado da sua home e marque as subpastas (Documentos, Imagens, etc.) que deseja incluir. O tamanho estimado é exibido ao lado.
   *   **Output Settings**: Defina o diretório onde o arquivo de backup `.tar.gz` será salvo.

3. Clique em **Start Backup** para iniciar.
   *   Uma barra de progresso mostrará o andamento.
   *   Ao finalizar, o caminho do arquivo gerado será exibido.

### Restauração (Máquina de Destino)

1. Transfira o arquivo `.tar.gz` gerado para a nova máquina.
2. Extraia o conteúdo:
   ```bash
   tar -xzf migration_backup_YYYYMMDD_HHMMSS.tar.gz
   cd migration_backup_...
   ```
3. Execute o script de restauração com `sudo`:
   ```bash
   sudo ./restore.py
   ```
   > O script irá reinstalar os programas listados, restaurar repositórios e copiar seus arquivos de volta para as pastas corretas, ajustando as permissões automaticamente.

## Estrutura do Projeto

*   `src/`: Módulos principais (Scanner, Backup Manager, TUI).
*   `restore_template.py`: Template usado para gerar o script de restauração embutido.
*   `main.py`: Ponto de entrada da aplicação.
