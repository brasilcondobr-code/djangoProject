# Prompt técnico de implementação — “02. Moradores” (`resident`)

Atue como engenheiro(a) de software sênior especializado(a) em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente a atualização do módulo **“02. Moradores” (`resident`)**, do app **`residents`**, no projeto **BrasilCondo**.

Siga a arquitetura, as convenções e os comportamentos já existentes no repositório. **O código atual e as regras de domínio aprovadas são a fonte de verdade. Inspecione o projeto antes de propor ou alterar arquivos.** Não presuma caminhos, nomes de modelos, campos, relações, serviços, telas, permissões ou fluxos que não tenham sido confirmados.

Divida o trabalho em quatro etapas controladas: **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar e aguarde aprovação quando houver decisões essenciais de domínio pendentes.

## 1. Objetivo e escopo

Atualizar o formulário e o fluxo administrativo de `residents.resident` para:

- renomear a aba **General** para **Principal**;
- adicionar o campo `payer` após o campo funcional **Principal**;
- adicionar uma aba **Auditoria** com os campos de auditoria indicados;
- permitir, no máximo, um registro com `payer=True` por condomínio/unidade;
- rejeitar inclusão ou alteração que viole esse limite, com mensagem clara e sem persistir a operação inválida.

As regras devem ser verificadas no servidor. O formulário, o Django Admin/Jazzmin e o JavaScript podem melhorar a experiência, mas não substituem as validações de backend nem a integridade do banco de dados.

Mantenha as alterações pequenas e limitadas ao módulo aprovado. Não faça refatorações fora do escopo.

## 2. Contexto técnico inicial

As informações fornecidas indicam:

- Projeto: **BrasilCondo**.
- App/domínio: **`residents`**.
- Módulo: **`resident`**, apresentado como **“02. Moradores”**.
- Tecnologias indicadas: Python, Django, PostgreSQL, Django Admin/Jazzmin e Docker.
- O projeto pode conter Service Layer, Clean Architecture, Celery, RabbitMQ e Flower.

Confirme a estrutura, as versões, as dependências e os padrões diretamente no repositório. A presença de Celery, RabbitMQ ou Flower não justifica processamento assíncrono para uma operação síncrona de CRUD.

## 3. Requisitos funcionais

### 3.1 Aba “Principal”

Renomeie a aba existente **General** para **Principal**, preservando os demais campos, a ordem e o comportamento atuais, exceto pelas alterações aprovadas neste prompt.

Adicione o campo `payer` imediatamente após o campo funcional **Principal**, conforme a posição solicitada:

- Campo: `payer`;
- rótulo: **Pagador**;
- tipo: booleano, apresentado como checkbox;
- validação: campo informado como obrigatório.

Inspecione o modelo, o formulário e o fluxo administrativo para confirmar:

- o que representa o campo ou rótulo **Principal** já existente;
- a posição correta de `payer` no formulário;
- como o projeto define obrigatoriedade para campos booleanos;
- se `payer` já existe ou possui nome equivalente.

**Não interprete automaticamente “obrigatório” como “deve estar marcado”.** Um checkbox pode ser obrigatório no sentido de o campo fazer parte do formulário, sem exigir que seu valor seja `True`. A regra de negócio explícita é permitir no máximo um pagador marcado por unidade, não exigir que toda unidade tenha necessariamente um pagador. Registre essa distinção no diagnóstico e confirme a semântica pelos padrões do projeto ou com o responsável pelo domínio antes de alterar o comportamento.

### 3.2 Aba “Auditoria”

Adicione ou adapte a aba **Auditoria** com os campos abaixo, respeitando os nomes e padrões reais do projeto:

| Campo | Rótulo | Comportamento solicitado |
|---|---|---|
| `is_active` | Ativo | Booleano, checkbox, padrão `True` |
| `status` | Status | Texto opcional, até 255 caracteres |
| `created_by` | Usuário que criou o registro | Usuário de auditoria; somente leitura na interface; preenchido pelo servidor na criação |
| `updated_by` | Usuário de atualização | Usuário de auditoria; somente leitura na interface; preenchido pelo servidor após edição |
| `created_at` | Criado em | Data e hora automáticas na criação |
| `updated_at` | Atualizado em | Data e hora automáticas nas alterações |

Requisitos de auditoria:

- Obter o usuário exclusivamente da requisição autenticada no servidor.
- Nunca aceitar valores de `created_by` ou `updated_by` enviados pelo navegador.
- Preencher `created_by` na criação e preservá-lo nas edições.
- Preencher `updated_by` no servidor quando uma edição for concluída com sucesso.
- Proteger também `created_at`, `updated_at` e, se a regra de domínio assim determinar, `status` contra alteração direta pelo cliente.
- Confirmar se `updated_by` deve ser preenchido também na criação ou somente após a primeira edição, seguindo o padrão de auditoria existente.
- Não duplicar campos ou mecanismos de auditoria já presentes no modelo ou em componentes compartilhados.

O exemplo de usuário `ocpcps` é ilustrativo. Não fixe esse usuário, não o use como valor padrão e não crie dependência de uma conta específica.

### 3.3 Regra de um único pagador por unidade

Para cada condomínio/unidade, pode existir **no máximo um registro ativo como pagador**, isto é, com `payer=True`.

Ao criar ou editar um morador:

1. Identifique no servidor o condomínio/unidade associado ao registro, usando o relacionamento real confirmado no repositório.
2. Se `payer=False`, permita a gravação, desde que as demais regras existentes sejam atendidas.
3. Se `payer=True`, verifique se outro registro da mesma unidade já possui `payer=True`.
4. Na validação de uma edição, exclua o próprio registro da consulta de duplicidade.
5. Se houver outro pagador para a unidade, rejeite a operação inteira:
   - não salve parcialmente os campos;
   - não altere o registro existente;
   - apresente uma mensagem clara, por exemplo: **“Não é possível registrar mais de um pagador por condomínio/unidade.”**
6. Execute a validação no servidor, independentemente da interface, de JavaScript ou dos campos exibidos.
7. Considere gravações concorrentes: duas requisições simultâneas não podem criar dois pagadores para a mesma unidade.

Confirme se o escopo correto é **condomínio**, **unidade** ou uma entidade que combine ambos. Use a relação efetivamente definida no modelo; não assuma que o nome `condominium` corresponda necessariamente a uma unidade.

### 3.4 Integridade no banco

Avalie uma proteção de unicidade condicional equivalente a:

- a chave é o condomínio/unidade;
- a condição é `payer=True`;
- registros com `payer=False` podem coexistir na mesma unidade.

Use, se compatível com a versão instalada do Django e com PostgreSQL, uma constraint condicional de unicidade no banco, como `UniqueConstraint` com condição. Confirme no repositório a API, as convenções de nomes e o estado das migrations antes de implementá-la.

A validação de formulário ou serviço deve fornecer uma mensagem amigável, mas **não substitui a constraint do banco**, necessária para proteger contra concorrência. Trate a violação da constraint de forma segura e apresente um erro compreensível, sem expor detalhes internos do banco.

Antes de adicionar a constraint:

- inspecione os dados existentes;
- procure unidades com mais de um registro marcado como `payer=True`;
- confirme se registros inativos devem ou não participar da regra;
- não exclua, desmarque ou altere registros automaticamente;
- se houver duplicidades, interrompa a inclusão da constraint e apresente o diagnóstico e uma proposta segura para decisão.

A regra inicial é considerar todos os registros da unidade, independentemente de `is_active`, salvo se o domínio ou uma regra já aprovada determinar explicitamente que registros inativos devem ser excluídos da contagem. Não implemente uma constraint parcial que ignore registros inativos sem confirmar que essa é a regra desejada.

## 4. Divergências e decisões que exigem atenção

Não resolva silenciosamente as seguintes questões:

1. **Obrigatoriedade de `payer`:** esclarecer se “obrigatório” significa incluir o campo e exigir uma resposta booleana válida, ou exigir que o checkbox esteja marcado. A regra de “no máximo um pagador” não implica, por si só, que cada unidade precise ter um pagador.

2. **Escopo da unidade:** confirmar qual campo ou relação identifica a unidade do morador e se o limite é por unidade, condomínio ou outra combinação.

3. **Registros inativos:** confirmar se um registro com `is_active=False` e `payer=True` continua ocupando a vaga de pagador. Não adote uma interpretação que permita mais de um registro marcado sem aprovação.

4. **Usuário de auditoria:** confirmar o modelo de usuário e o padrão de relacionamento adotado pelo projeto. Não presuma que o modelo tenha o nome `users`; verifique `AUTH_USER_MODEL`, imports e migrations. Avalie a recomendação `on_delete=models.CASCADE`, pois excluir um usuário em cascata pode apagar registros de moradores e dados de auditoria. Não altere uma política existente sem aprovação.

5. **Campo `status`:** confirmar se é texto livre ou se já existem choices, enums ou estados controlados. Não invente valores nem altere a máquina de estados do módulo.

6. **Campos existentes:** confirmar se `payer`, campos de auditoria ou a aba **General** já existem parcial ou integralmente. Não duplique campos nem mecanismos existentes.

7. **Dados duplicados:** se os dados atuais violarem a regra de um pagador por unidade, não alterar registros automaticamente. A constraint e qualquer migração que dependa dela devem aguardar uma estratégia aprovada.

## 5. Etapa 1 — Inspeção

Antes de editar arquivos:

1. Confirme a raiz do projeto, as configurações Django, as versões relevantes e o caminho real do app `residents`.
2. Confirme se `resident` já existe e examine seus modelos, migrations e componentes administrativos.
3. Localize e analise:
   - o modelo de morador e o relacionamento real com condomínio/unidade;
   - os formulários e validadores do módulo;
   - `admin.py` e as configurações do Django Admin/Jazzmin;
   - abas, fieldsets, widgets, rótulos e mensagens existentes;
   - services, repositories, selectors e validators, se existirem;
   - views, URLs, templates e JavaScript relacionados;
   - os campos de auditoria utilizados em modelos semelhantes;
   - testes do módulo e configuração de testes;
   - constraints e migrations relevantes.
4. Confirme o modelo de usuário configurado e como outros módulos preenchem a autoria e a última atualização.
5. Verifique se `payer` e `is_active` já existem ou possuem equivalentes.
6. Sem alterar dados, verifique se existem unidades com mais de um morador marcado como pagador.
7. Confirme se a administração é exclusivamente pelo Django Admin/Jazzmin ou se existe outro fluxo que deve ser reutilizado.
8. Identifique se o projeto já oferece recursos de abas ou se usa uma extensão específica do Jazzmin. Não presuma que o Jazzmin, por si só, forneça abas de formulário.
9. Se executar verificações iniciais, registre os comandos e seus resultados reais.
10. **Não modifique arquivos, não altere dados e não aplique migrations nesta etapa.**

Apresente um diagnóstico conciso contendo:

- raiz, app e arquivos relevantes;
- estado atual do modelo e do formulário;
- relação confirmada entre morador e condomínio/unidade;
- recursos reais de Admin/Jazzmin e organização das abas;
- convenções de auditoria e usuário;
- estado atual de `payer`, se já existir;
- duplicidades encontradas;
- riscos de dados, concorrência e migrations;
- decisões pendentes.

## 6. Etapa 2 — Plano

Com base na inspeção, apresente um plano breve antes de implementar, informando:

1. Arquivos que serão criados ou alterados e a justificativa.
2. Modelo, campos e relações reais que serão utilizados.
3. Como a aba **General** será renomeada para **Principal** sem afetar outros módulos.
4. Como `payer` será posicionado e validado.
5. Como será aplicada a regra de um único pagador por condomínio/unidade no formulário ou serviço e no banco.
6. Se a constraint condicional é compatível com a versão do Django e com as migrations existentes.
7. Como a concorrência será tratada.
8. Como serão preenchidos e protegidos `created_by`, `updated_by`, `created_at` e `updated_at`.
9. Como serão configurados os campos da aba **Auditoria**.
10. Necessidade ou não de service, view, template e JavaScript, com justificativa baseada no fluxo existente.
11. Migrations necessárias e estratégia de preservação dos dados.
12. Testes a adicionar ou atualizar.
13. Confirmação de que autenticação, permissões, SMTP e outros apps permanecerão inalterados.
14. Decisões pendentes sobre obrigatoriedade de `payer`, registros inativos, escopo da unidade ou dados duplicados.

**Não avance para a implementação enquanto uma decisão essencial de domínio ou uma estratégia para duplicidades existentes estiver pendente.** Se uma convenção aprovada no código resolver a questão, registre a evidência no plano.

## 7. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes:

### 7.1 Modelo e migrations

- Preserve nomes, estruturas e relações existentes sempre que possível.
- Adicione ou adapte apenas os campos necessários e aprovados.
- Utilize o modelo de usuário configurado pelo projeto; não codifique uma classe de usuário presumida.
- Defina `is_active` com padrão `True`, quando esse campo ainda não existir.
- Configure `status` como opcional, com limite de 255 caracteres, apenas se o modelo real ainda não atender ao requisito.
- Configure os campos automáticos de data conforme os padrões existentes.
- Preserve `created_by` nas edições e não aceite valores de auditoria enviados pelo navegador.
- Implemente `payer` como campo booleano conforme o modelo e os padrões confirmados.
- Implemente uma constraint condicional por condomínio/unidade para `payer=True`, se compatível com as versões e com os dados existentes.
- Evite constraints ou índices redundantes.
- Não altere a política `on_delete` de relações existentes sem justificativa e aprovação.
- Não remova nem sobrescreva dados existentes.

Se forem encontradas duplicidades incompatíveis com a constraint, pare antes de aplicá-la. Não marque moradores como pagadores nem remova registros automaticamente.

### 7.2 Validação e Service Layer

- Reutilize a Service Layer se o projeto já aplicar esse padrão a operações equivalentes.
- Centralize a validação de domínio em um componente apropriado, sem duplicar desnecessariamente a mesma regra em várias camadas.
- Na criação e na edição, valide que não exista outro pagador para a unidade quando `payer=True`.
- Na edição, exclua o próprio registro da consulta.
- Revalide a unidade e a regra no servidor no momento da gravação.
- Proteja a regra contra requisições manipuladas e corridas concorrentes.
- Converta violações de unicidade para uma mensagem amigável e segura.
- Use transações quando necessárias para manter a operação consistente.
- Não crie uma camada de serviços apenas por formalidade se o projeto não a utilizar e o formulário/Admin for o fluxo apropriado.
- Não registre informações pessoais desnecessárias em logs.

### 7.3 Formulário e Admin/Jazzmin

- Renomeie a aba **General** para **Principal** no escopo do módulo `resident`.
- Adicione `payer` após o campo funcional **Principal**, mantendo os demais campos e sua ordem sempre que possível.
- Crie a aba **Auditoria** usando o mecanismo realmente disponível e utilizado pelo projeto.
- Configure rótulos em português, help text e mensagens claras.
- Exiba `is_active` como checkbox.
- Exiba `created_by`, `updated_by`, `created_at` e `updated_at` como somente leitura ou por meio de uma apresentação equivalente que impeça sua edição.
- Trate `status` conforme as choices e convenções existentes; não aceite alterações de status fora do fluxo autorizado.
- Garanta que campos de auditoria sejam atribuídos pelo servidor, e não confiados ao formulário.
- Não adicione máscaras a campos sem necessidade funcional. Os campos descritos não exigem máscara.
- Não crie views, URLs, templates ou JavaScript próprios se o Admin/Jazzmin e os componentes existentes forem suficientes.
- Se JavaScript for usado para feedback visual, a validação obrigatória deve continuar no backend.

### 7.4 Processamento assíncrono e SMTP

- Mantenha o CRUD e a validação de pagador síncronos.
- Não adicione Celery, RabbitMQ, RQ, Flower, filas ou tarefas assíncronas para esta regra.
- Não crie envio de e-mail ou notificações.
- Interprete “somente um SMTP padrão” como restrição para **não adicionar, duplicar ou alterar configurações SMTP ou integrações de e-mail**.
- Não altere configuração global de Docker ou infraestrutura.

## 8. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme o padrão do repositório. Cubra, quando aplicável:

- criação e consulta de moradores;
- atualização e exclusão conforme o CRUD existente;
- padrão `is_active=True`;
- obrigatoriedade e limite do campo `status`, caso aplicável;
- preenchimento de `created_by` na criação;
- preservação de `created_by` durante a edição;
- preenchimento de `updated_by` em edições;
- proteção dos campos de auditoria contra valores enviados pelo cliente;
- renomeação da aba para **Principal**;
- apresentação e configuração da aba **Auditoria**;
- aceitação de `payer=False` em vários moradores da mesma unidade;
- criação de um pagador `payer=True` quando ainda não houver outro na unidade;
- rejeição de um segundo pagador na mesma unidade;
- edição do próprio pagador sem falso conflito;
- rejeição ao marcar como pagador um morador quando outro da mesma unidade já estiver marcado;
- permissão para registros de unidades diferentes terem `payer=True`;
- comportamento para registros inativos, conforme decisão aprovada;
- mensagens claras e ausência de gravação parcial quando a validação falhar;
- constraint de banco e comportamento diante de gravações concorrentes, quando viável;
- migrations e compatibilidade com os dados existentes.

Execute e informe **somente os resultados reais**:

1. Testes específicos do módulo e, quando viável, testes pertinentes do app `residents`.
2. Verificação do Django:

   `python manage.py check`

3. Verificação das migrations:

   `python manage.py makemigrations --check`

4. Inspeção das migrations e do plano de aplicação, se houver.
5. Revisão do diff para confirmar que as alterações permaneceram no escopo aprovado.
6. Verificação de que autenticação, permissões, SMTP e outros apps não foram alterados.

Não declare um comando ou teste como aprovado se não tiver sido executado. Se um comando não puder ser executado, informe o motivo e o comando apropriado para validação posterior. Não aplique migrations em produção.

## 9. Restrições

Não alterar:

- autenticação;
- permissões globais;
- outros apps ou módulos fora de `residents.resident`;
- regras de negócio não relacionadas ao escopo aprovado;
- estrutura geral do projeto ou convenções arquiteturais;
- configurações SMTP, provedores ou integrações de e-mail;
- configurações globais de Docker, Celery, RabbitMQ ou Flower;
- dados existentes por remoção, consolidação ou alteração automática;
- funcionalidades fora do módulo aprovado.

Não faça refatorações amplas, mudanças de dependências ou criação de infraestrutura sem necessidade comprovada e aprovação.

## 10. Critérios de aceite

- O módulo correto é `residents.resident`, confirmado no repositório.
- A aba **General** é apresentada como **Principal** sem alterar outros módulos.
- `payer` aparece após o campo funcional **Principal** e é validado no backend.
- Existe, no máximo, um registro com `payer=True` por condomínio/unidade, segundo a regra aprovada.
- A violação impede completamente a inclusão ou alteração e apresenta mensagem clara.
- A regra de pagador é protegida contra concorrência pela constraint ou estratégia de integridade aprovada, além da validação amigável.
- `is_active`, `status`, `created_by`, `updated_by`, `created_at` e `updated_at` seguem os requisitos e padrões confirmados.
- `created_by` permanece imutável após a criação; auditoria não é controlável pelo cliente.
- A aba **Auditoria** funciona no fluxo administrativo existente.
- Não são criadas máscaras desnecessárias.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- Migrations preservam os dados e tratam duplicidades antes de adicionar constraints.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- Autenticação, permissões, SMTP e outros apps permanecem inalterados.

## 11. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações realizadas.
3. Relação dos arquivos criados ou modificados e justificativa.
4. Migrations criadas, se houver, e estratégia de preservação dos dados.
5. Estratégia aplicada para impedir mais de um pagador por condomínio/unidade, incluindo proteção contra concorrência.
6. Decisões tomadas sobre obrigatoriedade de `payer`, registros inativos e relações.
7. Testes e comandos executados, com resultados reais.
8. Pendências e riscos remanescentes.
9. Confirmação explícita de que autenticação, permissões, SMTP e outros apps não foram alterados.