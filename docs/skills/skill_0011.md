# Prompt técnico de implementação — Auditoria em “02. Personalidades” (`personalities`)

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente os ajustes de auditoria e organização dos formulários dos módulos **`businesssector`** e **`entity`**, pertencentes ao app **`personalities`** do projeto **BrasilCondo**.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, nomes de modelos, campos, relações, formulários, abas, serviços, templates ou comportamentos que não tenham sido confirmados no projeto.

Divida o trabalho em quatro etapas controladas: **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Se houver uma decisão essencial de domínio ou risco de dados sem resposta, registre a pendência e aguarde esclarecimento antes de executar a parte afetada.

## 1. Objetivo e escopo

Atualizar a auditoria e a disposição dos campos no Django Admin/Jazzmin — ou no fluxo administrativo realmente adotado pelo projeto — para:

- `personalities.businesssector` — **01. Ramos de Atividade**;
- `personalities.entity` — **02. Entidades**.

O escopo funcional solicitado é:

- apresentar `created_by` e `updated_by` na aba **Auditoria**;
- atribuir os usuários de auditoria no servidor, a partir do usuário autenticado;
- preservar o autor original em `created_by`;
- exibir `created_by` e `updated_by` como somente leitura;
- incluir `created_at` e `updated_at` na aba **Auditoria**;
- mover visualmente esses campos da aba **Principal** para **Auditoria** nos dois módulos;
- criar ou adaptar a aba **Auditoria** nos locais especificados neste documento.

O trabalho não autoriza mudanças em outros módulos, autenticação, permissões globais, configurações de e-mail ou infraestrutura. Não altere nomes, tipos, nulabilidade, relações ou comportamento dos campos existentes apenas para reorganizar a interface.

## 2. Campos e comportamento solicitados

### 2.1 `created_by` — Usuário que criou o registro

- Deve identificar o usuário autenticado que criou originalmente o registro.
- Deve ser atribuído pelo servidor na criação.
- Deve permanecer imutável durante edições.
- Deve ser apresentado como somente leitura no formulário/Admin.
- Valores enviados pelo navegador para esse campo devem ser ignorados.
- O exemplo `ocpcps` é meramente ilustrativo: não fixe esse usuário, não o use como valor padrão e não crie dependência de uma conta específica.

### 2.2 `updated_by` — Usuário de atualização

- Deve identificar o usuário autenticado responsável pela última edição bem-sucedida.
- Deve ser atribuído pelo servidor, nunca aceito como valor confiável do navegador.
- Deve ser somente leitura na interface.
- Confirme o comportamento na criação — por exemplo, manter o campo vazio até a primeira edição — conforme o padrão real do projeto. Não invente um usuário ou padrão de auditoria.

### 2.3 `created_at` e `updated_at`

Os requisitos informados são:

- `created_at`: `DateTimeField(auto_now_add=True)`;
- `updated_at`: `DateTimeField(auto_now=True)`;
- ambos devem aparecer na aba **Auditoria**.

Se os campos já existirem e tiverem esse comportamento, preserve-o. A mudança de aba é visual: **não altere tipo, nome, nulabilidade, valor, migration ou comportamento automático somente para reposicioná-los**.

Confirme se esses campos são herdados de uma classe-base, mixin ou mecanismo compartilhado. Não os duplique.

## 3. Alterações por módulo

### 3.1 `businesssector` — 01. Ramos de Atividade

- Criar ou adaptar a aba **Auditoria**.
- Incluir nessa aba `created_by`, `updated_by`, `created_at` e `updated_at`.
- Mover `created_at` e `updated_at` da aba **Principal** para **Auditoria**, caso estejam atualmente na Principal.
- Preservar os demais campos, sua ordem e o comportamento atual, salvo mudança estritamente necessária e aprovada.

### 3.2 `entity` — 02. Entidades

- Criar ou adaptar a aba **Auditoria** imediatamente depois da aba **Receita Federal**.
- Incluir nessa aba `created_by`, `updated_by`, `created_at` e `updated_at`.
- Mover `created_at` e `updated_at` da aba **Principal** para **Auditoria**, caso estejam atualmente na Principal.
- Preservar os demais campos, a ordem das abas e o comportamento atual, salvo mudança estritamente necessária e aprovada.

## 4. Relação com o usuário e integridade dos dados

Foi sugerido usar uma `ForeignKey` para `users` com `on_delete=models.CASCADE`. Trate isso como requisito a verificar, não como uma decisão técnica automaticamente segura.

Durante a inspeção:

- confirme o modelo de usuário configurado pelo Django, incluindo `AUTH_USER_MODEL`;
- examine os campos de auditoria e as políticas `on_delete` usados por módulos semelhantes;
- confirme os tipos, nomes, `null`, `blank`, `related_name` e migrations existentes;
- avalie se excluir um usuário com `on_delete=models.CASCADE` poderia apagar setores de atividade ou entidades e seu histórico;
- verifique se o sistema já possui campos equivalentes, uma classe-base ou um mecanismo compartilhado de auditoria.

**Não substitua relações existentes nem introduza `CASCADE` em novos campos sem avaliar o impacto.** Se a política solicitada puder causar perda de dados ou divergir do padrão do projeto, documente a evidência e solicite decisão antes de alterar ou criar a relação.

Se o usuário autenticado não estiver disponível em alguma forma de criação — por exemplo, importação, comando administrativo ou processo automático — não invente um usuário padrão. Identifique o fluxo e solicite definição para esse caso, se ele for relevante ao escopo.

## 5. Interface e fluxo administrativo

- Inspecione como o projeto implementa abas, fieldsets, formulários e campos somente leitura.
- Não presuma que a versão instalada do Jazzmin forneça abas de formulário sem configuração ou extensão adicional.
- Reutilize o mecanismo existente.
- Configure `created_by` e `updated_by` como somente leitura conforme o padrão real do projeto; a interface não substitui a atribuição e a proteção no servidor.
- Mantenha os timestamps gerenciados pelo sistema, não editáveis pelo usuário.
- Não adicione placeholders, máscaras ou JavaScript aos campos de auditoria: não são necessários para os requisitos apresentados.
- Crie ou adapte `ModelForm`, service, view, template ou JavaScript somente quando a inspeção demonstrar necessidade.
- Preserve o CRUD, as validações, as permissões e os fluxos existentes dos dois módulos.

## 6.1 Auditoria no servidor

Ao implementar:

- obtenha o usuário da requisição autenticada no servidor;
- atribua `created_by` somente na criação;
- preserve `created_by` nas edições;
- atribua `updated_by` após uma edição concluída com sucesso, conforme a convenção do projeto;
- ignore valores enviados pelo cliente para `created_by`, `updated_by`, `created_at` e `updated_at`;
- atualize os campos somente depois de validar a operação e antes de persistir o resultado bem-sucedido;
- não altere autenticação nem permissões globais para obter ou registrar o usuário.

## 7. Etapa 1 — Inspeção

Antes de editar arquivos:

1. Confirme a raiz do repositório, a configuração Django, as versões relevantes e o caminho real do app `personalities`.
2. Confirme a existência de `businesssector` e `entity`; não crie modelos duplicados.
3. Examine os modelos, migrations, formulários e componentes administrativos de ambos os módulos.
4. Localize e registre:
   - os arquivos e classes reais dos dois módulos;
   - os campos de auditoria existentes, seus tipos e sua origem;
   - as abas ou fieldsets atuais e a ordem dos campos;
   - se `created_at` e `updated_at` estão atualmente na aba Principal;
   - a posição atual da aba **Receita Federal** em `entity`;
   - o mecanismo usado para registrar o usuário criador e o último editor;
   - classes-base, mixins, signals ou serviços compartilhados de auditoria, se existirem.
5. Confirme o modelo de usuário, `AUTH_USER_MODEL`, relações de auditoria e políticas `on_delete`.
6. Confirme se a administração ocorre exclusivamente pelo Django Admin/Jazzmin ou se existem formulários, views ou telas próprias a reutilizar.
7. Verifique se mudanças no modelo são necessárias. Uma alteração somente de fieldset ou aba não deve gerar migration.
8. Avalie, sem modificar dados, os impactos de eventuais campos ou relações novos, incluindo nulabilidade, dados existentes e migrations dependentes.
9. Execute verificações iniciais somente se o ambiente permitir. Registre os comandos e os resultados reais, distinguindo falhas preexistentes das relacionadas à mudança.
10. **Não edite arquivos, não altere dados e não aplique migrations durante esta etapa.**

Apresente um diagnóstico conciso com:

- raiz, app e arquivos relevantes;
- estado atual de `businesssector` e `entity`;
- convenções de auditoria, usuário e campos automáticos;
- mecanismo real de abas e campos somente leitura;
- disposição atual dos campos e da aba **Receita Federal**;
- necessidade ou não de alterações nos models e migrations;
- riscos de dados e decisões pendentes.

## 8. Etapa 2 — Plano

Com base na inspeção, apresente um plano breve antes de implementar, contendo:

1. Arquivos a criar ou modificar e a justificativa.
2. Quais campos já existem, quais são herdados e quais, se houver, realmente precisam ser adicionados.
3. Estratégia de atribuição de `created_by` e `updated_by` no servidor.
4. Modelo de usuário confirmado e avaliação da política `on_delete`.
5. Organização proposta da aba **Auditoria** em `businesssector`.
6. Posição proposta da aba **Auditoria** em `entity`, imediatamente depois de **Receita Federal**.
7. Campos que serão movidos visualmente, sem alterar o model ou gerar migration desnecessária.
8. Necessidade ou não de forms, services, signals, views, templates ou JavaScript, justificada pelo código.
9. Migrations necessárias, se houver, e estratégia de preservação de dados.
10. Testes a adicionar ou atualizar.
11. Confirmação de que autenticação, permissões, outros apps, SMTP e infraestrutura permanecerão inalterados.
12. Decisões de domínio pendentes e seus impactos.

Não avance para a implementação enquanto houver uma decisão essencial sobre autoria, usuário de auditoria, política de exclusão ou preservação de dados sem resposta. Se uma convenção documentada e já aprovada no projeto resolver a questão, registre a evidência e a decisão no plano.

## 9. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes:

### 9.1 Models e persistência

- Altere os models somente se a inspeção demonstrar que isso é necessário e o plano for aprovado.
- Reutilize os campos ou mecanismos de auditoria existentes quando forem compatíveis.
- Não duplique `created_by`, `updated_by`, `created_at` ou `updated_at`.
- Não altere tipos, nomes, nulabilidade ou comportamento dos timestamps para movê-los entre abas.
- Mantenha `created_by` imutável após a criação.
- Atribua `updated_by` pelo servidor após edição bem-sucedida.
- Não altere relações ou políticas `on_delete` sem a decisão registrada no plano.
- Se a inclusão de campos exigir migration, avalie valores preexistentes, nulabilidade e estratégia de preenchimento antes de torná-los obrigatórios.
- Não remova nem sobrescreva dados existentes.

### 9.2 Forms e validação

- Atualize os formulários somente quando o fluxo existente exigir isso.
- Remova os campos de auditoria da entrada editável do cliente.
- Exiba-os como somente leitura quando forem apresentados no formulário.
- Obtenha o usuário autenticado no servidor para preencher a autoria.
- Não aceite do navegador valores de auditoria nem timestamps.
- Preserve as validações e mensagens existentes dos dois módulos.
- Não introduza validações de negócio novas que não sejam necessárias à auditoria aprovada.

### 9.3 Admin/Jazzmin e abas

- Atualize a configuração do `ModelAdmin`, fieldsets ou componente de abas segundo o mecanismo encontrado.
- Em `businesssector`, apresente os quatro campos solicitados na aba **Auditoria**.
- Em `entity`, apresente a aba **Auditoria** logo após **Receita Federal**.
- Mova visualmente `created_at` e `updated_at` da aba Principal para Auditoria nos dois módulos, somente se estiverem atualmente na Principal.
- Preserve os outros campos, a ordem existente e as permissões.
- Não altere a disposição de módulos fora do escopo.
- Não crie uma implementação paralela de interface se o Admin/Jazzmin existente atender ao requisito.

### 9.4 Arquitetura, processamento e escopo

- Use Service Layer, signals, mixins ou componentes compartilhados somente se já forem adotados ou se a inspeção demonstrar uma necessidade real.
- Mantenha a solução proporcional: atribuição de auditoria e reorganização de campos não exigem, por si só, algoritmos, estruturas de dados ou abstrações complexas.
- Não introduza Celery, RabbitMQ, RQ, Flower ou processamento assíncrono para preencher campos de auditoria durante operações síncronas.
- Não altere autenticação, permissões globais, outros apps, regras não relacionadas, Docker, SMTP ou integrações externas.
- Não faça refatorações amplas nem mudanças de dependências.

### 9.5 SMTP e integrações

Interprete **“somente um SMTP padrão”** como uma restrição para não adicionar, duplicar ou modificar configurações SMTP, provedores ou integrações de e-mail. Este trabalho não deve criar notificações por e-mail.

## 10. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme o padrão do repositório. Cubra, conforme aplicável:

- criação com `created_by` derivado do usuário autenticado;
- preservação de `created_by` durante uma edição;
- preenchimento de `updated_by` após edição bem-sucedida;
- ignorar ou rejeitar valores de auditoria enviados pelo cliente;
- comportamento automático de `created_at` e `updated_at`;
- ausência de duplicação de campos herdados ou mecanismos compartilhados;
- presença e ordem dos campos na aba **Auditoria** dos dois módulos;
- posição da aba **Auditoria** depois de **Receita Federal** em `entity`;
- remoção de `created_at` e `updated_at` da aba Principal somente nos dois módulos, quando aplicável;
- preservação do CRUD, das validações e das permissões existentes;
- compatibilidade das migrations e dos dados, caso o model precise ser alterado.

Execute e informe **somente os resultados reais**:

1. Testes específicos dos módulos alterados e, quando viável, testes pertinentes do app `personalities`.
2. Verificação do Django com `python manage.py check`.
3. Verificação de migrations com `python manage.py makemigrations --check`.
4. Inspeção de migrations e do plano de aplicação, se houver alterações no schema.
5. Revisão do diff para confirmar que as mudanças permaneceram no escopo aprovado.
6. Verificação de que autenticação, permissões, SMTP, outros apps e infraestrutura não foram alterados.

Não declare testes ou comandos como aprovados se não tiverem sido executados. Se algum comando não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pela alteração. Não aplique migrations em produção.

## 11. Critérios de aceite

- O escopo implementado corresponde somente a `personalities.businesssector` e `personalities.entity`.
- O CRUD e as validações existentes continuam funcionando.
- `created_by` é atribuído pelo servidor na criação e permanece imutável.
- `updated_by` é atribuído pelo servidor após uma edição bem-sucedida, conforme o padrão aprovado.
- Campos de auditoria e timestamps não podem ser controlados pelo navegador.
- `created_at` e `updated_at` mantêm seu comportamento automático atual.
- Em `businesssector`, os quatro campos aparecem na aba **Auditoria**.
- Em `entity`, a aba **Auditoria** aparece imediatamente depois de **Receita Federal**.
- `created_at` e `updated_at` são movidos visualmente da aba Principal para Auditoria nos dois módulos, sem alteração de schema quando não necessária.
- O modelo de usuário e as políticas de exclusão seguem evidências do repositório e decisões aprovadas.
- Não são criadas migrations para mudanças exclusivamente visuais.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- Autenticação, permissões, SMTP, outros apps e infraestrutura fora do escopo permanecem inalterados.

## 12. Sugestões de melhoria a avaliar no plano

Apresente as sugestões abaixo como recomendações, não como decisões automaticamente aprovadas:

- Reutilizar um mecanismo de auditoria existente, se isso evitar duplicação sem ampliar o impacto a módulos não solicitados.
- Usar `settings.AUTH_USER_MODEL` ou a referência configurada pelo projeto em vez de acoplar novos campos a um nome de classe presumido.
- Avaliar uma política de exclusão que preserve registros de negócio quando um usuário for removido; não substituir uma política existente sem aprovação.
- Manter `created_by` como autoria original e `updated_by` como último responsável pela alteração.
- Permitir que `updated_by` permaneça vazio até a primeira edição, se isso for compatível com a convenção existente.
- Evitar migrations quando a mudança for apenas a disposição dos campos no Admin.
- Evitar Service Layer, signals, JavaScript, filas e dependências adicionais se o fluxo atual não precisar deles.
- Testar a posição das abas e dos campos diretamente para reduzir regressões na interface.

## 13. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações.
3. Relação dos arquivos criados ou modificados, com justificativa.
4. Campos de auditoria que já existiam, que foram reutilizados ou que precisaram ser adicionados.
5. Migrations criadas, se houver, e estratégia de preservação dos dados.
6. Como foram atribuídos `created_by` e `updated_by` e tratada a política `on_delete`.
7. Como foram organizadas as abas e movidos os timestamps em cada módulo.
8. Testes e comandos executados, com resultados reais.
9. Pendências, riscos ou verificações ainda necessárias.
10. Confirmação explícita de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.