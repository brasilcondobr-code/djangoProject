# Prompt técnico de implementação — Auditoria do domínio “06. Email” (`email_service`)

Atue como engenheiro(a) de software sênior, com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente os ajustes de auditoria nos módulos `typesprovider`, `connectionstatus`, `typespriority`, `smtpconfiguration` e `usageprofiles`, pertencentes ao domínio **“06. Email” (`email_service`)** do projeto **BrasilCondo**.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, modelos, campos, formulários, abas, serviços ou fluxos que não tenham sido confirmados.

Divida o trabalho nas etapas controladas **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Aguarde a aprovação do plano e esclareça as decisões bloqueantes antes de modificar o comportamento afetado.

## 1. Objetivo e escopo

Atualizar a auditoria e a organização dos formulários administrativos dos seguintes módulos:

| Módulo | Nome funcional | Alteração solicitada |
|---|---|---|
| `typesprovider` | 01. Tipos de Provedores | Criar a aba **Auditoria** com `created_by`, `updated_by`, `created_at` e `updated_at`. Mover visualmente os timestamps da aba **Principal** se estiverem nela. |
| `connectionstatus` | 02. Status de Conexão | Criar a aba **Auditoria** com `created_by`, `updated_by`, `created_at` e `updated_at`. Mover visualmente os timestamps da aba **Principal** se estiverem nela. |
| `typespriority` | 03. Tipos de Prioridade | Criar a aba **Auditoria** com `created_by`, `updated_by`, `created_at` e `updated_at`. Mover visualmente os timestamps da aba **Principal** se estiverem nela. |
| `smtpconfiguration` | 04. Configurações SMTP | Atualizar a aba **Auditoria** para incluir `created_by` e `updated_by`. Não mover nem alterar timestamps por inferência. |
| `usageprofiles` | 05. Perfis de Uso | Atualizar a aba **Auditoria** para incluir `created_by` e `updated_by`. Não mover nem alterar timestamps por inferência. |

A matriz representa o escopo solicitado, não confirma os caminhos ou nomes técnicos existentes. Verifique cada módulo antes de alterar o código. Se algum requisito já estiver atendido, não duplique campos ou mecanismos; registre a evidência e faça somente os ajustes necessários.

A alteração de campos entre abas é visual. Não altere tipo, nome, nulabilidade ou comportamento automático de timestamps apenas para reorganizar o formulário.

## 2. Requisitos de auditoria

### 2.1 `created_by` — Usuário que criou o registro

- Deve representar o usuário autenticado que criou originalmente o registro.
- Deve ser atribuído no servidor durante a criação.
- Deve permanecer imutável durante edições.
- Deve ser apresentado como somente leitura quando exibido na interface.
- Valores enviados pelo navegador para esse campo devem ser ignorados ou rejeitados, conforme o padrão seguro do projeto.
- `ocpcps` é apenas um exemplo: não o fixe, não o use como valor padrão e não crie dependência de uma conta específica.

### 2.2 `updated_by` — Usuário da última atualização

- Deve representar o usuário autenticado responsável pela última edição bem-sucedida.
- Deve ser atribuído no servidor, nunca tratado como confiável quando enviado pelo navegador.
- Deve ser apresentado como somente leitura quando exibido na interface.
- Confirme se, conforme o padrão real do projeto, esse campo permanece vazio até a primeira edição ou também é preenchido na criação.
- Não atualize `updated_by` por simples abertura ou visualização de um registro.

### 2.3 `created_at` e `updated_at`

Nos módulos `typesprovider`, `connectionstatus` e `typespriority`:

- `created_at` deve preservar o comportamento automático existente ou aprovado, solicitado como `DateTimeField(auto_now_add=True)`;
- `updated_at` deve preservar o comportamento automático existente ou aprovado, solicitado como `DateTimeField(auto_now=True)`;
- ambos devem aparecer na aba **Auditoria**;
- se estiverem na aba **Principal**, mova-os visualmente para **Auditoria**, sem alterar seu comportamento ou schema.

Nos módulos `smtpconfiguration` e `usageprofiles`, não adicione nem mova timestamps por inferência. Preserve sua disposição e comportamento atuais, salvo decisão adicional aprovada.

Confirme se os timestamps são campos diretos ou herdados de uma classe-base, mixin ou mecanismo compartilhado. Não os duplique.

## 3. Modelo de usuário e política de exclusão

A especificação combina `on_delete=models.CASCADE` com `SET_NULL`. Essas políticas são incompatíveis: cada relação pode ter uma única política de exclusão, e `SET_NULL` requer um campo anulável, normalmente com `null=True`.

Durante a inspeção:

1. Confirme `AUTH_USER_MODEL` e o modelo de usuário realmente utilizado.
2. Examine relações de auditoria existentes, incluindo tipos, nulabilidade, `related_name`, políticas `on_delete` e migrations.
3. Verifique se o app já dispõe de uma classe-base, mixin, service, signal ou outro mecanismo compartilhado de auditoria.
4. Avalie se apagar um usuário poderia apagar registros de negócio ou seu histórico.
5. Não crie nem altere relações de usuário com `CASCADE` ou `SET_NULL` sem evidência de um padrão aprovado ou decisão explícita.

Apresente as consequências das alternativas quando a política não estiver definida:

- `SET_NULL` com campo anulável preserva o registro de negócio, mas perde a referência ao usuário excluído;
- `PROTECT` preserva a referência, mas pode impedir a exclusão do usuário enquanto existirem registros associados;
- `CASCADE` pode apagar registros de negócio e seu histórico de auditoria.

Não trate nenhuma dessas opções como decisão já aprovada. Se o repositório e a documentação de domínio não resolverem a questão, solicite uma decisão antes de alterar models ou migrations.

## 4. Interface, CRUD e configuração SMTP

- Confirme como o projeto implementa abas no Django Admin/Jazzmin e se a versão instalada suporta o padrão utilizado.
- Reutilize os formulários, o Admin e os componentes existentes.
- Mantenha os campos de auditoria somente leitura na interface, sem tratar isso como substituto da proteção no servidor.
- Preserve as operações CRUD, validações, permissões e regras de negócio atuais.
- Não crie views, URLs, templates, JavaScript, services ou signals sem necessidade comprovada pelo fluxo real.
- Não adicione máscaras aos campos de auditoria. Placeholders e máscaras só devem ser implementados quando forem úteis para os campos funcionais existentes e coerentes com os padrões do projeto.
- Configure labels, `help_text`, widgets e mensagens de erro somente quando necessários e compatíveis com a interface atual.
- Não exponha senhas SMTP, tokens ou outros segredos em campos de auditoria, mensagens ou logs.

**SMTP:** interprete o requisito “somente um SMTP padrão” como uma restrição para não adicionar, duplicar ou alterar configurações SMTP, provedores, integrações ou comportamentos de envio de e-mail neste trabalho. Durante a inspeção, verifique o estado atual e registre se existe alguma configuração relevante, mas não modifique essa configuração como parte do escopo. Não crie notificações para auditoria.

## 5. Decisões que precisam ser resolvidas antes da implementação

Não resolva silenciosamente estas questões. Determine se o código ou a documentação aprovada fornece uma resposta. Caso contrário, registre perguntas objetivas no diagnóstico e aguarde esclarecimento:

1. **Política `on_delete`:** escolha entre as políticas disponíveis somente após avaliar o padrão do projeto e o risco para os registros de negócio. A declaração original combina `CASCADE` e `SET_NULL`.
2. **Nulabilidade:** confirme se `created_by` e `updated_by` podem ser nulos, especialmente para registros antigos, usuários removidos ou operações sem usuário autenticado.
3. **`updated_by` na criação:** confirme se o campo deve permanecer vazio até uma edição ou ser preenchido também na criação.
4. **Semântica da autoria:** confirme que `created_by` registra o autor original e não deve ser sobrescrito durante uma edição.
5. **Campos existentes ou herdados:** confirme quais campos e mecanismos de auditoria já existem em cada módulo. Não crie duplicatas.
6. **Fluxos de gravação:** confirme se a criação e a edição acontecem somente no Admin ou também em views, serviços, importações, comandos ou outros fluxos.
7. **Timestamps:** confirme em quais módulos `created_at` e `updated_at` estão atualmente na aba **Principal**. Mova-os somente nos três módulos explicitamente indicados.
8. **Restrições de acesso:** preserve as permissões atuais. Não altere autenticação ou permissões globais para implementar auditoria.
9. **Alterações de schema e dados existentes:** se forem necessários novos campos, avalie como preencher registros anteriores sem atribuir um usuário fixo ou sobrescrever autoria histórica.
10. **Máscaras e placeholders:** não presuma que os campos deste escopo precisem de máscaras. Registre qualquer necessidade identificada em campos funcionais existentes e mantenha-a fora do escopo até aprovação, se alterar comportamento ou interface além do pedido.

## 6. Etapa 1 — Inspeção

Antes de editar qualquer arquivo:

1. Confirme a raiz do repositório, as configurações Django, as versões relevantes e o caminho real do domínio `email_service`.
2. Confirme a existência dos cinco módulos e localize seus models, migrations, forms, Admin, services, views, URLs, templates, JavaScript e testes, quando existirem.
3. Para cada módulo, registre:
   - classe e arquivo reais;
   - presença, tipo e origem de `created_by`, `updated_by`, `created_at` e `updated_at`;
   - nulabilidade, `related_name` e políticas `on_delete` dos campos de usuário;
   - existência de classes-base, mixins ou mecanismos compartilhados de auditoria;
   - abas ou fieldsets atuais e sua ordem;
   - localização atual dos timestamps;
   - como os fluxos de criação e edição obtêm o usuário autenticado;
   - se o requisito já está atendido, parcialmente atendido ou ausente.
4. Confirme `AUTH_USER_MODEL`, o mecanismo de autenticação utilizado pelos fluxos atuais e os padrões de auditoria em módulos semelhantes.
5. Verifique como são implementadas as abas, os campos somente leitura e as mensagens no Admin/Jazzmin instalado.
6. Inspecione as migrations e avalie os dados que poderiam ser afetados sem alterá-los nem aplicar migrations.
7. Confirme se há fluxos de gravação fora do Admin que precisam receber a mesma auditoria, sem criar um fluxo paralelo.
8. Inspecione o estado atual das configurações e dos provedores SMTP apenas para confirmar o impacto potencial. Não altere valores, credenciais ou configuração.
9. Execute verificações iniciais somente se o ambiente permitir. Registre os comandos e resultados reais.
10. **Não modifique arquivos, não altere dados e não aplique migrations durante esta etapa.**

Apresente um diagnóstico conciso contendo:

- raiz, app e arquivos relevantes;
- inventário dos cinco módulos e seu estado atual;
- campos e mecanismos de auditoria existentes;
- modelo de usuário, nulabilidade e políticas `on_delete`;
- organização atual das abas e dos timestamps;
- convenções reais de forms, Admin/Jazzmin e gravação;
- riscos de migration e dados existentes;
- confirmação de que a configuração SMTP não será alterada;
- decisões pendentes que bloqueiam a implementação.

## 7. Etapa 2 — Plano

Com base na inspeção, apresente um plano breve antes de implementar, contendo:

1. Módulos que realmente precisam de alteração, com evidências encontradas.
2. Arquivos a criar ou modificar e justificativa.
3. Campos existentes, herdados, reutilizáveis ou que precisariam ser adicionados.
4. Estratégia para atribuir `created_by` e `updated_by` no servidor em todos os fluxos identificados.
5. Modelo de usuário confirmado e decisão ou pendência sobre nulabilidade e `on_delete`.
6. Organização da aba **Auditoria** em cada módulo, conforme a matriz da seção 1.
7. Timestamps que serão movidos visualmente somente em `typesprovider`, `connectionstatus` e `typespriority`, se estiverem atualmente na aba **Principal**.
8. Necessidade ou não de forms, services, signals, views, templates e JavaScript, justificada pelo código.
9. Migrations necessárias, compatibilidade e estratégia para preservar dados.
10. Testes a adicionar ou atualizar.
11. Impactos potenciais sobre as configurações SMTP e confirmação de que elas não serão alteradas.
12. Confirmação de que autenticação, permissões globais, outros apps e regras fora do escopo permanecerão inalterados.
13. Decisões pendentes que bloqueiam a implementação.

**Não avance para a Etapa 3 enquanto houver uma decisão essencial sobre autoria, política de exclusão, nulabilidade ou preservação de dados sem resposta.** Se uma convenção aprovada do projeto resolver uma divergência, registre a evidência e a decisão no plano. Aguarde aprovação do plano antes de implementar.

## 8. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes, implemente somente o escopo aprovado.

### 8.1 Models e persistência

- Preserve os nomes, as relações e as convenções existentes sempre que possível.
- Reutilize mecanismos de auditoria existentes quando forem compatíveis.
- Não duplique campos, relações, mixins, signals ou serviços.
- Mantenha `created_by` como autor original e imutável.
- Atribua `updated_by` no servidor após uma edição bem-sucedida, conforme a decisão aprovada.
- Preserve o comportamento automático atual de timestamps.
- Não altere `created_at` ou `updated_at` apenas para movê-los visualmente entre abas.
- Não inclua timestamps em `smtpconfiguration` ou `usageprofiles` por inferência.
- Não altere relações de usuário nem políticas `on_delete` sem decisão aprovada.
- Não use um usuário fixo ou padrão para preencher autoria.
- Não remova nem sobrescreva dados existentes.

### 8.2 Forms, Admin e proteção no servidor

- Atualize forms e Admin somente quando necessário para os fluxos encontrados.
- Remova os campos de auditoria da entrada editável do cliente ou apresente-os por mecanismo realmente somente leitura.
- Obtenha o usuário autenticado no servidor.
- Atribua `created_by` apenas na criação e preserve o valor nas edições.
- Atualize `updated_by` somente após uma edição válida e bem-sucedida.
- Ignore ou rejeite valores enviados pelo cliente para `created_by`, `updated_by`, `created_at` e `updated_at`.
- Garanta que todos os fluxos de gravação identificados sigam as mesmas regras, conforme a arquitetura aprovada.
- Preserve as validações, permissões e comportamento CRUD existentes.
- Configure os rótulos, widgets, `help_text`, placeholders e erros conforme os padrões existentes.
- Não acrescente máscaras desnecessárias aos campos de auditoria.

### 8.3 Admin/Jazzmin e disposição das abas

- Reutilize o mecanismo de abas confirmado na inspeção.
- Em `typesprovider`, `connectionstatus` e `typespriority`, apresente `created_by`, `updated_by`, `created_at` e `updated_at` na aba **Auditoria**. Mova visualmente os timestamps da aba **Principal** somente quando lá estiverem.
- Em `smtpconfiguration` e `usageprofiles`, inclua `created_by` e `updated_by` na aba **Auditoria**, preservando a posição e o comportamento dos timestamps existentes.
- Preserve os demais campos, a ordem e as permissões atuais, exceto pelas alterações aprovadas.
- Não gere migrations para mudanças exclusivamente visuais.

### 8.4 SMTP, processamento assíncrono e arquitetura

- Não altere autenticação, permissões globais, configurações SMTP, credenciais, provedores ou integrações de e-mail.
- Não crie notificações para eventos de auditoria.
- Mantenha as operações de CRUD e auditoria síncronas.
- Não introduza Celery, RabbitMQ, RQ ou Flower para registrar auditoria em operações síncronas simples.
- Não crie tarefas futuras, filas ou infraestrutura “por precaução”.
- Use Service Layer, signals, mixins ou Design Patterns somente quando forem compatíveis com a arquitetura existente e resolverem uma necessidade concreta.
- Não introduza algoritmos ou estruturas de dados complexos sem necessidade demonstrável; este escopo de auditoria não os exige por si só.
- Mantenha refatorações limitadas aos componentes estritamente necessários.

### 8.5 Migrations

Crie migrations somente quando houver uma alteração real no schema. Quando necessárias, elas devem:

- ter nomes descritivos e ser reversíveis quando tecnicamente possível;
- preservar registros existentes;
- avaliar nulos, relações, constraints e dependências;
- evitar atribuir autoria a uma conta fixa;
- evitar remoção ou sobrescrita automática de dados;
- seguir as convenções do repositório e ser compatíveis com a versão de Django e PostgreSQL encontradas;
- não ser aplicadas em produção.

Uma mudança apenas de fieldset, aba ou ordem visual não deve, por si só, gerar migration.

## 9. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme o padrão do projeto. Cubra, quando aplicável:

- criação com `created_by` obtido do usuário autenticado;
- preservação de `created_by` durante edições;
- atribuição de `updated_by` após edição bem-sucedida;
- proteção contra valores de auditoria enviados pelo cliente;
- comportamento de `updated_by` na criação conforme a decisão aprovada;
- comportamento automático de `created_at` e `updated_at`;
- ausência de campos ou mecanismos de auditoria duplicados;
- presença e ordem dos campos na aba **Auditoria** dos cinco módulos;
- movimentação de timestamps somente nos três módulos explicitamente indicados;
- preservação dos timestamps existentes em `smtpconfiguration` e `usageprofiles`;
- manutenção do CRUD, das validações e das permissões atuais;
- compatibilidade das migrations e preservação de dados, quando houver mudança de schema;
- confirmação de que as configurações SMTP não foram alteradas.

Execute e informe **somente resultados reais**:

1. Testes específicos dos módulos alterados e, quando viável, testes pertinentes do domínio `email_service`.
2. `python manage.py check`.
3. `python manage.py makemigrations --check`.
4. Inspeção das migrations e do plano de aplicação, se houver.
5. Revisão do diff para confirmar que as alterações ficaram restritas ao escopo aprovado.
6. Verificação de que autenticação, permissões globais, configurações SMTP, outros apps e infraestrutura fora do escopo não foram alterados.

Não declare comandos ou testes como aprovados se não tiverem sido executados. Se algum comando não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pela implementação. Não aplique migrations em produção.

## 10. Restrições

Não alterar:

- autenticação ou modelo global de usuários;
- permissões globais;
- módulos ou apps fora do escopo aprovado;
- regras existentes não relacionadas à auditoria solicitada;
- configurações SMTP, credenciais, provedores ou integrações de e-mail;
- estrutura geral do projeto ou suas convenções;
- Docker, Celery, RabbitMQ, Flower ou infraestrutura global sem necessidade aprovada;
- dados existentes por remoção, substituição ou atualização automática.

Não faça refatorações amplas, mudanças de dependências ou criação de infraestrutura sem necessidade comprovada e aprovação.

## 11. Critérios de aceite

1. Os cinco módulos foram inspecionados individualmente e nenhum campo ou mecanismo duplicado foi criado.
2. `created_by` é atribuído pelo servidor na criação e permanece imutável.
3. `updated_by` é atribuído pelo servidor após edição bem-sucedida, conforme a decisão aprovada.
4. Os campos de auditoria são somente leitura na interface e não podem ser controlados pelo navegador.
5. `created_at` e `updated_at` mantêm seu comportamento automático existente.
6. Os quatro campos solicitados aparecem na aba **Auditoria** em `typesprovider`, `connectionstatus` e `typespriority`.
7. Os campos `created_by` e `updated_by` aparecem na aba **Auditoria** em `smtpconfiguration` e `usageprofiles`.
8. Timestamps são movidos visualmente somente nos três módulos indicados, se estiverem atualmente na aba **Principal**.
9. O CRUD, as validações e as permissões existentes continuam funcionando.
10. A configuração SMTP permanece inalterada; o projeto continua com a configuração de provedor padrão existente, sem adição ou duplicação de configurações.
11. Não são criadas migrations para mudanças exclusivamente visuais.
12. `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
13. Migrations necessárias preservam os dados existentes.
14. Os testes pertinentes são executados e seus resultados são relatados com precisão.
15. Autenticação, permissões globais, outros apps e infraestrutura fora do escopo permanecem inalterados.

## 12. Sugestões de melhoria a avaliar no plano

Apresente estas sugestões como recomendações, não como decisões automaticamente aprovadas:

- Reutilizar um mecanismo de auditoria compartilhado já existente, se isso evitar duplicação sem ampliar o impacto a módulos não solicitados.
- Usar o modelo configurado em `AUTH_USER_MODEL` em vez de acoplar campos a uma classe de usuário presumida.
- Preservar `created_by` como autor original e usar `updated_by` para a última edição.
- Avaliar uma política `on_delete` que não apague registros de negócio quando um usuário for excluído.
- Manter `updated_by` nulo até a primeira edição, se isso corresponder ao padrão do projeto.
- Evitar migrations quando a mudança for somente visual.
- Não criar formulários, views, templates, JavaScript, filas ou dependências quando o Admin existente puder atender ao requisito.
- Não implementar máscaras para campos de auditoria; máscaras só devem ser consideradas em campos funcionais que realmente as exijam.
- Confirmar a regra de “um SMTP padrão” inspecionando a configuração atual, sem alterar credenciais ou provedores dentro deste escopo.
- Manter as operações de auditoria síncronas e testáveis, deixando eventual processamento assíncrono para um caso de uso futuro aprovado.

## 13. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Módulos alterados e módulos que já atendiam aos requisitos.
3. Resumo técnico das mudanças por módulo.
4. Lista dos arquivos criados ou modificados e a justificativa.
5. Campos de auditoria existentes, reutilizados ou adicionados.
6. Como `created_by` e `updated_by` são atribuídos e protegidos.
7. Política de usuário, nulabilidade e `on_delete` adotada e sua justificativa aprovada.
8. Como as abas foram organizadas e em quais módulos os timestamps foram movidos.
9. Migrations criadas, se houver, e estratégia de preservação de dados.
10. Testes e comandos executados, com resultados reais.
11. Pendências, riscos e comandos que ainda precisam ser executados.
12. Confirmação explícita de que autenticação, permissões globais, configuração SMTP, outros apps e infraestrutura fora do escopo não foram alterados.