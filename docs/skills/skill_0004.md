# Prompt técnico de implementação — “03. Caixa” (`cash`)

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente a evolução do módulo **“03. Caixa” (`cash`)**, no app **`financial`**, do projeto **BrasilCondo**.

O código atual e as decisões de domínio aprovadas são as fontes de verdade. **Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, nomes de modelos, relações, campos, serviços, telas, permissões ou comportamentos que não tenham sido confirmados.

Divida o trabalho nas etapas **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Quando uma decisão essencial de domínio não puder ser determinada por evidências do código ou por regras já aprovadas, registre a pendência e aguarde esclarecimento.

## 1. Objetivo e escopo

Implementar o cadastro e a manutenção de lançamentos do Livro Caixa Físico pelo fluxo de CRUD adotado pelo app `financial`, incluindo:

- criação, consulta e exclusão;
- edição somente conforme decisão explícita sobre a divergência descrita neste prompt;
- validação de valores, datas, relações e competência no servidor;
- registro de autoria e auditoria;
- interface compatível com o Django Admin/Jazzmin ou outro fluxo existente, a confirmar na inspeção.

A solicitação inclui `releaseType=transfer` (“Transferência”), mas não define as regras de transferência. **Não implemente transferências nem crie novas estruturas para elas sem esclarecer e aprovar seu comportamento.**

Mantenha as alterações pequenas e limitadas ao módulo aprovado. Não faça refatorações fora do escopo.

## 2. Contexto técnico inicial

As informações recebidas indicam:

- Projeto: **BrasilCondo**.
- App: **`financial`**.
- Módulo: **`cash`**, apresentado como **“03. Caixa”**.
- Tecnologias possíveis: Django, Python, PostgreSQL, Django Admin/Jazzmin e Docker.
- O projeto pode utilizar DDD, Service Layer, Clean Architecture, Celery, RabbitMQ e Flower.

Confirme no repositório a estrutura, as versões, as dependências, os padrões e os fluxos reais. A presença de Celery, RabbitMQ ou Flower não justifica seu uso em operações síncronas de CRUD.

Não implemente validação de arquivos, caminhos, execução de shell, limpeza de arquivos, compactação ou notificações: não há requisito funcional de arquivos ou comandos para este módulo. Prepare integrações futuras somente quando houver necessidade aprovada, sem adicionar infraestrutura por precaução.

## 3. Campos e regras solicitados

Os nomes abaixo foram informados inicialmente. Confirme os nomes reais, tipos, relações, nulabilidade, escolhas e convenções antes de criar ou alterar modelos.

### 3.1 Aba “Principal”

#### `cashAccount` — Conta de Caixa

- Campo obrigatório.
- Seletor com busca, se houver recurso compatível já disponível.
- Relação informada: `ForeignKey` para `cashaccounts`.
- Foram sugeridos `on_delete=models.CASCADE` e `related_name="administrative"`.

Confirme o modelo real, seu app, a direção da relação, a política de exclusão e a adequação do `related_name`. Não copie os nomes sugeridos sem verificar as convenções e possíveis colisões.

A exclusão em cascata de uma conta que possui lançamentos pode eliminar o histórico financeiro. Inspecione a política atual e apresente o impacto. Não altere uma política existente nem adote `CASCADE` automaticamente; se a decisão não estiver resolvida no código ou no domínio, solicite esclarecimento. Considere como alternativas bloquear a exclusão de contas relacionadas ou desativá-las, mas trate-as como propostas a aprovar, não como decisões já tomadas.

#### `releaseType` — Tipo de Lançamento

- Campo obrigatório, com valores informados:
  - `inflow`: **Entrada**;
  - `outflow`: **Saída**;
  - `transfer`: **Transferência**.
- Tipo sugerido: `CharField(max_length=20)`.
- Usar seletor compatível com o fluxo existente.
- Validar no servidor que o valor pertence às opções permitidas. Não confiar em valores enviados por requisições manipuladas.

Use nomes e escolhas compatíveis com as convenções do projeto. Não crie status ou transições de estado adicionais: `releaseType` representa o tipo do lançamento e não uma máquina de estados.

#### `transactionDate` — Data de Movimentação

- Campo obrigatório, com widget de data/calendário.
- Novos registros devem apresentar a data atual como valor inicial.
- Confirme o fuso horário e o utilitário de data adotado pelo projeto.
- Defina se o valor é apenas um padrão inicial editável ou uma data atribuída obrigatoriamente pelo servidor. Não aceite valores de auditoria ou datas gerenciadas pelo sistema sem validação.

#### `scope` — Competência

- Campo funcional de mês e ano, apresentado como `MM/AAAA`, por exemplo, `11/2026`.
- A interface pode usar um seletor mensal (`input_type="month"`), se compatível com o formulário e o navegador.
- Novos registros devem apresentar o mês e ano atuais.
- Prefira armazenar uma representação canônica — por exemplo, uma data correspondente ao primeiro dia do mês — se isso for compatível com os modelos e padrões do projeto.
- Converta e valide o valor no servidor. O formato do navegador não deve ser tratado como fonte de verdade.
- Apresente a competência em formato localizado sem armazenar nomes de meses traduzidos como dado principal, salvo se essa for a convenção existente.

#### `documentNumber` — Número do Documento

- Campo opcional.
- Tipo sugerido: `CharField(max_length=100)`.
- Não adicionar unicidade nem máscara sem regra de domínio confirmada.

#### `value` — Valor

- Campo obrigatório.
- Tipo sugerido: `DecimalField(max_digits=14, decimal_places=2)`.
- A interface pode usar máscara monetária sem símbolo de moeda.
- Faça conversão e validação no servidor, com aritmética decimal; não use ponto flutuante binário.
- Regras informadas:
  - `inflow`: valor positivo;
  - `outflow`: valor negativo.

Defina e documente como o formulário apresenta e converte o valor digitado. Valide também precisão, escala, formato localizado, zero e valores fora dos limites permitidos.

Não altere automaticamente o sinal do valor sem decisão explícita. Confirme se o sistema deve rejeitar um sinal incompatível ou normalizá-lo no servidor. A regra para `transfer` está pendente e deve ser esclarecida antes de aceitar ou persistir lançamentos desse tipo.

#### `notes` — Observações

- Campo opcional, com área de texto.
- Tipo sugerido: `TextField`.

### 3.2 Aba “Auditoria”

#### `is_active` — Ativo

- Booleano com padrão `True`.
- Confirme se lançamentos inativos continuam compondo o saldo ou relatórios. Não altere a contabilização por inferência.

#### `created_by` — Usuário criador

- Preenchido pelo servidor com o usuário autenticado na criação.
- Representa o criador original e permanece imutável durante edições.
- Somente leitura na interface; ignorar qualquer valor recebido do navegador.

#### `updated_by` — Usuário da última atualização

- Preenchido pelo servidor com o usuário autenticado em uma edição bem-sucedida.
- Somente leitura na interface; ignorar qualquer valor recebido do navegador.

Confirme o modelo de usuário configurado pelo projeto. Não presuma uma classe chamada `users` nem utilize `on_delete=models.CASCADE` sem avaliar o risco de apagar registros financeiros ao excluir um usuário.

#### `created_at` e `updated_at`

- `created_at`: preenchido automaticamente na criação.
- `updated_at`: atualizado automaticamente nas alterações.
- Campos não editáveis nem controláveis por dados enviados pelo cliente.

Não duplique campos ou mecanismos de auditoria já presentes no modelo ou em componentes compartilhados.

## 4. Unicidade solicitada

Foi indicada a unicidade equivalente a:

- `cashAccount`;
- `releaseType`;
- `transactionDate`;
- `scope`.

Essa regra pode impedir vários lançamentos legítimos do mesmo tipo, na mesma conta, data e competência. **Não a implemente sem confirmar que essa combinação é realmente única no domínio.**

Durante a inspeção:

1. localize constraints, migrations e dados existentes;
2. avalie se a regra deve incluir outros campos, como `documentNumber`, ou se não deve haver unicidade de negócio nesse conjunto;
3. verifique se existem duplicidades segundo a regra proposta;
4. analise o tratamento de valores nulos, se algum campo da chave puder ser nulo;
5. apresente os efeitos da constraint sobre lançamentos repetidos e sobre o fluxo de edição.

Se a unicidade for aprovada, implemente uma única definição no banco, compatível com a versão do Django encontrada, e forneça validação amigável no formulário ou serviço. Não combine `unique_together`, `unique=True` e `UniqueConstraint` redundantes.

Se houver dados incompatíveis com a regra aprovada, não remova, consolide ou altere registros automaticamente. Interrompa a inclusão da constraint e solicite uma estratégia segura.

## 5. Divergências e decisões bloqueantes

Não resolva silenciosamente as questões abaixo. Registre-as no diagnóstico e no plano; aguarde esclarecimento quando o código ou as regras já aprovadas não forem suficientes.

1. **Edição versus bloqueio de edição:** o objetivo solicita criar e editar o Livro Caixa, enquanto os requisitos gerais do formulário dizem “não permitir edição dos registros, apenas exclusão”. Confirme se lançamentos podem ser alterados. Não habilite nem bloqueie a edição por suposição.

2. **Transferências:** `transfer` aparece nas opções, mas não há regra para:
   - sinal do valor;
   - conta de origem e conta de destino;
   - criação de um ou dois lançamentos;
   - relação entre os lançamentos;
   - impacto no saldo;
   - prevenção de duplicidade e atomicidade.
   
   Não implemente transferências até essas regras serem aprovadas. Se a primeira versão aceitar somente entrada e saída, essa restrição deve ser explicitada no plano e na interface.

3. **Sinal de `value`:** confirmar se sinais incompatíveis devem ser rejeitados ou normalizados. Definir também o tratamento de zero.

4. **Regra de unicidade:** confirmar se a combinação de conta, tipo, data e competência deve ser única, apesar de potencialmente haver vários movimentos na mesma combinação.

5. **Saldo e lançamentos inativos:** confirmar se `is_active=False` exclui um movimento dos saldos e relatórios, ou se o campo tem apenas finalidade administrativa.

6. **Contas e relações:** confirmar os modelos reais de conta caixa e usuário, o `related_name` adequado e as políticas de exclusão. Evitar cascatas que eliminem histórico financeiro sem decisão de domínio.

7. **Data e competência:** confirmar o fuso horário usado para valores padrão, a representação da competência e se a data de movimento pode divergir do mês de competência.

8. **Ação de CRUD e mensagens:** não criar ações de reserva, finalização ou transições de status. Se o projeto possuir regras de edição, exclusão ou auditoria para lançamentos financeiros, reutilize-as após confirmar sua aplicabilidade.

## 6. Etapa 1 — Inspeção

Antes de editar qualquer arquivo:

1. Confirme a raiz do projeto, as configurações Django, as versões relevantes e o caminho real do app `financial`.
2. Confirme se `cash` já existe e examine seus modelos, migrations e componentes relacionados.
3. Localize e examine:
   - modelos reais de `cash`, `cashaccounts` e usuários;
   - relações, campos, `on_delete`, `related_name`, constraints e índices;
   - `ModelForm`, `ModelAdmin`, services, repositories, selectors e validators;
   - views, URLs, templates, JavaScript e configuração do Jazzmin;
   - padrões para valores monetários, datas, competências, mensagens e auditoria;
   - testes pertinentes e configuração de testes;
   - regras de saldo e relatórios que possam ser afetadas por `is_active`, edição ou exclusão.
4. Confirme como o Admin/Jazzmin implementa abas e seletores com busca. Não presuma que Jazzmin, isoladamente, ofereça todos esses recursos.
5. Avalie a constraint de unicidade solicitada e, se houver acesso seguro ao banco de desenvolvimento, examine dados relevantes e possíveis duplicidades. Não altere dados.
6. Confirme se o fluxo é exclusivamente pelo Django Admin ou se existem telas próprias que devam ser reutilizadas.
7. Verifique se já há serviços para lançamentos financeiros, movimentação de saldo, auditoria ou transferências.
8. Registre comandos de diagnóstico executados e resultados reais.
9. **Não modifique arquivos, não altere dados e não aplique migrations nesta etapa.**

Apresente um diagnóstico conciso com:

- raiz, app e arquivos relevantes;
- estado atual do módulo `cash`;
- modelos e relações confirmados;
- convenções de Admin/Jazzmin, auditoria e Service Layer;
- tratamento atual de datas, competência e valores;
- dados ou constraints potencialmente afetados;
- divergências e decisões necessárias antes da implementação.

## 7. Etapa 2 — Plano

Com base na inspeção, apresente um plano breve antes de implementar. Inclua:

1. Arquivos a criar ou modificar e justificativa.
2. Modelo e nomes reais de campos, classes e relações.
3. Comportamento aprovado para edição e exclusão.
4. Estratégia para representar e validar `scope`.
5. Estratégia de entrada, conversão, precisão e sinal de `value`.
6. Escopo de suporte a `releaseType`, incluindo a decisão sobre transferências.
7. Regra de unicidade aprovada ou justificativa para não criá-la.
8. Comportamento de `is_active` em saldos e relatórios, se pertinente.
9. Configuração prevista de formulários, abas, widgets, máscara, placeholders, `help_text` e mensagens.
10. Necessidade ou não de Service Layer, views, URLs, templates e JavaScript, justificada pelo código existente.
11. Migrations necessárias e estratégia para preservar os dados.
12. Testes a adicionar ou atualizar.
13. Confirmação de que autenticação, permissões globais, SMTP, outros apps e infraestrutura permanecerão inalterados.
14. Lista explícita de decisões ainda pendentes.

**Não avance para a implementação** enquanto houver uma decisão essencial de domínio sem resposta ou uma constraint incompatível com os dados existentes.

## 8. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes:

### 8.1 Modelo e persistência

- Preserve nomes, relações e convenções existentes sempre que possível.
- Implemente ou altere modelos somente se a inspeção confirmar que isso é necessário.
- Garanta tipos, obrigatoriedade, escolhas e limites aprovados.
- Não adicione unicidade ou campos de transferência sem decisão explícita.
- Não remova nem sobrescreva dados existentes.
- Crie índices somente quando justificados por constraints ou consultas reais.
- Escolha políticas de exclusão conforme o domínio, sem usar `CASCADE` automaticamente para dados financeiros.

### 8.2 Service Layer

Inspecione a arquitetura antes de criar serviços. Se o projeto utilizar Service Layer para operações equivalentes, centralize nele as regras aprovadas, incluindo:

- validação de relações e escolhas;
- normalização da competência;
- conversão e validação de valores monetários;
- validação do sinal conforme o tipo de lançamento;
- atribuição e preservação da auditoria;
- regras de criação, edição e exclusão;
- transações e consistência de operações relacionadas.

Crie ou adapte um serviço específico — por exemplo, `cash_service.py` — somente se seguir a arquitetura existente e agregar valor. Mantenha-o testável sem dependência direta do Admin e evite abstrações desnecessárias para um CRUD.

Não inclua no serviço validação de caminhos ou arquivos, executor de shell, notificações ou tarefas assíncronas: esses recursos não fazem parte do escopo funcional informado.

### 8.3 Formulário e interface

Crie ou adapte o `ModelForm` e o Admin conforme o fluxo existente:

- Organize campos nas abas **Principal** e **Auditoria** somente se o recurso estiver disponível e alinhado aos padrões do projeto.
- Use seletor com busca para `cashAccount` apenas se houver recurso compatível já instalado.
- Use widget de calendário para `transactionDate`.
- Use widget mensal para `scope` somente se compatível; normalize e valide o dado no servidor.
- Use seletor para `releaseType` com escolhas confirmadas.
- A máscara monetária deve ser apenas conveniência visual. O backend deve realizar conversão e validação independentes.
- Configure rótulos, placeholders, `help_text` e mensagens claras em português.
- Proteja status e campos de auditoria contra alteração por requisições manipuladas.
- Preserve os dados submetidos quando houver erro de validação.
- Reutilize o fluxo existente; não crie views, URLs, templates ou JavaScript próprios se o Admin atender ao requisito.
- Não implemente a opção de transferência como fluxo operacional até as regras correspondentes serem aprovadas.

### 8.4 Auditoria, transações e erros

- Obtenha o usuário da requisição autenticada no servidor.
- Defina `created_by` uma única vez e preserve-o em edições.
- Atualize `updated_by` somente após uma edição bem-sucedida.
- Use transações quando uma operação envolver gravações relacionadas que precisem ser atômicas.
- Apresente mensagens claras para operações canceladas ou rejeitadas, sem declarar sucesso quando houver falha.
- Não exponha detalhes internos do banco, segredos ou dados pessoais desnecessários nos erros e logs.
- Use logging estruturado conforme os padrões existentes.

### 8.5 Processamento assíncrono e integrações

Mantenha o CRUD síncrono. Não adicione Celery, RabbitMQ, RQ, Flower ou novas filas para esta implementação.

Não prepare tarefas futuras sem necessidade comprovada. Se um requisito assíncrono vier a ser aprovado, ele deverá ser tratado em escopo próprio, reutilizando infraestrutura existente e definindo idempotência, retry seguro, rastreabilidade, prevenção de duplicidade, observabilidade e timeouts.

Não adicione nem altere configurações SMTP, provedores ou integrações de e-mail.

### 8.6 Migrations

Crie migrations somente se o estado real dos modelos exigir. Quando necessárias, elas deverão:

- ter nome descritivo e ser reversíveis quando tecnicamente possível;
- preservar registros existentes;
- evitar operações destrutivas;
- verificar dados e duplicidades antes de adicionar constraints;
- ser compatíveis com a versão de Django, PostgreSQL e fluxo Docker encontrados;
- seguir as convenções do repositório;
- não ser aplicadas em produção.

## 9. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme o padrão do repositório. Cubra, quando aplicável:

- criação, consulta, edição e exclusão conforme a decisão aprovada;
- obrigatoriedade e escolhas de `releaseType`;
- data inicial padrão e comportamento de `transactionDate`;
- competência mensal, normalização e apresentação;
- conversão, precisão e escala de valores monetários;
- valores positivos para entradas e negativos para saídas;
- tratamento de zero e de sinal incompatível;
- comportamento de transferências, somente se aprovado;
- proteção e preenchimento de `created_by`, `updated_by` e campos automáticos;
- unicidade aprovada e rejeição de duplicidades;
- mensagens de erro e cancelamento sem gravação parcial indevida;
- Admin/Jazzmin, abas, widgets, máscaras e busca, se implementados;
- migrations, constraints e preservação dos dados existentes.

Execute e informe **somente resultados reais**:

1. Testes específicos do módulo `cash` e testes pertinentes do app `financial`.
2. Verificação do Django: `python manage.py check`.
3. Verificação de migrations: `python manage.py makemigrations --check`.
4. Inspeção das migrations e do plano de aplicação, se houver.
5. Revisão do diff para confirmar que as alterações ficaram restritas ao escopo aprovado.
6. Verificação de que autenticação, permissões globais, SMTP e outros apps não foram alterados.

Não declare testes ou comandos como aprovados se não tiverem sido executados. Se um comando não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pela alteração. Não aplique migrations em produção.

## 10. Restrições

Não alterar:

- autenticação ou permissões globais;
- outros apps ou módulos fora do escopo aprovado;
- regras existentes não relacionadas a `financial.cash`;
- estrutura geral do projeto ou convenções arquiteturais;
- configurações SMTP, provedores ou integrações de e-mail;
- configurações globais de Docker, Celery, RabbitMQ ou Flower sem necessidade comprovada;
- dados existentes por remoção, consolidação ou sobrescrita.

Não faça refatorações amplas, mudanças de dependências ou criação de infraestrutura sem necessidade comprovada e aprovação.

## 11. Critérios de aceite

- O módulo implementado é `financial.cash`, confirmado no repositório.
- O CRUD segue a decisão documentada sobre edição e exclusão.
- As abas e componentes funcionam conforme os recursos instalados do Django Admin/Jazzmin.
- As relações, escolhas, datas, competência e valores são validados no servidor.
- A auditoria identifica corretamente o criador e o último editor, sem aceitar valores do navegador.
- A unicidade é implementada somente se aprovada e compatível com os dados existentes.
- As transferências são implementadas somente se suas regras de domínio forem definidas e aprovadas.
- Máscaras e placeholders não substituem validação no backend.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- As migrations, se necessárias, preservam os dados e são compatíveis com o ambiente suportado.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- Autenticação, permissões, SMTP, outros apps e infraestrutura fora do escopo permanecem inalterados.

## 12. Sugestões de melhoria a avaliar no plano

Apresente como recomendações, sem incorporá-las automaticamente:

- Rever a unicidade proposta, pois ela pode impedir múltiplos lançamentos legítimos na mesma conta, data, tipo e competência.
- Tratar transferência como operação própria, com definição de origem, destino, sinais, vínculo entre movimentos e consistência transacional.
- Preservar o histórico financeiro evitando exclusão em cascata de contas com lançamentos associados.
- Definir formalmente se movimentos inativos afetam saldos, relatórios e consultas.
- Considerar uma política explícita de edição e exclusão para preservar a auditabilidade do Livro Caixa.
- Reutilizar mecanismos existentes de lançamento, auditoria, contas e relatórios antes de criar modelos ou serviços paralelos.
- Não adicionar infraestrutura assíncrona ou abstrações complexas sem necessidade funcional comprovada.

## 13. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações.
3. Relação dos arquivos criados ou modificados, com justificativa.
4. Migrations criadas, se houver, e estratégia de preservação dos dados.
5. Decisões tomadas sobre edição, unicidade, competência, sinais, transferências e exclusões.
6. Testes e comandos executados, com resultados reais.
7. Pendências, riscos e comandos que ainda precisam ser executados.
8. Confirmação explícita de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.