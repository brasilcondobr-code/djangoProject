# Prompt de implementação — “12. Contas Caixas” (`cashaccounts`)

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e Docker. Analise e implemente o módulo **“12. Contas Caixas” (`cashaccounts`)**, no app **`administrative`** do projeto **BrasilCondo**, seguindo a arquitetura, as convenções e as regras de domínio confirmadas no repositório.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o projeto antes de propor ou alterar arquivos.** Não presuma caminhos, nomes de classes, modelos, relações, interfaces, permissões ou comportamentos que não tenham sido confirmados.

Divida o trabalho em quatro etapas: **Inspeção, Plano, Implementação e Validação**. Não modifique arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Se houver decisões essenciais de escopo ou domínio sem resposta, solicite esclarecimento e aguarde antes de implementar o comportamento conflitante.

## 1. Objetivo e escopo

Implementar o cadastro de contas caixa no app `administrative`, utilizando o fluxo de CRUD adotado pelo projeto.

O escopo funcional informado inclui:

- associação obrigatória a um condomínio/unidade;
- associação obrigatória a uma conta bancária pertencente ao condomínio/unidade selecionado;
- código obrigatório de conta caixa, com geração automática sequencial;
- associação obrigatória a um plano de contas;
- ativação ou desativação do cadastro;
- auditoria de criação e atualização;
- validação de integridade no servidor e no banco de dados;
- interface administrativa compatível com o Django Admin/Jazzmin existente.

Mantenha as alterações pequenas e restritas ao módulo aprovado. Não altere autenticação, permissões globais, outros apps, SMTP, configurações de infraestrutura ou regras existentes fora do escopo.

## 2. Contexto técnico a confirmar

As seguintes informações são contexto inicial e devem ser confirmadas no repositório:

- Projeto: **BrasilCondo**.
- App: **`administrative`**.
- Módulo pretendido: **`cashaccounts`**, exibido como **“12. Contas Caixas”**.
- Tecnologias indicadas: Python, Django, PostgreSQL, Django Admin/Jazzmin e Docker.
- A arquitetura pode utilizar DDD, Service Layer, Clean Architecture, Celery, RabbitMQ e Flower.

Não introduza uma Service Layer, dependências, filas, providers externos ou infraestrutura apenas porque são mencionados no contexto. Reutilize os componentes existentes quando forem adequados ao caso.

Este cadastro não envolve arquivos nem execução de comandos de shell. Não adicione validação de caminhos, manipulação de arquivos, executores de shell, notificações ou tarefas assíncronas sem um requisito funcional aprovado.

## 3. Campos e requisitos informados

Confirme no repositório os nomes, tipos, modelos relacionados, nulabilidade, convenções e comportamentos existentes antes de criar ou alterar campos.

### 3.1 Aba “Principal”

#### `condominiumUnit` — Condomínio/Unidade

- Relação obrigatória com o modelo real de condomínio/unidade.
- Foi sugerida uma `ForeignKey` para `CondominiumUnit`.
- Foram sugeridos `on_delete=models.CASCADE` e `related_name="residents"`.

Esses nomes e comportamentos são sugestões a verificar, não decisões confirmadas. Inspecione o modelo real, a política de exclusão, as relações existentes e possíveis colisões de `related_name`. Não imponha `related_name="residents"` nem altere uma política de exclusão existente sem evidência e aprovação quando necessária.

#### `bankaccount` — Conta Bancária

- Relação obrigatória com o modelo real de conta bancária.
- O caminho foi descrito apenas como `administrative`; confirme a classe e sua localização no repositório.
- Foi sugerida uma `ForeignKey` com `on_delete=models.CASCADE` e `related_name="bankaccount"`.

Confirme o modelo real, a política de exclusão e a adequação do `related_name`. Não crie um novo cadastro de contas bancárias nem duplique um modelo já existente.

**Dependência por condomínio/unidade:**

- No formulário, as contas bancárias exibidas devem ser limitadas às associadas ao `condominiumUnit` selecionado.
- A filtragem visual pode utilizar recursos do Admin ou JavaScript já existentes, se disponíveis.
- No servidor, valide novamente que a conta bancária selecionada pertence ao condomínio/unidade informado. Não confie apenas nas opções apresentadas pelo navegador.
- A relação deve continuar protegida diante de requisições manipuladas manualmente.

Confirme como as contas bancárias se relacionam com condomínio/unidade no modelo real antes de escolher a consulta ou a implementação da filtragem dinâmica.

#### `cashAccount` — Conta de Caixa

- Campo obrigatório de texto, informado como `CharField(max_length=20)`.
- A apresentação desejada é um código no formato ilustrativo `001.001`.
- O requisito solicita geração sequencial automática, com exemplos como `001.001`, `001.002`, `001.003`.
- Foi solicitada máscara visual equivalente a `999.999`, permitindo somente números.

A máscara é apenas conveniência de interface e não deve ser usada como mecanismo de validação. Valide o formato e a unicidade no servidor e, quando apropriado, no banco.

**O formato e o escopo da sequência precisam ser confirmados antes da implementação.** O requisito não esclarece:

- se a sequência é global ou reinicia por condomínio/unidade;
- se depende também da conta bancária ou do plano de contas;
- se o primeiro segmento representa um grupo, uma categoria, um nível contábil ou apenas parte do número sequencial;
- se `001.001` é um valor literal inicial ou se os dois grupos numéricos têm significados distintos;
- o que acontece ao excluir uma conta: se a numeração pode ser reutilizada ou se a sequência deve continuar;
- se usuários podem editar manualmente o código após a criação;
- se os códigos gerados devem ser protegidos contra alterações enviadas pelo navegador.

Não invente essas regras. Durante a inspeção, procure códigos ou serviços sequenciais existentes que possam esclarecer a convenção. Se o repositório não resolver a questão, apresente opções no diagnóstico e aguarde decisão.

**Concorrência:** a geração deve impedir duplicidade se duas requisições forem processadas simultaneamente. Escolha uma estratégia compatível com o projeto e PostgreSQL, por exemplo, uma constraint de unicidade adequada e geração transacional com bloqueio ou outro mecanismo comprovadamente seguro. Uma consulta de “maior valor + 1” sem proteção contra concorrência não é suficiente.

Não implemente uma estrutura de contador, algoritmo de sequência ou abstração complexa sem necessidade comprovada. A estratégia deve ser simples, testável e coerente com o formato e o escopo aprovados.

#### `chartOfAccounts` — Plano de Contas

- Relação obrigatória com o modelo real de plano de contas.
- Foi indicada uma `ForeignKey` para `chartofaccount`, com `on_delete=models.CASCADE` e `related_name="administrative"`.

Confirme a classe, o app, a política de exclusão, o nome do campo e a adequação do `related_name`. Não altere o módulo existente de plano de contas nem imponha uma regra de associação ao condomínio que não esteja definida no domínio.

Use um seletor com busca somente se houver suporte compatível já instalado e utilizado pelo projeto.

### 3.2 Aba “Auditoria”

#### `is_active` — Ativo

- Booleano com padrão `True`.
- Apresentação conforme o padrão do Admin/Jazzmin.

#### `created_by` — Usuário que criou o registro

- Preenchido no servidor na criação, usando o usuário autenticado.
- Somente leitura na interface.
- Imutável durante edições.
- Não aceitar valor enviado pelo navegador.
- O exemplo `ocpcps` é ilustrativo: não fixar um usuário nem usá-lo como valor padrão.

#### `updated_by` — Usuário da última atualização

- Preenchido no servidor quando uma edição for concluída com sucesso, conforme o padrão do projeto.
- Somente leitura na interface.
- Não aceitar valor enviado pelo navegador.

Confirme o modelo de usuário configurado pelo projeto e siga o padrão existente. Não presuma uma classe chamada `users` sem inspecionar `AUTH_USER_MODEL`, imports e migrations. Avalie cuidadosamente o `on_delete` proposto para os relacionamentos de auditoria: excluir um usuário não deve apagar contas caixa em cascata sem uma regra de domínio confirmada.

#### `created_at` e `updated_at`

- `created_at`: preenchido automaticamente na criação.
- `updated_at`: atualizado automaticamente nas alterações.
- Campos não editáveis nem controláveis pelo cliente.

Não adicione campos adicionais de auditoria, status ou históricos sem necessidade comprovada e aprovação.

## 4. Unicidade e integridade

Foi informada a regra `unique_together = ['condominiumUnit', 'bankaccount', 'cashAccount']`.

Antes de implementar, confirme se a regra representa a intenção do domínio. Avalie especialmente se o código `cashAccount` deve ser único:

- em todo o sistema;
- por condomínio/unidade;
- por conta bancária;
- ou pela combinação de condomínio/unidade, conta bancária e código.

Use **uma única definição de unicidade no banco** para a regra aprovada, compatível com a versão de Django encontrada. Evite declarar a mesma regra de forma redundante em `unique_together`, `unique=True` e `UniqueConstraint`.

A validação do formulário deve apresentar mensagem amigável, mas não substitui a constraint do banco nem a proteção contra concorrência.

Antes de adicionar uma constraint:

- examine as migrations e os dados existentes, se houver acesso seguro ao banco de desenvolvimento;
- procure duplicidades na chave de unicidade proposta;
- não remova, altere ou consolide registros automaticamente;
- se houver conflitos, interrompa a inclusão da constraint e apresente o diagnóstico e uma estratégia segura para aprovação.

A validação de que `bankaccount` pertence ao `condominiumUnit` selecionado é uma regra separada da unicidade e deve ser aplicada no servidor.

## 5. Divergências e decisões bloqueantes

Não resolva silenciosamente estas inconsistências:

1. **CRUD versus bloqueio de edição:** o objetivo solicita criação, edição/alteração, visualização e exclusão; o requisito do formulário diz “não permitir edição dos registros, apenas exclusão”. Apresente a divergência e solicite decisão explícita. Não habilite nem bloqueie a edição por suposição. A implementação não deve contrariar uma regra de domínio ou decisão de produto aprovada.

2. **Formato e escopo da sequência:** `001.001` e os exemplos de incremento não definem a composição do código, o escopo de geração nem a política de exclusão ou reutilização de números. Solicite uma decisão quando o repositório não fornecer evidência suficiente.

3. **Unicidade:** confirme se a regra composta por condomínio/unidade, conta bancária e código é correta ou se o código deve ser único em outro escopo.

4. **Modelos e nomes de relações:** confirme os modelos reais de condomínio/unidade, conta bancária, plano de contas e usuário. Não copie automaticamente `residents`, `bankaccount` ou `administrative` como `related_name`.

5. **Política de exclusão:** avalie os efeitos de `on_delete=models.CASCADE` para condomínio/unidade, conta bancária, plano de contas e usuário. Não altere políticas existentes nem crie cascatas destrutivas sem evidência e aprovação.

6. **Plano de contas por condomínio:** a solicitação não define se o plano de contas precisa pertencer ao condomínio/unidade escolhido. Verifique as relações e regras existentes. Não imponha essa validação nem a omita caso o domínio já a exija; registre a evidência e a decisão.

7. **Máscara versus código gerado:** confirme se a máscara deve ser usada apenas para exibir e digitar um valor ou se o código será sempre gerado pelo servidor. Não permita que a máscara ou o JavaScript substituam a validação nem que o cliente sobrescreva a numeração gerada.

8. **Abas do Admin:** confirme se o Django Admin/Jazzmin instalado oferece abas de formulário compatíveis e como o projeto já organiza esse tipo de interface. Não adicione dependência ou template personalizado apenas para criar abas sem aprovação.

## 6. Etapa 1 — Inspeção

Antes de alterar arquivos:

1. Confirme a raiz do repositório, as configurações Django, as versões relevantes e o caminho real do app `administrative`.
2. Verifique se `cashaccounts` ou um cadastro equivalente já existe. Não crie um modelo duplicado.
3. Localize e examine:
   - modelos e migrations de contas caixa, contas bancárias, condomínio/unidade e plano de contas;
   - relações, nomes de campos, `on_delete`, `related_name`, constraints e índices;
   - formulários, `ModelAdmin`, configurações do Jazzmin e recursos de abas;
   - services, repositories, selectors e validators, se existirem;
   - views, URLs, templates e JavaScript relacionados;
   - padrões de busca em campos relacionais e de filtragem de opções dependentes;
   - campos de auditoria e o modelo de usuário configurado;
   - testes e configuração de testes;
   - exemplos de geração de códigos sequenciais em outros módulos, se houver.
4. Confirme como uma conta bancária se relaciona com condomínio/unidade e se o sistema já possui filtragem de campos relacionais.
5. Inspecione a regra de unicidade proposta e os dados relevantes sem modificá-los. Não aplique migrations nesta etapa.
6. Verifique se há sequências existentes, códigos duplicados ou padrões de formatação relevantes, sem alterar registros.
7. Confirme se o módulo é administrado exclusivamente pelo Django Admin/Jazzmin ou se há outro fluxo a reutilizar.
8. Execute verificações iniciais somente se o ambiente permitir. Registre os comandos e seus resultados reais.
9. **Não modifique arquivos, não altere dados e não aplique migrations durante a inspeção.**

Apresente um diagnóstico conciso contendo:

- raiz, app e arquivos relevantes;
- estado atual de `cashaccounts` e dos modelos relacionados;
- modelos e relacionamentos confirmados;
- convenções de auditoria, Admin/Jazzmin e Service Layer;
- relação entre conta bancária e condomínio/unidade;
- padrões de numeração encontrados;
- risco de duplicidades e concorrência;
- divergências e decisões pendentes.

## 7. Etapa 2 — Plano

Com base na inspeção, apresente um plano breve antes de implementar. Inclua:

1. Arquivos a criar ou modificar e a justificativa.
2. Modelo e nomes de classes/campos confirmados no repositório.
3. Relações reais com condomínio/unidade, conta bancária, plano de contas e usuário.
4. Regra proposta para validar que a conta bancária pertence ao condomínio/unidade selecionado.
5. Regra aprovada para associar plano de contas ao registro, sem impor restrições não confirmadas.
6. Formato, escopo, sequência, política de edição e comportamento após exclusão do `cashAccount`.
7. Estratégia de geração segura contra concorrência e reexecução.
8. Regra única de unicidade e estratégia para duplicidades existentes.
9. Configuração prevista do ModelForm, Admin/Jazzmin, abas, busca, widgets, máscara, placeholders, `help_text` e mensagens.
10. Necessidade ou não de Service Layer, views, URLs, templates e JavaScript, com justificativa baseada no código.
11. Migrations necessárias e estratégia de preservação dos dados.
12. Testes a adicionar ou atualizar.
13. Decisão explícita sobre edição versus bloqueio de edição.
14. Confirmação de que autenticação, permissões globais, SMTP, outros apps e configurações de infraestrutura permanecerão inalterados.
15. Lista de decisões pendentes que bloqueiam a implementação.

**Não avance para a implementação enquanto houver uma decisão essencial sem resposta, uma duplicidade incompatível com a constraint ou uma regra de geração que não possa ser inferida com segurança.**

## 8. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes, implemente somente o escopo aprovado.

### 8.1 Modelo e persistência

- Preserve nomes, relações e convenções existentes sempre que possível.
- Implemente ou altere o modelo somente se a inspeção confirmar que isso é necessário.
- Utilize os modelos reais de condomínio/unidade, conta bancária, plano de contas e usuário.
- Garanta os campos obrigatórios e os tipos confirmados.
- Implemente a regra de unicidade aprovada uma única vez no banco.
- Não introduza relações, estados, campos de sequência ou campos de auditoria não aprovados.
- Não remova nem sobrescreva dados existentes.
- Crie índices somente quando justificados por constraints ou consultas reais.
- Escolha `on_delete` com base no domínio e nas convenções existentes; não use `CASCADE` automaticamente.

### 8.2 Geração de `cashAccount`

Centralize a geração no componente de domínio ou serviço apropriado, conforme a arquitetura confirmada. A geração deve:

- utilizar exatamente o formato e o escopo aprovados;
- ser executada no servidor;
- impedir duplicidades mesmo diante de requisições concorrentes;
- respeitar a constraint de unicidade;
- não confiar em valor enviado pelo navegador;
- retornar erros de domínio ou respostas consistentes com os padrões existentes;
- evitar algoritmos ou estruturas de dados mais complexos do que o problema exige.

Não implemente geração baseada apenas em uma consulta desprotegida ao maior código existente. Se a regra aprovada exigir contador, bloqueio ou outro mecanismo de concorrência, explique a estratégia, implemente-a de acordo com o banco e teste-a.

Se o código puder ser editado após a criação, valide a alteração segundo a mesma regra de unicidade e proteja a atualização contra concorrência. Se o código for imutável após a geração, torne essa regra efetiva no servidor, não apenas na interface.

### 8.3 Relações e validação de conta bancária

- Filtre as opções da conta bancária no formulário segundo o condomínio/unidade selecionado, usando os recursos existentes.
- Revalide no servidor que a conta bancária selecionada pertence à unidade informada.
- Rejeite relações incompatíveis mesmo se forem enviadas manualmente na requisição.
- Use mecanismo de busca para os selects somente se já estiver disponível e compatível.
- Preserve as demais regras de acesso e permissões existentes.

### 8.4 Formulário e Admin/Jazzmin

Crie ou adapte o ModelForm e o Admin conforme os padrões do projeto:

- organize os campos nas abas **Principal** e **Auditoria**, somente se o recurso estiver disponível e adotado pelo projeto;
- utilize widgets de seleção e busca compatíveis com os recursos instalados;
- use máscara apenas se `cashAccount` for informado pelo usuário; se a geração for automática, não apresente um campo que sugira edição manual sem aprovação;
- se a máscara for usada, aplique validação correspondente no backend e aceite somente o formato aprovado;
- configure `labels`, `help_text`, placeholders e mensagens claras em português;
- proteja campos de auditoria e valores gerados pelo servidor contra alterações enviadas pelo cliente;
- preserve mensagens e dados submetidos quando houver erros de validação;
- não use JavaScript como controle de integridade.

Não crie views, URLs, templates ou JavaScript próprios se o Admin e os componentes existentes forem suficientes. Se a filtragem dinâmica exigir JavaScript ou um endpoint, justifique no plano, siga os padrões existentes e revalide todos os dados no servidor.

### 8.5 Service Layer e processamento assíncrono

- Utilize Service Layer somente se houver padrão existente ou se as regras de domínio precisarem de centralização reutilizável.
- Mantenha o serviço testável sem dependência direta do Admin.
- Use transações quando houver gravações relacionadas que precisem ser consistentes.
- Use logging estruturado conforme os padrões existentes, sem registrar dados sensíveis desnecessários.
- Mantenha as operações CRUD e a geração da conta síncronas, salvo requisito aprovado que justifique processamento assíncrono.
- Não adicione Celery, RabbitMQ, RQ ou Flower como dependências obrigatórias para este cadastro.
- Não crie tarefas futuras de limpeza de arquivos, compactação, auditoria, notificações ou métricas: não há requisito funcional de arquivo ou processo assíncrono neste módulo.
- Não adicione envio de e-mail nem altere a configuração SMTP.

### 8.6 Migrations

Crie migrations somente se o estado real do modelo exigir. Quando necessárias, elas deverão:

- ter nome descritivo e ser reversíveis quando tecnicamente possível;
- preservar os dados existentes;
- evitar operações destrutivas;
- avaliar duplicidades antes de adicionar constraints;
- ser compatíveis com a versão de Django, PostgreSQL e fluxo Docker encontrados;
- seguir as convenções do repositório;
- não ser aplicadas em produção.

Se houver dados incompatíveis com a constraint, pare antes de aplicá-la. Não altere códigos existentes automaticamente.

## 9. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme os padrões do repositório. Cubra, quando aplicável:

- criação e consulta de contas caixa;
- atualização e exclusão, conforme a decisão aprovada;
- obrigatoriedade dos campos;
- valor padrão `is_active=True`;
- preenchimento de `created_by` e imutabilidade em edições;
- preenchimento de `updated_by` em edições;
- proteção dos campos de auditoria contra valores enviados pelo cliente;
- validação da associação entre conta bancária e condomínio/unidade;
- filtragem das opções da conta bancária na interface, se implementada;
- validação do formato de `cashAccount`;
- geração sequencial conforme escopo e formato aprovados;
- rejeição de códigos duplicados;
- comportamento de edição do código, conforme a regra aprovada;
- proteção contra colisões em concorrência, na medida suportada pelo ambiente de teste;
- unicidade da combinação aprovada;
- registro e configuração do Admin/Jazzmin;
- migrations e preservação dos dados existentes, quando pertinente.

Execute e informe **somente resultados reais**:

1. Testes específicos do módulo e, quando viável, testes pertinentes do app `administrative`.
2. Verificação do Django: `python manage.py check`.
3. Verificação de migrations: `python manage.py makemigrations --check`.
4. Inspeção das migrations geradas e do plano de aplicação, se houver.
5. Revisão do diff para confirmar que as alterações ficaram restritas ao escopo aprovado.
6. Verificação de que autenticação, permissões globais, SMTP, outros apps e configurações de infraestrutura não foram alterados.

Não declare testes ou comandos como aprovados se não tiverem sido executados. Se um comando não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pela alteração. Não aplique migrations em produção.

## 10. Restrições

Não alterar:

- autenticação ou permissões globais;
- outros apps ou módulos fora de `administrative.cashaccounts`;
- regras existentes não relacionadas ao cadastro;
- estrutura geral do projeto ou convenções arquiteturais;
- configurações SMTP, provedores ou integrações de e-mail;
- configurações globais de Docker, Celery, RabbitMQ ou Flower sem necessidade comprovada;
- dados existentes por remoção, consolidação ou sobrescrita.

Não faça refatorações amplas, mudanças de dependências ou criação de infraestrutura sem necessidade comprovada e aprovação.

## 11. Critérios de aceite

- O módulo implementado é `administrative.cashaccounts`, confirmado no repositório.
- O CRUD segue a decisão documentada sobre edição e exclusão.
- O relacionamento de condomínio/unidade aponta para o modelo real confirmado.
- A conta bancária exibida pertence ao condomínio/unidade selecionado e essa regra é validada no backend.
- O plano de contas usa o modelo real e segue somente as regras de associação aprovadas.
- `cashAccount` é gerado ou validado no servidor conforme o formato, escopo e política aprovados.
- A geração e a unicidade são protegidas contra colisões concorrentes por uma estratégia implementada e testada.
- A constraint de unicidade corresponde à regra de domínio aprovada e é definida uma única vez.
- `is_active`, `created_by`, `updated_by`, `created_at` e `updated_at` comportam-se conforme os requisitos e os padrões do projeto.
- Admin/Jazzmin, abas, widgets, busca, máscara e mensagens funcionam de acordo com os recursos confirmados.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- Migrations, se necessárias, preservam dados e consideram duplicidades.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- Autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo permanecem inalterados.

## 12. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações realizadas.
3. Relação dos arquivos criados ou modificados e justificativa.
4. Migration criada, se aplicável, e estratégia de preservação dos dados.
5. Decisões adotadas sobre o modelo de condomínio/unidade, conta bancária, plano de contas e auditoria.
6. Formato, escopo, geração, edição e proteção contra concorrência de `cashAccount`.
7. Decisão tomada sobre edição versus bloqueio de edição.
8. Testes e comandos executados, com resultados reais.
9. Pendências e riscos remanescentes.
10. Confirmação explícita de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.