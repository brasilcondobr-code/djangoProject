# Prompt de implementação — “13. Contas a Receber” (`accountsReceivable`)

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente o módulo **“13. Contas a Receber” (`accountsReceivable`)** no app **`financial`** do projeto **BrasilCondo**, respeitando a arquitetura, as convenções e as regras de domínio confirmadas no repositório.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o projeto antes de propor ou alterar arquivos.** Não presuma caminhos, modelos, campos, relações, permissões, interfaces ou comportamentos que não tenham sido confirmados.

Divida o trabalho em quatro etapas controladas: **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Quando uma decisão essencial de domínio estiver pendente, formule perguntas objetivas e aguarde esclarecimento antes de implementar o comportamento conflitante.

## 1. Objetivo e escopo

Implementar o cadastro e a manutenção de **Contas a Receber** pelo fluxo de CRUD adotado pelo app `financial`, incluindo:

- criação, consulta, edição e exclusão conforme as regras de estado aprovadas;
- cálculo e validação de valores financeiros no servidor;
- associação e consulta de um ou mais recebimentos;
- atualização de saldo e status;
- ações administrativas **“Atualizar Contas a Receber”** e **“Efetuar Recebimento”**;
- anexos para a conta e para cada recebimento, conforme a estrutura aprovada;
- auditoria de criação e atualização;
- interface compatível com o fluxo existente do Django Admin/Jazzmin ou com outro fluxo comprovadamente adotado pelo projeto.

Valide as regras de negócio no backend. Formulários, JavaScript, widgets, modais e máscaras podem melhorar a experiência, mas não substituem validação de servidor, autorização, integridade do banco ou proteção contra concorrência.

Mantenha as alterações pequenas e limitadas ao escopo aprovado. Não refatore módulos fora do necessário. Não implemente regras de Contas a Pagar em Contas a Receber por simples semelhança: confirme a aplicação de cada regra ao domínio deste módulo.

## 2. Contexto técnico a confirmar

As informações recebidas indicam, como contexto inicial:

- Projeto: **BrasilCondo**.
- App/domínio: **`financial`**.
- Módulo: **`accountsReceivable`**, apresentado como “13. Contas a Receber”.
- Tecnologias possíveis: Python, Django, PostgreSQL, Django Admin/Jazzmin e Docker.
- Arquitetura possível: DDD, Service Layer e Clean Architecture.
- Processamento assíncrono futuro possível: Celery, RabbitMQ, RQ e Flower.

Confirme caminhos, versões, dependências, arquitetura e padrões diretamente no repositório. Use Celery, RabbitMQ, RQ ou Flower somente quando existir um requisito aprovado que justifique processamento assíncrono. CRUD, cálculo de status e registro de recebimentos devem permanecer síncronos na primeira versão, salvo decisão expressa em contrário.

Não adicione provedores externos, tarefas de shell, notificações ou infraestrutura apenas por estarem mencionados como possibilidades tecnológicas.

## 3. Campos e requisitos informados

Os nomes abaixo são requisitos iniciais. Confirme no código os nomes efetivos, tipos, relações, nulabilidade, choices, `on_delete` e convenções antes de criar ou alterar campos.

### 3.1 Aba “Principal”

#### `condominium` — Condomínio

- Campo obrigatório.
- Seletor com busca, se houver recurso compatível já utilizado no projeto.
- Relação informada: `ForeignKey` para o modelo `condominium`, com `on_delete=models.CASCADE` e `related_name="condominium"`.

Confirme a classe e o app reais, a convenção de nomes, a política de exclusão e possíveis conflitos de `related_name`. Não copie automaticamente os nomes ou a política sugeridos. Avalie especialmente se excluir um condomínio poderia apagar registros financeiros ou seu histórico.

#### `paymaster` — Entidade

- Campo obrigatório.
- Seletor com busca, se houver suporte compatível já disponível.
- Relação informada: `ForeignKey` para `entity`, com `on_delete=models.CASCADE` e `related_name="personalities"`.

Confirme se a entidade pagadora precisa pertencer ao condomínio selecionado. Se essa regra existir, valide a relação no servidor, além de filtrar visualmente as opções. Não confie apenas no formulário ou no navegador.

#### `financialOperations` — Operações Financeiras

- Campo obrigatório.
- Seletor com busca, se houver recurso compatível.
- Relação informada: `ForeignKey` para `financialtransaction`, com `on_delete=models.CASCADE` e `related_name="parameters"`.

Confirme o modelo, o app, a semântica da relação e os nomes reais. Não crie ou duplique o cadastro de operações financeiras.

#### `title` — Título

- Campo obrigatório;
- texto com até 255 caracteres;
- permite conteúdo alfanumérico.

#### `receivedDate` — Data de Recebimento

- Campo obrigatório, informado como `DateField`;
- usar widget de calendário;
- apresentar a data atual ao incluir um registro, conforme o requisito inicial.

O nome sugere a data em que o recebimento ocorreu, mas o formulário representa uma conta a receber que pode ainda não ter sido paga. Confirme se o campo significa data de emissão/criação da obrigação, data prevista ou data de recebimento efetivo. Não registre automaticamente uma obrigação como recebida nem use a data atual como valor definitivo sem esclarecer essa semântica.

Se a data atual for apenas um valor inicial editável, documente isso. Se o campo representar um evento efetivo de recebimento, determine qual entidade e regra devem registrar essa data.

#### `dueDate` — Data de Vencimento

- Campo obrigatório, informado como `DateField`;
- usar widget de calendário;
- apresentar inicialmente a data atual no formulário, conforme a solicitação.

Confirme se a data atual é somente um valor inicial editável ou se há outra regra de preenchimento. A semântica de `dueDate` afeta os estados “A vencer” e “Vencido”.

#### `scope` — Competência

- Competência mensal, inicialmente descrita como `DateField`;
- widget de mês/ano, como `input_type="month"`, se compatível com o fluxo existente;
- apresentar o mês e ano atuais ao criar um registro;
- exemplo de exibição: `11/2026`.

Confirme como o projeto representa competências. Prefira, se compatível com o domínio e com o código existente, uma representação canônica, como uma data correspondente ao primeiro dia do mês, em vez de armazenar texto localizado. Normalize e valide o valor no servidor; não dependa do formato enviado pelo navegador nem de JavaScript.

#### `documentNumber` — Número do Documento

- Campo opcional;
- texto alfanumérico com até 50 caracteres;
- não adicionar máscara ou unicidade sem regra aprovada.

#### Valores e percentuais

Os campos percentuais foram escritos com `%` nos requisitos, mas nomes com esse caractere não são apropriados para atributos Python ou campos Django. Preserve os rótulos funcionais na interface e proponha nomes técnicos válidos conforme as convenções do projeto.

| Campo funcional | Tipo informado | Regra inicial |
|---|---|---|
| `originalValue` — Valor original | Decimal opcional, até 14 dígitos e 2 casas | Valor principal antes dos ajustes |
| Percentual de desconto | Decimal opcional, 4 dígitos e 2 casas | Percentual informado pelo usuário |
| `discountAmount` — Valor do desconto | Decimal opcional, até 14 dígitos e 2 casas | Calculado a partir do valor original e percentual |
| Percentual de multa | Decimal opcional, 4 dígitos e 2 casas | Percentual informado pelo usuário |
| `fineAmount` — Valor da multa | Decimal opcional, até 14 dígitos e 2 casas | Calculado a partir do valor original e percentual |
| Percentual de juros | Decimal opcional, 4 dígitos e 2 casas | Percentual informado pelo usuário |
| `interestAmount` — Valor dos juros | Decimal opcional, até 14 dígitos e 2 casas | Calculado a partir do valor original e percentual |
| Percentual de encargos | Decimal opcional, 4 dígitos e 2 casas | Percentual informado pelo usuário |
| `chargesAmount` — Valor dos encargos | Decimal opcional, até 14 dígitos e 2 casas | Calculado a partir do valor original e percentual |
| `totalAmount` — Valor total | Decimal opcional, até 14 dígitos e 2 casas | Calculado no servidor pela fórmula aprovada |
| `balance` — Saldo | Decimal, até 14 dígitos e 2 casas | Valor restante, controlado pelo servidor |

As fórmulas iniciais informadas para os componentes são:

$$
\text{discountAmount} = \text{originalValue} \times \frac{\text{discountPercent}}{100}
$$

$$
\text{fineAmount} = \text{originalValue} \times \frac{\text{penaltyPercent}}{100}
$$

$$
\text{interestAmount} = \text{originalValue} \times \frac{\text{feesPercent}}{100}
$$

$$
\text{chargesAmount} = \text{originalValue} \times \frac{\text{chargesPercent}}{100}
$$

A fórmula solicitada para o total soma todos os componentes, inclusive o desconto:

$$
\text{totalAmount} =
\text{originalValue}
+ \text{discountAmount}
+ \text{fineAmount}
+ \text{interestAmount}
+ \text{chargesAmount}
$$

Essa fórmula pode estar semanticamente invertida, pois um desconto normalmente reduz o valor devido. **Não escolha silenciosamente entre somar ou subtrair o desconto.** Confirme a fórmula de domínio, os limites dos percentuais e a política de arredondamento antes da implementação.

Requisitos técnicos:

- Usar aritmética decimal para cálculos financeiros; não usar ponto flutuante binário.
- Recalcular e validar valores derivados no servidor, mesmo que JavaScript apresente uma prévia.
- Confirmar se os componentes calculados podem ser editados manualmente ou se são sempre derivados.
- Definir o tratamento de valores nulos, zero, negativos, percentuais fora dos limites, precisão e arredondamento.
- Máscaras monetárias são apenas conveniência visual. Conversão e validação devem ocorrer no servidor.

#### `chartOfAccounts` — Plano de Contas

- Campo obrigatório;
- seletor com busca, se houver suporte compatível;
- relação informada: `ForeignKey` para `chartofaccount`, com `on_delete=models.CASCADE` e `related_name="administrative"`.

Confirme a classe, o app, a política de exclusão e a adequação do `related_name`. Não altere o cadastro de plano de contas nem utilize cascata destrutiva sem evidência e aprovação.

#### `cashAccount` — Conta de Caixa

O requisito descreve esse campo como `CharField(max_length=20)` com máscara numérica `999.999`, mas também afirma que deve apresentar a lista de contas caixa cadastradas.

Confirme se o campo deve ser:

- texto contendo um código digitado;
- uma relação para um cadastro existente de contas caixa; ou
- outro tipo de campo já adotado no domínio.

Não implemente um campo de texto ou uma relação por inferência. Se for texto, valide no servidor o formato aprovado. Se for relação, utilize o modelo real e valide sua compatibilidade com o condomínio quando essa regra existir.

#### `balance` — Saldo

- Campo decimal com até 14 dígitos e 2 casas decimais;
- somente leitura na inclusão e na alteração;
- valor inicial solicitado: igual a `totalAmount`;
- não aceitar do cliente valores que substituam o saldo persistido.

JavaScript pode exibir uma prévia, mas o servidor deve calcular e persistir o saldo segundo as regras aprovadas. Em princípio, o saldo deve ser derivado do total e dos recebimentos válidos, e não alterado diretamente pelo navegador.

#### Anexos da conta

- O campo informado é `file`;
- caminho inicial sugerido: `financial/accountsPayable/`;
- anexos obrigatórios;
- extensões informadas: `.doc`, `.docx`, `.pdf`, `.odt`, `.txt` e `.rtf`;
- deve ser possível anexar múltiplos arquivos.

Um `FileField` padrão representa um arquivo por registro. Inspecione a estratégia de arquivos do projeto e avalie uma entidade ou tabela de anexos relacionada à conta, caso seja necessária. Confirme se o caminho `financial/accountsPayable/` está correto para Contas a Receber; não o corrija nem o reutilize sem verificar as convenções de armazenamento.

Defina se “obrigatório” significa exigir pelo menos um arquivo na criação, e como essa regra se aplica a edições posteriores. Valide os anexos no servidor, incluindo extensão, tamanho e conteúdo conforme os padrões e limites existentes. Não confie somente no nome do arquivo ou no `Content-Type` enviado pelo cliente.

## 4. Aba “Recebimento”

### 4.1 Tabela de recebimentos

Apresentar uma tabela responsiva chamada `receivables_accountsReceivable`, com registros de recebimento persistidos e, conforme os modelos reais, as colunas:

- ID;
- operação financeira (`financialTransaction`);
- data do recebimento (`creditDate`);
- valor recebido (`amountCredit`).

O texto da operação financeira pode ser truncado visualmente em uma linha, preservando o valor integral no dado armazenado e oferecendo forma acessível de consultar seu conteúdo completo.

### 4.2 Registro de recebimento

O formulário para adicionar um recebimento informa:

- `financialTransaction`: campo obrigatório, com busca quando houver recurso compatível; relação descrita como `ForeignKey` para `Parameters`, com `on_delete=models.CASCADE` e `related_name="financialtransaction"`;
- `creditDate`: data obrigatória, com calendário;
- `amountCredit`: decimal opcional, até 14 dígitos e 2 casas;
- `fileCredit`: anexos obrigatórios, múltiplos, com extensões `.doc`, `.docx`, `.pdf`, `.odt`, `.txt` e `.rtf`, e caminho sugerido `financial/accountsPayable/`;
- botão **Adicionar**;
- atualização da tabela sem recarregar a página, se compatível com a arquitetura existente.

Confirme os modelos e as relações reais. Não presuma que `Parameters` seja o modelo correto nem que a operação financeira de um recebimento tenha o mesmo significado que `financialOperations` da conta principal.

A especificação sugere diminuir o saldo pelo valor recebido. Um recebimento deve ser registrado como uma ocorrência persistente, não apenas aplicado a um campo agregado, quando isso for compatível com o domínio. Inspecione se já existe um modelo de pagamentos/recebimentos. Se for necessário criar uma estrutura para vários recebimentos por conta, apresente-a no plano e aguarde aprovação quando representar nova modelagem.

Toda gravação deve:

- validar autenticação, autorização, vínculo com a conta, data, valor e arquivos no servidor;
- revalidar a elegibilidade da conta no momento da operação;
- preservar o histórico de recebimentos;
- atualizar saldo e status consistentemente;
- impedir duplicidades por reenvio ou concorrência conforme a estratégia aprovada.

A regra de saldo fornecida é:

$$
\text{balance}_{novo} = \text{balance}_{anterior} - \text{amountCredit}
$$

Confirme essa regra para recebimentos sucessivos, pagamentos parciais, valores excedentes, zero ou nulos. Não confie no `balance` enviado pelo navegador. Se o saldo for derivado, considere calculá-lo como total devido menos a soma dos recebimentos válidos e não estornados, desde que essa regra seja aprovada e compatível com os modelos existentes.

## 5. Aba “Auditoria”

Os campos e comportamentos inicialmente solicitados são:

- `is_active`: booleano com padrão `True`;
- `status`: obrigatório, com até 20 caracteres e estado inicial solicitado `pending`;
- `errorStatus`: texto opcional;
- `created_by`: usuário criador, definido pelo servidor e imutável;
- `updated_by`: usuário da última edição ou ação, definido pelo servidor;
- `created_at`: data e hora automáticas na criação;
- `updated_at`: data e hora automáticas nas alterações.

Os valores internos e rótulos de status informados são:

| Valor interno informado | Rótulo |
|---|---|
| `pending` | Pendente |
| `YetToBeWon` | A vencer |
| `expired` | Vencido |
| `paid` | Recebido |
| `partial` | Parcial |

Confirme a nomenclatura, a capitalização e os valores internos existentes. `YetToBeWon` pode ser inconsistente com os demais valores e com o significado de “A vencer”. Não altere estados históricos nem introduza escolhas incompatíveis sem decisão aprovada. Prefira choices, enums ou constantes existentes em vez de texto livre.

O cliente não pode escolher o status inicial ou modificar diretamente status, auditoria, saldo ou valores calculados. Obtenha o usuário de auditoria a partir da requisição autenticada no servidor. Não aceite valores enviados pelo navegador.

## 6. Unicidade solicitada

Foi informada a unicidade composta de:

- condomínio;
- entidade pagadora;
- título;
- data recebida;
- vencimento;
- competência.

Antes de implementá-la:

1. Confirme que essa combinação corresponde a uma regra de domínio desejada.
2. Avalie se ela impediria obrigações legítimas com mesmo título e período.
3. Inspecione migrations, constraints e dados existentes.
4. Verifique valores nulos e o comportamento da unicidade no PostgreSQL.
5. Confirme se `receivedDate` realmente deve participar da chave.
6. Se aprovada, implemente uma única definição de unicidade, compatível com a versão de Django encontrada.
7. Não combine mecanismos redundantes para expressar a mesma regra.
8. Não remova, consolide ou altere registros duplicados automaticamente.

Se houver dados conflitantes com a constraint, interrompa sua inclusão e solicite uma estratégia segura antes de prosseguir.

## 7. Regras de domínio informadas

### 7.1 Criação e status inicial

O servidor deve definir o status inicial. As regras recebidas são conflitantes:

- a tabela de transições indica que um novo lançamento passa para **“A vencer”**;
- uma regra diz que `dueDate` menor ou igual à data atual resulta em **“A vencer”**, e uma data posterior resulta em **“Vencido”**;
- outra regra diz que `dueDate >= hoje` deve resultar em **“Vencido”**;
- os critérios de aceite também indicam status inicial “A vencer”.

As condições parecem invertidas em relação à interpretação habitual. **Não escolha silenciosamente uma regra.** Confirme se existe comportamento já implementado e aprovado. Caso contrário, solicite decisão sobre:

- status inicial;
- condição temporal para “A vencer” e “Vencido”;
- tratamento do vencimento na data atual;
- data e fuso horário usados na comparação;
- valores internos de status a persistir.

Não deixe o cliente definir o estado inicial.

### 7.2 Edição e exclusão

Os requisitos informados são incompatíveis:

- o objetivo solicita CRUD completo;
- a tabela de transições proíbe editar e excluir registros em determinados estados;
- os requisitos gerais do formulário dizem “não permitir edição dos registros, apenas exclusão”;
- os critérios de aceite não definem uma política completa e consistente por status.

Inspecione o módulo e as regras aprovadas existentes. Se não houver evidência que resolva o conflito, pergunte explicitamente:

- quais estados permitem edição;
- quais estados permitem exclusão;
- se uma conta com recebimentos associados pode ser editada ou excluída;
- se `is_active=False` altera as permissões de edição, exclusão ou recebimento.

Não habilite nem bloqueie operações por suposição. Revalide as restrições aprovadas no servidor no momento da gravação ou exclusão.

### 7.3 Ação “Atualizar Contas a Receber”

A ação deve reavaliar os registros selecionados no servidor e atualizar status conforme regras aprovadas. Os requisitos atuais apresentam condições contraditórias ou malformadas:

- critérios de aceite: ação aceita apenas registros “A vencer”;
- uma regra diz que a data de vencimento maior ou igual a hoje produz “Vencido”;
- uma regra de contagem relaciona recebimentos e saldo zero para definir “Recebido”, mas a condição descrita para a quantidade parece invertida;
- outra regra associa saldo diferente de zero a “Parcial”, sem esclarecer se há recebimentos parciais ou nenhum recebimento;
- não há regra explícita de precedência entre vencimento e recebimentos.

Antes de implementar, defina:

1. Estados elegíveis para a ação.
2. Condição temporal que determina “Vencido”.
3. Como somar recebimentos válidos e não estornados.
4. Quando o saldo deve resultar em “Recebido”.
5. Quando o estado deve ser “Parcial”.
6. Como tratar conta sem recebimentos, cobrança inativa, saldo nulo, negativo ou recebimentos excedentes.
7. Qual regra prevalece quando a data de vencimento e os recebimentos apontarem para estados diferentes.

Não use o pseudocódigo informado como regra de domínio. Reutilize modelos e serviços existentes quando aplicável.

A ação deve apresentar quantidade processada e identificar rejeições por ID e motivo. Não declare como atualizado um registro cuja operação falhou.

### 7.4 Ação “Efetuar Recebimento”

A ação deve aceitar, conforme o critério inicial, contas em **“A vencer”** ou **“Vencido”**. A elegibilidade precisa ser revalidada no servidor.

O fluxo informado pede um formulário modal por conta selecionada, com:

- operação financeira;
- data do recebimento;
- valor recebido;
- anexos;
- botão **Adicionar**.

O modal é somente interface. A gravação, a autorização, o vínculo, o saldo e as transições devem ser validados e executados no servidor.

Antes da implementação, esclareça:

- se recebimentos são cumulativos e qual é a fórmula definitiva do saldo;
- se o valor recebido pode ser zero, nulo ou maior que o saldo;
- como definir “Recebido” e “Parcial” considerando todos os recebimentos;
- como tratar recebimentos repetidos, estornos e reenvios;
- se contas inativas podem receber pagamentos;
- se cada recebimento exige pelo menos um arquivo;
- como a operação financeira escolhida se associa ao recebimento;
- como evitar inconsistência sob solicitações concorrentes.

Não marque uma conta como recebida com base apenas em uma submissão isolada se houver recebimentos anteriores que precisem ser considerados.

## 8. Anexos e armazenamento

Os campos `file` e `fileCredit` são descritos como capazes de aceitar múltiplos arquivos. Inspecione os modelos, o armazenamento e os padrões atuais antes de escolher a implementação.

- Não considere o atributo HTML `multiple` suficiente se o modelo aceitar apenas um arquivo.
- Se a arquitetura exigir modelos de anexos relacionados à conta ou ao recebimento, apresente essa estrutura no plano e avalie seu impacto em dados e migrations.
- Confirme o diretório de armazenamento. O caminho informado contém `accountsPayable`, embora o módulo solicitado seja `accountsReceivable`; não o corrija nem reutilize sem verificar a convenção aprovada.
- Valide extensão, tamanho e conteúdo no servidor, conforme limites e bibliotecas existentes.
- Não invente limites de tamanho se o projeto não os definir; proponha um limite e solicite aprovação.
- Não confie em nomes de arquivo, extensão ou `Content-Type` enviados pelo cliente.
- Evite exposição de caminhos internos e conteúdo de arquivos em erros ou logs.
- Trate substituição e remoção de arquivos considerando que uma transação de banco não desfaz automaticamente gravações no armazenamento.
- Preserve os arquivos já existentes; não os apague automaticamente sem regra aprovada.

## 9. Ações em lote, erros e auditoria

A especificação pede registrar erros em `errorStatus`, apresentar IDs e motivos e utilizar transações quando necessário. Defina no plano se a ação em lote:

- cancela a operação inteira se qualquer item for inválido; ou
- processa os itens válidos e rejeita individualmente os inválidos.

Documente fronteiras transacionais, persistência de `errorStatus` e mensagens. Não grave erros dentro de uma transação que será revertida e depois informe que foram persistidos.

Auditoria:

- `created_by` representa o usuário criador original e permanece imutável;
- `updated_by` registra o usuário da última edição ou ação, conforme os padrões confirmados;
- obtenha ambos somente da requisição autenticada no servidor;
- não use um usuário fixo ou exemplo como valor padrão;
- não use `on_delete=models.CASCADE` em relações de usuário sem avaliar o risco de apagar dados financeiros;
- defina se ações de status e recebimentos atualizam `updated_by` e `updated_at`.

## 10. Decisões bloqueantes

Não resolva silenciosamente estas inconsistências. Se o código ou uma regra de domínio aprovada não as resolver, conclua a inspeção e o plano, formule perguntas objetivas e aguarde respostas antes de implementar o comportamento conflitante.

1. **Datas:** confirmar a semântica de `receivedDate`, `dueDate` e `creditDate`, inclusive os valores iniciais.
2. **Competência:** confirmar formato, armazenamento canônico, apresentação e validação.
3. **Status inicial e vencimento:** resolver as condições contraditórias de “A vencer” e “Vencido”.
4. **Fórmula do total:** confirmar se o desconto deve reduzir o total ou se a soma informada é realmente a regra do domínio.
5. **Saldo e recebimentos:** definir fórmula, recebimentos cumulativos, pagamentos excedentes, valores nulos e zero.
6. **Status de pagamento:** definir critérios inequívocos para “Recebido” e “Parcial”, incluindo precedência com vencimento.
7. **Edição e exclusão:** definir operações permitidas por status e na presença de recebimentos associados.
8. **Unicidade:** confirmar a chave composta e avaliar duplicidades e nulos existentes.
9. **`cashAccount`:** esclarecer se é texto ou relação com cadastro de contas caixa.
10. **Anexos:** confirmar estrutura de múltiplos arquivos, obrigatoriedade, diretório correto e limites de tamanho.
11. **Modelagem de recebimentos:** confirmar se já existe uma entidade para vários recebimentos e se será necessária uma nova relação.
12. **Relações e `related_name`:** confirmar modelos e nomes de `condominium`, `entity`, `financialtransaction`, `chartofaccount`, `Parameters` e usuários; não adotar `related_name` sugerido sem verificar convenções e colisões.
13. **Ação em lote:** decidir entre atomicidade integral e processamento parcial.
14. **`errorStatus`:** definir se guarda o último erro persistente ou se falhas são apenas comunicadas e registradas em logs seguros.
15. **`is_active`:** definir se contas inativas podem ser editadas, excluídas, atualizadas em lote ou receber valores.
16. **SMTP e integrações:** não adicionar, duplicar ou alterar configurações SMTP, provedores ou integrações de e-mail.

## 11. Etapa 1 — Inspeção

Antes de editar arquivos:

1. Confirme a raiz do repositório, as configurações Django, as versões relevantes e o caminho real do app `financial`.
2. Verifique se `accountsReceivable` ou modelo equivalente já existe. Não crie um cadastro duplicado.
3. Localize e examine:
   - modelos e migrations de contas a receber;
   - modelos reais de condomínio, entidade pagadora, operação financeira, plano de contas, conta caixa e usuário;
   - relações, `on_delete`, `related_name`, choices, constraints e índices;
   - modelos ou relações existentes para recebimentos, anexos e documentos;
   - `ModelForm`, `ModelAdmin`, services, repositories, selectors e validators;
   - views, URLs, templates, JavaScript, modais e fluxos sem recarregamento;
   - abas, widgets, busca de relacionamentos e configuração do Jazzmin;
   - campos de auditoria e práticas de status;
   - cálculos de valores, saldo, datas e competências em módulos semelhantes;
   - regras de edição, exclusão, pagamentos, relatórios e contabilização que possam ser afetadas;
   - testes pertinentes e configuração de testes.
4. Confirme se o fluxo é exclusivamente pelo Django Admin/Jazzmin ou se existem páginas próprias que devem ser reutilizadas.
5. Inspecione, sem alterar dados:
   - estados existentes;
   - valores nulos;
   - duplicidades relevantes para a unicidade proposta;
   - recebimentos e anexos existentes;
   - relações e dados que possam ser afetados por migrations.
6. Confirme a política de armazenamento e a validação de arquivos adotadas no projeto.
7. Registre os comandos de diagnóstico executados e seus resultados reais.
8. Não modifique arquivos, não altere dados e não aplique migrations durante esta etapa.

Apresente um diagnóstico conciso contendo:

- raiz, app e arquivos relevantes;
- estado atual de `accountsReceivable`;
- modelos e relações confirmados;
- padrões de auditoria, status, valores e recebimentos;
- estrutura real de anexos e armazenamento;
- representação de datas e competência;
- dados ou constraints potencialmente afetados;
- divergências e decisões de domínio pendentes.

## 12. Etapa 2 — Plano

Com base na inspeção, apresente um plano antes de implementar. Inclua:

1. Arquivos a criar ou modificar e a justificativa.
2. Modelos, classes e nomes de campos confirmados.
3. Relações reais de condomínio, entidade pagadora, operações financeiras, plano de contas, conta caixa, usuários, recebimentos e anexos.
4. Semântica de `receivedDate`, `dueDate`, `creditDate` e `scope`.
5. Fórmulas aprovadas para desconto, multa, juros, encargos, total e saldo.
6. Precisão, limites e arredondamento de valores.
7. Modelagem de múltiplos recebimentos e anexos.
8. Status inicial, estados internos e transições autorizadas.
9. Regras de edição e exclusão por estado.
10. Estratégia das ações **“Atualizar Contas a Receber”** e **“Efetuar Recebimento”**.
11. Política para lotes, transações, concorrência, idempotência, mensagens e `errorStatus`.
12. Regra única de unicidade e resultado da avaliação dos dados existentes.
13. Configuração de formulários, abas, widgets, máscaras, placeholders, `help_text` e mensagens.
14. Necessidade ou não de Service Layer, views, URLs, templates, endpoints e JavaScript, com justificativa baseada no código.
15. Migrations necessárias e estratégia de preservação dos dados.
16. Testes a adicionar ou atualizar.
17. Lista explícita das decisões pendentes.
18. Confirmação de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo permanecerão inalterados.

**Não avance para a implementação enquanto houver uma decisão essencial de domínio sem resposta ou dados incompatíveis com uma migration ou constraint proposta.**

## 13. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes, implemente somente o escopo aprovado.

### 13.1 Modelo e persistência

- Preserve nomes, relações e convenções existentes sempre que possível.
- Use os modelos reais identificados na inspeção.
- Escolha nomes técnicos válidos para campos percentuais, mantendo rótulos funcionais claros.
- Não crie modelos duplicados de operação financeira, conta caixa, usuário, recebimento ou anexos.
- Implemente a estrutura de múltiplos recebimentos ou anexos somente conforme plano aprovado.
- Garanta tipos, nulabilidade e limites aprovados.
- Defina a regra de unicidade aprovada com uma única constraint compatível com a versão de Django encontrada.
- Não remova, consolide nem sobrescreva dados automaticamente.
- Crie índices somente quando forem justificados por constraints ou consultas reais.
- Avalie o impacto de políticas `on_delete`; não use cascatas destrutivas automaticamente em dados financeiros.

### 13.2 Regras de domínio e Service Layer

Inspecione a arquitetura antes de criar serviços. Se o projeto utilizar Service Layer para operações equivalentes, centralize as regras aprovadas, incluindo:

- criação com status inicial aprovado;
- validação de relações, datas e competência;
- cálculo dos componentes financeiros, total e saldo;
- regras de edição e exclusão por estado;
- ação **“Atualizar Contas a Receber”**;
- registro de recebimentos e atualização de saldo;
- transições entre “Pendente”, “A vencer”, “Vencido”, “Recebido” e “Parcial”;
- atribuição de auditoria;
- tratamento de anexos;
- transações, concorrência, idempotência e erros.

Crie ou adapte serviços apenas se isso seguir a arquitetura existente e mantiver as regras fora do Admin e de formulários. Mantenha a implementação proporcional ao domínio; não adicione algoritmos, estruturas de dados, Design Patterns ou abstrações sem necessidade demonstrável.

### 13.3 Formulários e Admin/Jazzmin

- Reutilize o fluxo administrativo existente.
- Configure as abas **Principal**, **Recebimento** e **Auditoria** somente se o mecanismo disponível for compatível e utilizado pelo projeto.
- Use seletores com busca somente quando houver suporte compatível já instalado.
- Use widgets de calendário para datas e seletor de mês/ano para competência se compatível.
- Aplique máscaras monetárias apenas como conveniência visual.
- Configure labels, placeholders, `help_text` e erros claros em português.
- Apresente saldo, status, valores calculados e auditoria como gerenciados pelo servidor.
- Proteja esses campos contra alterações enviadas pelo cliente.
- Preserve os dados submetidos quando ocorrer erro de validação.
- Não crie views, URLs, templates ou JavaScript se o fluxo atual atender ao requisito.
- Se filtragem dinâmica, modal ou atualização sem recarregamento exigir JavaScript ou endpoint, justifique no plano, siga os padrões existentes e valide a operação integralmente no servidor.

### 13.4 Recebimentos, saldos e ações administrativas

- Revalide estado, permissões, relações, valores e saldo no servidor a cada operação.
- Registre recebimentos como ocorrências persistentes quando essa for a modelagem aprovada.
- Recalcule o saldo segundo a regra aprovada; não aceite saldo enviado pelo navegador.
- Considere pagamentos prévios e recebimentos simultâneos.
- Defina o comportamento para valor recebido zero, nulo, excedente, repetido ou estornado, conforme as decisões do domínio.
- Impeça que uma repetição de requisição crie recebimentos duplicados segundo a estratégia aprovada.
- Apresente IDs e motivos de rejeição nas ações em lote.
- Não declare sucesso para registros cuja operação falhou.

### 13.5 Anexos

- Use a estratégia de armazenamento confirmada no repositório.
- Valide arquivos no servidor; não confie apenas em extensão ou tipo declarado pelo cliente.
- Associe cada arquivo à conta ou ao recebimento correto.
- Use transações e tratamento compensatório conforme apropriado, lembrando que uma transação de banco não reverte automaticamente uma gravação em armazenamento.
- Preserve arquivos e dados existentes.
- Não exponha caminhos internos, conteúdo de documentos, segredos ou dados pessoais desnecessários em erros e logs.

### 13.6 Segurança, auditoria e processamento assíncrono

- Obtenha o usuário de auditoria exclusivamente da requisição autenticada no servidor.
- Preserve `created_by` e atualize `updated_by` segundo a regra aprovada.
- Não confie em status, saldo, valores calculados ou auditoria enviados pelo cliente.
- Use transações quando operações relacionadas precisarem ser atômicas.
- Mantenha as operações síncronas na primeira versão, salvo necessidade aprovada.
- Não adicione Celery, RabbitMQ, RQ, Flower, SMTP ou integrações externas sem requisito aprovado.
- Não implemente shell, validação de caminhos ou processos assíncronos “por precaução”.

### 13.7 Migrations

Crie migrations somente se o estado real do modelo exigir. Quando necessárias, elas deverão:

- ter nome descritivo e ser reversíveis quando tecnicamente possível;
- preservar os dados existentes;
- avaliar nulos, duplicidades, relações e arquivos antes de adicionar constraints;
- evitar operações destrutivas ou conversões silenciosas;
- ser compatíveis com a versão de Django, PostgreSQL e o fluxo Docker encontrados;
- seguir as convenções do repositório;
- não ser aplicadas em produção.

## 14. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme o padrão do projeto. Cubra, quando aplicável:

- criação, consulta, edição e exclusão segundo as regras aprovadas;
- obrigatoriedade e limites dos campos;
- datas e competência, incluindo normalização;
- validação de percentuais, valores, precisão, escala e arredondamento;
- cálculo dos componentes financeiros e do total;
- sinal e tratamento do desconto segundo a regra aprovada;
- cálculo do saldo e recebimentos sucessivos;
- recebimentos parciais, integrais, excedentes, zero, nulos, repetidos e estornados, conforme aplicável;
- transições de status válidas e rejeição de transições inválidas;
- elegibilidade da ação **“Atualizar Contas a Receber”**;
- edição e exclusão conforme os estados aprovados;
- imutabilidade de `created_by` e atribuição de `updated_by`;
- proteção de status, saldo, cálculos e auditoria contra requisições manipuladas;
- associação correta entre conta, recebimentos e arquivos;
- formatos e rejeições de anexos;
- operação em lote e mensagens por registro;
- formulários, abas, widgets, máscaras, modais e tabelas responsivas;
- consistência de transações, concorrência e idempotência, na medida suportada pelo ambiente;
- migrations, constraints e preservação dos dados.

Execute e informe **somente resultados reais**:

1. Testes específicos de `accountsReceivable` e, quando viável, testes pertinentes do app `financial`.
2. `python manage.py check`.
3. `python manage.py makemigrations --check`.
4. Inspeção das migrations geradas e do plano de aplicação, se houver.
5. Revisão do diff para confirmar que as alterações ficaram restritas ao escopo aprovado.
6. Verificação de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.

Não declare um teste ou comando como aprovado se não tiver sido executado. Se algo não puder ser executado, informe o motivo e o comando apropriado para validação posterior. Diferencie falhas preexistentes das introduzidas pela alteração. Não aplique migrations em produção.

## 15. Sugestões de melhoria a avaliar no plano

Apresente como recomendações, sem incorporá-las automaticamente:

- Modelar cada recebimento como registro financeiro persistente associado à conta, preservando o histórico de recebimentos parciais.
- Calcular saldo a partir do total da obrigação e dos recebimentos válidos, em vez de confiar em um valor alterável no formulário.
- Definir com precisão os estados e seus valores internos, especialmente “Pendente”, “A vencer”, “Vencido”, “Recebido” e “Parcial”.
- Confirmar a semântica de `receivedDate`, pois pode ser confundida com data de criação da obrigação ou data de recebimento efetivo.
- Rever a fórmula do total, pois somar o desconto aumenta o valor devido.
- Confirmar se a unicidade composta impede obrigações legítimas repetidas.
- Tratar os anexos por meio de uma relação própria quando houver múltiplos arquivos por conta ou recebimento.
- Evitar exclusões em cascata que apaguem histórico financeiro.
- Manter CRUD e ações síncronos até que volume ou requisito comprovado justifique processamento assíncrono.

## 16. Critérios de aceite

- O módulo implementado é `financial.accountsReceivable`, confirmado no repositório.
- O CRUD e as restrições de edição/exclusão seguem as decisões aprovadas.
- Relações, datas, competência, arquivos e valores são validados no servidor.
- Os cálculos financeiros usam aritmética decimal e as fórmulas aprovadas.
- Anexos múltiplos são persistidos de forma consistente e validados no backend.
- Recebimentos são registrados segundo a estrutura aprovada e refletem saldo e status corretamente.
- O saldo e os campos calculados não podem ser alterados pelo cliente.
- A ação **“Atualizar Contas a Receber”** revalida elegibilidade e status no servidor.
- A ação **“Efetuar Recebimento”** aceita somente estados elegíveis e mantém recebimentos, saldo e status consistentes.
- `created_by` permanece imutável e `updated_by` é atribuído pelo servidor.
- A regra de unicidade, se aprovada, é definida uma única vez e compatível com os dados existentes.
- As ações em lote seguem a política aprovada e apresentam resultados claros por registro.
- Admin/Jazzmin, abas, widgets, máscaras e mensagens funcionam conforme os recursos disponíveis e os padrões confirmados.
- `python manage.py check` não apresenta erros atribuíveis à alteração, quando executado.
- Migrations, quando necessárias, preservam os dados e são compatíveis com o ambiente suportado.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- Autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.

## 17. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações realizadas.
3. Relação dos arquivos criados ou modificados e a justificativa.
4. Models, forms, Admin, serviços, views, templates, JavaScript e estruturas de anexos efetivamente alterados.
5. Migrations criadas, se houver, e estratégia de preservação dos dados.
6. Decisões tomadas sobre datas, competência, fórmula do total, saldo, recebimentos, status, anexos, unicidade, edição, exclusão e processamento em lote.
7. Testes e comandos executados, com resultados reais.
8. Pendências, riscos e comandos que ainda precisam ser executados.
9. Confirmação explícita de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.