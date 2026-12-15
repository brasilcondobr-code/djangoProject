# Prompt técnico de implementação — “04. Cobranças” (`collection`)

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e Docker. Analise e implemente a evolução do módulo **“04. Cobranças” (`collection`)**, do app **`financial`**, no projeto **BrasilCondo**, respeitando a arquitetura, as convenções e os comportamentos confirmados no repositório.

**O código atual e as regras de domínio já aprovadas são a fonte de verdade. Inspecione o projeto antes de propor ou alterar arquivos.** Não presuma caminhos, modelos, relacionamentos, serviços, interfaces, permissões ou comportamentos que não tenham sido confirmados.

O trabalho deve seguir quatro etapas controladas: **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar e aguarde aprovação quando houver decisões essenciais de domínio pendentes.

## 1. Objetivo e escopo

Implementar o módulo de cobranças, incluindo:

- criação, consulta, edição e exclusão conforme as regras de status aprovadas;
- associação de lançamentos à cobrança;
- registro de créditos e pagamentos conforme os modelos existentes ou uma estrutura aprovada;
- cálculo e atualização de valores, saldo e status;
- auditoria de criação e atualização;
- ações administrativas **Atualizar Cobrança** e **Pagamento**;
- formulários e interface compatíveis com o fluxo existente do projeto;
- validações no servidor, persistência consistente e testes.

As regras de domínio devem ser aplicadas no backend. O Django Admin, formulários, JavaScript, widgets, modais e validações no navegador podem melhorar a experiência, mas não substituem validações de domínio no servidor.

O requisito de “vários objetos por registro principal” deve ser confirmado no código e no domínio. Não crie modelos filhos, relações muitos-para-muitos, formsets, endpoints ou tabelas intermediárias por inferência.

## 2. Contexto técnico inicial

As informações fornecidas indicam:

- Projeto: **BrasilCondo**.
- App: **`financial`**.
- Módulo: **`collection`**, apresentado como **“04. Cobranças”**.
- Interface administrativa possivelmente baseada em Django Admin/Jazzmin.
- Tecnologias possíveis: Python, Django, PostgreSQL, Docker, Celery, RabbitMQ e Flower.
- O projeto pode usar DDD, Service Layer, Clean Architecture, formulários, serviços, seletores, validadores e testes organizados por domínio.

Confirme no repositório os caminhos, versões, dependências, arquitetura, modelos, configurações e fluxo administrativo. Não introduza Celery, RabbitMQ, RQ, Flower, tarefas assíncronas, providers externos ou infraestrutura apenas porque aparecem na lista de tecnologias.

As ações de CRUD, atualização de cobrança e registro de pagamento devem permanecer síncronas, salvo requisito aprovado que demonstre a necessidade de processamento assíncrono.

## 3. Campos e interface solicitados

Os nomes abaixo são os nomes informados inicialmente. Confirme no código os nomes reais, tipos, relações, nulabilidade, opções e convenções antes de criar ou modificar campos.

### 3.1 Aba “Principal”

#### `condominiumUnit` — Condomínio/Unidade

- Relação obrigatória com o modelo apropriado de condomínio/unidade.
- Foi sugerido `ForeignKey` para `CondominiumUnit`, com `on_delete=models.CASCADE` e `related_name="residents"`.
- Confirme a classe real, o app, a política de exclusão e se o `related_name` é adequado e livre de conflitos.
- Use select com busca somente se houver recurso compatível já disponível no projeto.

Não imponha `related_name="residents"` nem `on_delete=models.CASCADE` sem verificar os modelos, as convenções e os efeitos sobre os dados relacionados.

#### `billingDate` — Data da cobrança

- Data obrigatória.
- Widget de data/calendário.
- Na inclusão, o requisito solicita a data atual.
- A atribuição deve ocorrer no servidor, usando os utilitários e o fuso horário configurados no projeto, sem confiar no valor enviado pelo navegador.

Confirme se `billingDate` representa data de criação, data de emissão ou outro evento de negócio, e se deve ser editável após a criação.

#### `scope` — Competência

- Competência representada por mês e ano, com apresentação semelhante a `11/2026`.
- Widget mensal, como `input_type="month"`, caso seja compatível com o formulário e a versão do projeto.
- Na inclusão, o requisito solicita mês e ano atuais.
- Validar e normalizar no servidor.

Confirme o formato enviado pelo navegador, o tipo atualmente usado pelo domínio e a representação canônica. Considere uma data normalizada para o primeiro dia do mês, ou a estrutura adotada pelo projeto, sem armazenar nomes de meses localizados como dado principal, salvo se esse for o padrão existente.

#### `originalValue` — Valor original

- Decimal opcional.
- Tipo sugerido: `DecimalField(max_digits=14, decimal_places=2)`.
- Campo visual de texto com máscara monetária sem símbolo de moeda.
- A máscara é somente conveniência de entrada; conversão, precisão, escala e validação devem ocorrer no servidor.

#### Percentuais e valores calculados

Os seguintes campos foram solicitados como decimais opcionais:

| Campo | Rótulo | Tipo informado |
|---|---|---|
| `%discount` | % Desconto | `DecimalField(max_digits=4, decimal_places=2)` |
| `discountAmount` | Valor do desconto | `DecimalField(max_digits=14, decimal_places=2)` |
| `%penalty` | % Multa | `DecimalField(max_digits=4, decimal_places=2)` |
| `fineAmount` | Valor da multa | `DecimalField(max_digits=14, decimal_places=2)` |
| `%fees` | % Juros/Mês | `DecimalField(max_digits=4, decimal_places=2)` |

O rótulo e o `help_text` devem deixar explícito que a taxa é mensal e se aplica após o vencimento. Use juros simples, proporcionais a um mês comercial de 30 dias, sem capitalização. Defina a apresentação como percentual mensal, sem alterar o nome técnico de campo existente sem necessidade comprovada.
| `interestAmount` | Valor dos juros | `DecimalField(max_digits=14, decimal_places=2)` |
| `%charges` | % Encargos | `DecimalField(max_digits=4, decimal_places=2)` |
| `chargesAmount` | Valor dos encargos | `DecimalField(max_digits=14, decimal_places=2)` |

Os nomes `%discount`, `%penalty`, `%fees` e `%charges` podem não ser nomes válidos ou apropriados para atributos Python e campos Django. Inspecione as convenções atuais e proponha nomes técnicos válidos, preservando rótulos claros na interface. Não renomeie campos existentes nem crie campos duplicados sem necessidade e aprovação.

Regras iniciais de cálculo informadas:

- `discountAmount = originalValue * (discount_percent / 100)`;
- `fineAmount = originalValue * (penalty_percent / 100)`;
- `interestAmount = originalValue * (fees_percent / 100)`;
- `chargesAmount = originalValue * (charges_percent / 100)`.

Os campos resultantes devem ser recalculados e validados no servidor. JavaScript pode atualizar os valores visualmente, mas não é a fonte de verdade. Confirme também se o usuário pode editar manualmente esses valores calculados e qual política deve prevalecer caso os dados recebidos difiram do cálculo.

Use aritmética decimal apropriada para valores financeiros. Evite cálculos com ponto flutuante binário.

#### `discountDeadline` — Data limite para desconto

- Data obrigatória.
- Widget de data/calendário.
- Validar no servidor.
- Confirmar a relação esperada entre essa data, `billingDate` e `dueDate`.

#### `dueDate` — Data de vencimento

- Data obrigatória.
- Widget de data/calendário.
- Validar no servidor.
- Definir com o domínio se o vencimento no dia atual é considerado a vencer ou vencido.

#### `totalAmount` — Valor total

- Decimal opcional, com `max_digits=14` e `decimal_places=2`.
- Widget visual de texto com máscara monetária sem símbolo.
- A fórmula informada é:

  `totalAmount = originalValue + discountAmount + fineAmount + interestAmount + chargesAmount`

Essa expressão entra em conflito com a semântica habitual de um desconto, que reduziria o total. **Não escolha silenciosamente entre somar ou subtrair o desconto.** Confirme a fórmula de domínio e a regra de arredondamento antes da implementação.

O total deve ser calculado e validado no servidor. JavaScript pode apresentar uma prévia.

#### `balance` — Saldo

- Decimal com `max_digits=14` e `decimal_places=2`.
- Campo somente leitura na inclusão e edição.
- Não aceitar do cliente valores que alterem o saldo persistido.
- Confirmar a fórmula inicial e a regra de atualização, especialmente após créditos ou pagamentos.

#### Composição: lançamentos associados

A aba **Composição** deve apresentar, quando confirmado o relacionamento no domínio, uma tabela responsiva com os lançamentos vinculados à cobrança. Os dados solicitados para exibição são:

- ID;
- Condomínio/Unidade;
- Data do lançamento;
- Competência;
- Título;
- Tipo de lançamento;
- Valor.

A interface deve manter a tabela legível em telas menores. Condomínio/Unidade e Título podem ser truncados visualmente em uma linha, preservando o conteúdo integral.

Foi solicitado o campo `newrelease`, descrito como uma `ForeignKey` para `Financial`, com `on_delete=models.CASCADE` e `related_name="newrelease"`, mas também se exige que **vários lançamentos sejam vinculados a uma cobrança**. Uma única `ForeignKey` no modelo de cobrança não representa, por si só, vários lançamentos por cobrança.

Inspecione o modelo real de lançamentos e relações existentes. Defina no plano a cardinalidade correta e o mecanismo de persistência, por exemplo, relação muitos-para-muitos ou entidade associativa, somente se essa estrutura for compatível com o domínio e aprovada. Confirme também se um lançamento pode ser associado a mais de uma cobrança e como validar a correspondência de condomínio/unidade.

#### 3.2 Aba “Crédito”

A interface deve apresentar uma tabela responsiva com os campos solicitados:

- ID;
- Operação Financeira;
- Data do crédito;
- Valor do crédito.

A coluna Operação Financeira pode ser truncada visualmente em uma linha, sem alterar o valor integral armazenado.

Foi solicitada uma área para inserir um crédito com:

- `financialTransaction`: relação obrigatória com o modelo real de operações financeiras;
- `creditDate`: data obrigatória;
- `amountCredit`: decimal opcional, com `max_digits=14` e `decimal_places=2`.

A relação foi descrita como `ForeignKey` para `Parameters`, com `on_delete=models.CASCADE` e `related_name="financialtransaction"`. Confirme a classe real, o app, a política de exclusão, o `related_name` e os modelos ou serviços existentes para registrar créditos.

Após validar e adicionar um crédito, a tabela deve ser atualizada sem recarregar a página, se isso for compatível com a arquitetura e o fluxo administrativo existentes. O endpoint, a view ou o mecanismo de atualização assíncrona devem ser criados somente se a inspeção demonstrar essa necessidade e o plano for aprovado. Toda operação deve revalidar autenticação, autorização, vínculo com a cobrança, valores e estado no servidor.

Não presuma que “Crédito” e “Pagamento” sejam a mesma entidade. Confirme como `amountCredit` se relaciona com os recebimentos descritos na ação **Pagamento** e se existe um modelo de pagamentos já utilizado pelo domínio.

#### 3.3 Aba “Auditoria”

- `is_active`: booleano, padrão `True`.
- `status`: texto obrigatório, com `max_length=20`, usando os valores informados:
  - `to_be_won`: “A vencer”;
  - `expired`: “Vencido”;
  - `paid`: “Pago”;
  - `partial`: “Parcial”.
- `errorStatus`: texto opcional para registrar erro ou motivo, conforme a política de domínio aprovada.
- `created_by`: usuário criador, preenchido no servidor e imutável.
- `updated_by`: usuário da última edição ou ação, preenchido no servidor.
- `created_at`: preenchido automaticamente na criação.
- `updated_at`: atualizado automaticamente.

Confirme o modelo de usuário, os nomes dos campos existentes e os padrões de auditoria do app. Não sobrescreva `created_by` durante uma edição ou ação.

`status`, campos de auditoria e `balance` não podem ser controlados por valores enviados pelo navegador. As transições devem ser feitas somente pelos fluxos autorizados no backend.

### 3.4 Unicidade informada

Foi solicitada unicidade equivalente a:

`condominiumUnit`, `billingDate`, `scope` e `dueDate`.

Antes de implementá-la:

- confirme que essa regra é desejada e compatível com o domínio;
- inspecione migrations, constraints e dados existentes;
- verifique se há registros duplicados ou valores nulos;
- confirme como a unicidade deve se comportar com dados nulos no PostgreSQL;
- use uma única definição de unicidade, compatível com a versão de Django encontrada;
- não combine mecanismos redundantes para expressar a mesma regra;
- não remova nem altere dados conflitantes automaticamente.

Se houver duplicidades, interrompa a criação da constraint até que uma estratégia de tratamento segura seja aprovada.

## 4. Regras de domínio informadas

### 4.1 Criação

A cobrança deve ser criada com status inicial controlado pelo servidor. Os requisitos fornecem duas regras conflitantes:

- uma regra diz definir **“A vencer”** se `dueDate` for igual ou anterior à data atual, e **“Vencido”** se for posterior;
- outra regra e os critérios de aceite dizem que uma nova cobrança recebe **“A vencer”**.

Essas regras também parecem inverter a interpretação temporal usual. **Não implemente um comportamento por inferência.** Na inspeção e no plano, determine se há regra de domínio já documentada no código. Caso contrário, solicite aprovação explícita para definir:

- qual deve ser o status inicial;
- se `dueDate` igual à data atual é “A vencer” ou “Vencido”;
- qual condição temporal caracteriza uma cobrança vencida.

O cliente não pode escolher o status inicial.

### 4.2 Edição e exclusão

As regras informadas dizem:

- somente cobranças em **“A vencer”** podem ser editadas;
- somente cobranças em **“A vencer”** podem ser excluídas;
- cobranças em **“Vencido”**, **“Pago”** ou **“Parcial”** não podem ser editadas nem excluídas.

Revalidar o status no servidor no momento de cada operação. Não confiar somente nos botões ocultos, campos desabilitados ou permissões visuais do Admin.

Há também uma instrução geral de formulário que diz “não permitir edição dos registros, apenas exclusão”, em conflito com o CRUD completo e com a regra específica que permite editar cobranças “A vencer”. Apresente a divergência. Adote a regra específica somente se ela estiver confirmada no domínio ou for aprovada pelo responsável; não habilite nem bloqueie a edição por suposição.

Confirme também se `is_active=False` altera elegibilidade para edição, exclusão, atualização de status ou pagamento.

### 4.3 Ação “Atualizar Cobrança”

A ação deve processar **somente as cobranças selecionadas** e revalidar cada registro no servidor no momento da operação. Para cada cobrança, validar relações, dados financeiros, status atual, vencimento, créditos/pagamentos associados e saldo. Não confiar na seleção visual, nos filtros ou em valores calculados enviados pelo navegador.

A solicitação contém condições contraditórias que precisam ser verificadas durante a inspeção e resolvidas no plano antes de implementar:

- Informa que `dueDate >= dataAtual` deve resultar em **“Vencido”**, embora essa condição inclua cobranças ainda no prazo. A recomendação é considerar vencida uma cobrança quando `dueDate < dataAtual`; definir explicitamente o estado quando `dueDate >= dataAtual`, inclusive no próprio dia do vencimento.
- A fórmula apresentada para `diasAtraso` subtrai `dueDate` de `dataAtual`, mas, para uma cobrança vencida, os dias de atraso devem ser calculados como a diferença positiva entre a data atual e a data de vencimento. Use a data local do projeto, obtida pelo mecanismo de fuso horário adotado, e não dependa de relógio ou valor enviado pelo cliente.
- A regra textual diz que um ou mais pagamentos com saldo zero resultam em **“Pago”**, mas o pseudocódigo associa **“Pago”** a `qtdReg == 0`. A regra de **“Parcial”** também precisa esclarecer se exige pagamentos existentes e saldo devedor positivo.
- Confirme se `balance` é o saldo da cobrança ou um campo de cada pagamento, como pagamentos são reconhecidos e qual status prevalece entre vencimento e pagamentos.

Como regra proposta para aprovação, considerar **“Pago”** quando houver pagamentos válidos e o saldo da cobrança for zero; **“Parcial”** quando houver pagamentos válidos e saldo positivo; e, sem pagamentos, classificar conforme a regra aprovada de vencimento. Defina ainda o tratamento de saldo negativo, excedente, nulo ou zero sem pagamentos. Não implemente essa proposta como regra confirmada sem evidência no domínio ou aprovação explícita.

#### Juros mensais e recálculo idempotente

O juro deve ser simples e proporcional ao número de dias de atraso, com mês comercial de 30 dias. Para o caso sem pagamentos parciais, a regra fornecida pode ser expressa como:

$$
\text{diasAtraso} = \max(0,\ \text{dataAtual} - \text{dueDate})
$$

$$
\text{juros} = \text{baseFixa} \times \frac{\text{percentualMensal}}{100} \times \frac{\text{diasAtraso}}{30}
$$

A base indicada na solicitação é `totalAmount`, mas é necessário esclarecer se esse campo representa uma base fixa anterior aos juros ou o total final recalculado. Não use como base um `totalAmount` mutável que já contenha juros anteriores: isso causaria acumulação ou juros sobre juros. Recalcule o valor de juros a partir de componentes-base persistidos e/ou de uma base estável aprovada, usando aritmética decimal e arredondamento monetário consistente.

Recalcule o total, sem somar repetidamente o resultado anterior:

$$
\text{totalAmount} =
\text{originalValue}
- \text{discountAmount}
+ \text{fineAmount}
+ \text{interestAmount}
+ \text{chargesAmount}
$$

Confirme no domínio a base e a regra contratual da multa; ela deve ser aplicada uma única vez, não novamente em cada execução da action.

Se houver pagamentos parciais, não aplique automaticamente a taxa ao valor original por todo o período. Defina se os juros incidem sobre o saldo devedor e como os créditos reduzem esse saldo a partir de suas respectivas datas. Quando aplicável, calcule por intervalos entre vencimento, pagamentos e data de atualização, considerando o saldo vigente em cada intervalo. Não altere a regra de pagamentos sem aprovação do domínio.

A execução repetida da action, sem mudança nos dados ou na data de referência, deve produzir os mesmos juros, total e status; não deve acumular juros nem multa. Se a operação falhar, não persista cálculos parciais como se a cobrança tivesse sido atualizada.

A ação administrativa deve validar cada cobrança no servidor e atualizar o status conforme as regras de domínio aprovadas. Os requisitos atuais incluem instruções contraditórias:

- o critério de aceite diz que a ação aceita somente cobranças **“A vencer”**;
- uma regra temporal descreve a mudança para “Vencido”, mas usa `dueDate >= hoje`, condição que pode estar invertida;
- as regras que relacionam pagamentos, `balance` e os estados “Pago” e “Parcial” são ambíguas e não definem claramente precedência;
- há uma expressão de consulta apresentada como pseudocódigo, sem identificar com precisão o modelo ou a relação de pagamentos.

Antes de implementar, esclareça e documente:

1. quais status são elegíveis para a ação;
2. qual condição temporal produz “Vencido”;
3. como identificar recebimentos confirmados e somar seus valores;
4. quando o status deve ser “Pago” ou “Parcial”;
5. qual regra prevalece quando a data de vencimento e os pagamentos apontarem para estados diferentes;
6. como tratar cobranças inativas, saldo nulo, saldo negativo ou recebimentos excedentes.

O processamento deve ocorrer no servidor, por um serviço compatível com a arquitetura encontrada. A ação deve apresentar quantos registros foram atualizados e identificar rejeições com ID e motivo, sem afirmar sucesso para registros não processados.

### 4.4 Ação “Pagamento”

A ação **Pagamento** deve ser disponibilizada somente após confirmar o modelo ou fluxo real de pagamentos e resolver as regras abaixo.

Requisitos informados:

- aceitar cobranças em **“A vencer”** ou **“Vencido”**;
- abrir um formulário modal para cada cobrança selecionada;
- coletar:
  - Operação Financeira (`financialTransaction`);
  - Data de recebimento (`dateReceived`);
  - Valor recebido (`amountReceived`);
- incluir um botão **Adicionar**;
- registrar o recebimento associado à cobrança;
- atualizar o saldo, o status e `errorStatus`;
- informar os resultados ao usuário.

A regra de saldo fornecida — `balance = (totalAmount = amountReceived)` — não define uma atribuição válida nem esclarece o cálculo. Confirme se a regra correta é, por exemplo, `balance = totalAmount - totalReceived`, usando a soma dos pagamentos registrados, e como distinguir pagamento integral, parcial ou excedente.

Não marque automaticamente uma cobrança como “Pago” ou “Parcial” com base em um único recebimento sem validar todos os pagamentos já registrados. Confirme também como tratar:

- valor recebido igual a zero;
- valor nulo;
- recebimento superior ao saldo;
- pagamentos repetidos;
- pagamentos concorrentes;
- reversões ou estornos;
- arredondamento e precisão decimal;
- cobrança inativa ou com status não elegível.

Use transações e proteção contra concorrência quando necessárias para evitar saldo ou status inconsistentes. Não permita que requisições repetidas criem recebimentos duplicados sem uma regra de idempotência ou proteção já adotada pelo projeto.

O modal é somente interface: toda validação, autorização e transição deve ser refeita no backend.

### 4.5 Auditoria e `errorStatus`

- `created_by` representa o usuário criador original e permanece imutável.
- `updated_by` registra o usuário autenticado que realizou a última edição ou ação, conforme os padrões existentes.
- Obtenha os usuários da requisição autenticada no servidor.
- Ignore valores de auditoria enviados pelo cliente.
- Limpe `errorStatus` depois de uma operação bem-sucedida somente se esse campo representar o último erro da cobrança e essa semântica for aprovada.
- Registre erros de negócio de forma segura e clara, conforme a decisão de produto e o padrão do projeto.
- Não grave dados sensíveis, tokens ou informações desnecessárias em mensagens ou logs.
- Não persista uma mensagem de falha dentro de uma transação que será revertida e depois afirme que ela foi gravada.

### 4.6 Processamento em lote e transações

Os requisitos pedem mensagens por registro, mas não definem se a ação deve ser parcialmente aplicada ou totalmente atômica.

Antes de implementar, defina com base no fluxo atual e no domínio se uma ação em lote deve:

- cancelar o lote inteiro se qualquer item for inválido; ou
- processar os registros elegíveis individualmente e informar os rejeitados com ID e motivo.

O plano deve esclarecer:

- fronteiras de transação;
- comportamento diante de uma falha parcial;
- persistência de `errorStatus`;
- mensagens exibidas no Admin;
- proteção contra atualizações concorrentes;
- idempotência das ações, quando aplicável.

Não use uma transação única revertida para o lote inteiro se a implementação também espera persistir erros por cobrança dentro dessa mesma transação.

## 5. Decisões bloqueantes

Não resolva silenciosamente estas divergências. Se o código ou uma regra de domínio já aprovada não as resolver, conclua a inspeção, apresente o plano e aguarde esclarecimento antes de implementar o comportamento conflitante.

1. **Status inicial e datas:** conflito entre o status inicial “A vencer” e a regra baseada em `dueDate`; além disso, as condições temporais parecem invertidas.
2. **Fórmula do total:** confirmar se o desconto é somado ou subtraído e como arredondar os valores.
3. **Saldo:** confirmar a fórmula inicial e a fórmula após receber pagamentos ou créditos.
4. **“Crédito” versus “Pagamento”:** identificar se são o mesmo conceito, operações diferentes ou modelos já existentes separados.
5. **Modelo de pagamentos:** localizar o modelo real que armazena `dateReceived`, `amountReceived` e `financialTransaction`, ou confirmar se será necessária uma nova entidade associativa.
6. **Composição de lançamentos:** resolver como vários lançamentos `newrelease` são associados a uma cobrança e se cada lançamento pode participar de múltiplas cobranças.
7. **Relacionamentos e `related_name`:** confirmar os modelos reais de condomínio/unidade, lançamentos, operação financeira e usuários. Não adotar `residents`, `newrelease` ou `financialtransaction` sem verificar convenções e colisões.
8. **Unicidade:** confirmar se a regra composta por condomínio/unidade, data de cobrança, competência e vencimento é desejada, e verificar duplicidades e nulos.
9. **Edição versus bloqueio geral:** confirmar se cobranças “A vencer” podem ser editadas, em conflito com a instrução geral de bloquear edição.
10. **Atualizar Cobrança:** definir estados elegíveis, regra de vencimento, precedência de pagamentos e critérios de “Pago” e “Parcial”.
11. **Ação em lote:** escolher entre atomicidade integral e processamento parcial.
12. **Créditos e pagamentos:** definir se ambos atualizam `balance` e status ou se “Crédito” é apenas uma associação contábil diferente de recebimento.
13. **Nulabilidade e limites financeiros:** confirmar a política para percentuais, valores nulos, valores negativos, percentuais máximos, recebimentos excedentes e campos calculados.
14. **`is_active`:** definir se cobranças inativas podem ser atualizadas, pagas, editadas ou excluídas.
15. **Interface dinâmica:** confirmar se adicionar crédito sem recarregar a página pode ser atendido pelas ferramentas existentes e quais permissões protegem a operação.

## 6. Etapa 1 — Inspeção

Antes de editar arquivos:

1. Confirme a raiz do projeto, a configuração Django, as versões relevantes e o caminho real do app `financial`.
2. Confirme se `collection` já existe e examine seus modelos, migrations e dados relacionados.
3. Localize e examine:
   - modelos de cobrança e de `newrelease`;
   - modelos de operações financeiras e pagamentos/créditos;
   - modelos de condomínio/unidade e usuário;
   - relações, `on_delete`, `related_name`, constraints e índices;
   - `ModelForm`, `ModelAdmin`, services, validators, selectors e repositories;
   - views, URLs, templates, JavaScript e mecanismos de modal ou atualização sem recarregar a página;
   - configurações de abas e widgets do Django Admin/Jazzmin;
   - padrões de auditoria, mensagens, ações em lote, transações, locking, idempotência e logging;
   - testes existentes e configuração de testes.
4. Confirme como o projeto representa valores monetários, percentuais, datas e competências mensais.
5. Inspecione migrations e, se houver acesso seguro ao banco de desenvolvimento, avalie nulos, dados duplicados, estados existentes e relações que possam ser afetadas. Não altere dados nem aplique migrations nesta etapa.
6. Confirme se há campos ou entidades equivalentes a `paymentsCollection`, créditos, recebimentos, saldo ou lançamentos associados.
7. Confirme se o fluxo é exclusivamente pelo Django Admin/Jazzmin ou se existem telas ou endpoints próprios que devem ser reutilizados.
8. Verifique os comandos de teste e validação realmente adotados no projeto. Registre os comandos e resultados reais, distinguindo problemas preexistentes de problemas introduzidos.
9. **Não modifique arquivos, não altere dados e não aplique migrations durante a inspeção.**

Apresente um diagnóstico conciso contendo:

- raiz, app e arquivos relevantes;
- estado atual do módulo `collection`;
- modelos e relações confirmados;
- padrões de status, auditoria, valores, Admin e Service Layer;
- situação dos modelos `newrelease`, créditos e pagamentos;
- riscos de unicidade, nulabilidade, concorrência e compatibilidade;
- divergências que dependem de decisão de domínio.

## 7. Etapa 2 — Plano

Com base na inspeção, apresente um plano breve antes da implementação, incluindo:

1. Arquivos a criar ou modificar e justificativa.
2. Modelo e campos confirmados, incluindo nomes técnicos válidos para percentuais.
3. Relações reais de condomínio/unidade, lançamentos, operações financeiras, pagamentos e usuários.
4. Estratégia de associação de múltiplos lançamentos à cobrança.
5. Estratégia para armazenamento e apresentação de créditos e pagamentos.
6. Fórmulas aprovadas para desconto, total, saldo e recebimentos.
7. Regras aprovadas para status inicial, vencimento, pagamento integral e parcial.
8. Regras de edição e exclusão por status e por `is_active`.
9. Política das ações em lote, transações, erros e mensagens por registro.
10. Estratégia de concorrência e idempotência para pagamentos e atualização de saldo.
11. Regra única de unicidade, incluindo avaliação de dados preexistentes.
12. Configuração planejada de formulários, abas, widgets, máscaras, modais, tabelas responsivas e JavaScript.
13. Necessidade ou não de Service Layer, views, URLs, templates e endpoints próprios, justificada pela arquitetura encontrada.
14. Migration necessária, se houver, e estratégia para preservar os dados.
15. Testes a adicionar ou atualizar.
16. Confirmação de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo permanecerão inalterados.
17. Lista explícita de decisões pendentes e bloqueios.

**Não avance para a implementação** enquanto houver decisão essencial sem resposta ou enquanto a solução proposta contrariar dados ou regras de domínio existentes.

## 8. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes, implemente somente o escopo aprovado.

### 8.1 Modelo e persistência

- Preserve nomes, relações e convenções existentes sempre que possível.
- Use os modelos reais identificados na inspeção.
- Não crie modelos duplicados para lançamentos, operações financeiras, créditos ou pagamentos.
- Não altere a cardinalidade de relações sem decisão aprovada.
- Use nomes válidos para atributos Python e campos Django, mantendo rótulos de interface em português.
- Configure tipos decimais compatíveis com os requisitos e com os limites financeiros definidos.
- Proteja no servidor status, valores calculados, saldo e auditoria contra alterações diretas do cliente.
- Defina uma única constraint de unicidade conforme a regra aprovada.
- Antes de adicionar constraints, avalie dados existentes, nulos e duplicidades.
- Não remova, consolide ou sobrescreva registros automaticamente.
- Crie índices apenas quando forem justificados pelas consultas, constraints ou padrões reais de acesso.

### 8.2 Service Layer

Inspecione a arquitetura antes de criar serviços. Se o projeto utilizar Service Layer para operações equivalentes, centralize nele as regras necessárias, incluindo:

- criação com status inicial aprovado;
- validação de relações e escopo;
- cálculo de descontos, multa, juros, encargos e total;
- cálculo e atualização de saldo;
- validação de edição e exclusão por status;
- ação de atualização da cobrança;
- registro de créditos e pagamentos;
- transições para “A vencer”, “Vencido”, “Pago” ou “Parcial”;
- atribuição de `created_by` e `updated_by`;
- transações, proteção contra concorrência e idempotência;
- tratamento de erros e resultados por cobrança.

Crie ou adapte serviços apenas se forem compatíveis com a arquitetura existente e necessários para manter as regras fora do Admin e dos formulários. Mantenha a implementação proporcional ao domínio; não introduza abstrações, Design Patterns, estruturas de dados ou algoritmos desnecessários.

Não implemente validação de caminhos ou arquivos, execução de shell, notificações ou integrações externas: não há requisito funcional confirmado para esses recursos.

### 8.3 Formulários e interface

Crie ou adapte formulários e Admin conforme o fluxo existente:

- Organize os campos nas abas **Principal**, **Composição**, **Crédito** e **Auditoria**, somente se o suporte instalado permitir esse uso.
- Use selects com busca para relações quando houver solução compatível já disponível.
- Use widgets de calendário para datas.
- Use widget de mês/ano para `scope`, se compatível.
- Aplique máscaras monetárias sem símbolo somente como conveniência de entrada.
- Configure labels, placeholders, `help_text` e erros claros em português.
- Use as convenções existentes de formulários e acessibilidade.
- Exiba `balance` como somente leitura e não aceite sua alteração por requisição manipulada.
- Proteja `status`, `created_by`, `updated_by`, `created_at` e `updated_at`.
- Aplique cálculos no servidor; JavaScript serve apenas para prévia visual.
- Não insira valores do usuário no HTML sem escaping adequado.
- Mantenha tabelas responsivas e o truncamento apenas visual.
- Preserve dados já preenchidos quando houver erro de validação.
- Revalide no backend todas as relações e os valores enviados pela interface.

A atualização de tabelas sem recarregar a página e o modal de pagamento só devem ser implementados se a inspeção confirmar que são compatíveis com o fluxo e que a proteção de autorização, CSRF e validação no servidor pode ser mantida. Não crie endpoints paralelos sem necessidade comprovada.

### 8.4 Ações administrativas

#### Action “Atualizar Cobrança”

Implemente a action conforme as regras de domínio aprovadas, validando cada cobrança selecionada no servidor e, preferencialmente, delegando os cálculos e transições à Service Layer já adotada pelo projeto. Para cada registro:

- valide elegibilidade, relações, vencimento, pagamentos/créditos e saldo;
- recalcule juros simples mensais e `totalAmount` a partir das bases aprovadas, sem acumular valores de execuções anteriores;
- defina o status segundo as regras aprovadas para vencimento, pagamento integral e parcial;
- limpe `errorStatus` após uma atualização bem-sucedida;
- em caso de falha, registre em `errorStatus` uma mensagem curta, segura e útil para o usuário, se essa persistência for compatível com a fronteira transacional. Não exponha SQL, stack trace, segredos ou detalhes internos; registre detalhes técnicos em log estruturado conforme o padrão do projeto;
- apresente uma mensagem de resultado informando a quantidade de **registros selecionados atualizados com sucesso**. Registros rejeitados ou com falha não devem ser contados como atualizados; quando possível, informe também seus IDs e motivos.

Defina no plano a política transacional da seleção: lote totalmente atômico ou processamento por cobrança, com sucesso parcial. Se falhas forem persistidas em `errorStatus`, não grave esse campo dentro de uma transação que será revertida. A mensagem final deve refletir os resultados efetivamente persistidos, não apenas a quantidade inicialmente selecionada.

Implemente **Atualizar Cobrança** e **Pagamento** somente após aprovação das regras de elegibilidade e cálculo.

- Revalidar no servidor estado, permissões, relações, valores e saldo no momento de cada ação.
- Não confiar na seleção ou no estado visual do Admin.
- Mostrar quantidade processada e identificar registros rejeitados por ID e motivo.
- Aplicar a política de lote aprovada.
- Usar transações e locking ou outra estratégia compatível com o banco quando necessários.
- Impedir pagamentos duplicados, concorrentes ou acima do saldo conforme as regras aprovadas.
- Não declarar que uma operação foi concluída quando ela falhou.
- Não permitir editar ou excluir registros bloqueados por status.

### 8.5 Celery, RabbitMQ e Flower

A primeira versão deve manter CRUD, atualização de cobranças e pagamentos síncronos, salvo requisito aprovado que realmente justifique execução assíncrona.

- Não adicionar Celery, RabbitMQ, RQ, Flower ou novas filas como dependência obrigatória para essas operações.
- Não criar tarefas futuras “por precaução”.
- Não alterar configurações globais, workers, filas, timeouts ou infraestrutura.
- Se houver uma necessidade futura aprovada, tratá-la em escopo próprio, reutilizando a infraestrutura existente e planejando idempotência, retry seguro, rastreabilidade, observabilidade e tratamento de falhas.

### 8.6 Migrations

Crie migrations somente se o estado real do modelo exigir. Quando necessárias, elas deverão:

- ter nome descritivo;
- ser reversíveis quando tecnicamente possível;
- preservar registros existentes;
- avaliar duplicidades, valores nulos, relações e estados históricos antes de adicionar constraints;
- evitar operações destrutivas ou conversões silenciosas;
- ser compatíveis com a versão de Django, PostgreSQL e fluxo Docker encontrados;
- seguir as convenções do repositório.

Não aplique migrations em produção. Se houver dados incompatíveis com uma constraint, interrompa a operação e apresente uma estratégia segura antes de prosseguir.

## 9. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme o padrão do projeto. Cubra, quando aplicável:

- criação com status inicial aprovado;
- preenchimento de `billingDate` e `scope` conforme regra aprovada;
- obrigatoriedade, precisão, escala e limites dos campos;
- cálculos de desconto, multa, juros, encargos e total;
- fórmula e atualização do saldo;
- validação de datas e competência;
- unicidade e comportamento com valores nulos;
- associação de múltiplos lançamentos;
- associação e persistência de créditos e pagamentos;
- validação de escopo entre condomínio/unidade, cobrança e lançamentos;
- edição e exclusão conforme os status aprovados;
- atualização de cobrança e transições válidas ou inválidas;
- pagamentos integrais, parciais, repetidos, concorrentes e acima do saldo, conforme as regras aprovadas;
- processamento em lote e mensagens por registro;
- imutabilidade de `created_by` e atribuição de `updated_by`;
- proteção de status, saldo e campos calculados contra requisições manipuladas;
- formulários, abas, máscaras, modais, tabelas e Admin/Jazzmin;
- transações, concorrência e idempotência, conforme viabilidade do ambiente;
- migrations, constraints e preservação dos dados existentes.

Execute e relate **somente resultados reais**:

- testes específicos de `collection` e testes pertinentes do app `financial`;
- `python manage.py check`;
- `python manage.py makemigrations --check`;
- inspeção das migrations geradas e do plano de aplicação;
- testes de integração necessários para formulários, ações e relacionamentos;
- revisão do diff para confirmar que as alterações permaneceram no escopo aprovado.

Não declare um teste ou comando como aprovado se não tiver sido executado. Se algum comando não puder ser executado, informe o motivo e o comando apropriado para validação posterior. Diferencie falhas preexistentes das introduzidas pela alteração. Não aplique migrations em produção.

## 10. Restrições

Não alterar:

- autenticação ou permissões globais;
- outros apps ou módulos fora do escopo aprovado;
- regras existentes que não sejam necessárias para `financial.collection`;
- a estrutura geral do projeto e suas convenções;
- configurações SMTP, providers ou integrações de e-mail;
- configurações globais de Docker, Celery, RabbitMQ ou Flower sem necessidade comprovada;
- dados existentes por remoção, consolidação ou sobrescrita;
- funcionalidades fora do escopo aprovado.

Não faça refatorações amplas, mudanças de dependências ou criação de infraestrutura sem necessidade comprovada e aprovação.

Interprete **“somente um SMTP padrão”** como restrição para não adicionar, duplicar ou modificar configurações, providers, filas ou integrações de e-mail. Não implemente notificações por e-mail para este módulo.

## 11. Critérios de aceite

- O módulo implementado é `financial.collection`, confirmado no repositório.
- O CRUD segue as regras aprovadas para status, edição e exclusão.
- As abas e os componentes de interface funcionam com a versão instalada do Django Admin/Jazzmin.
- A criação, as datas, a competência, os valores e o status são validados no servidor.
- Os cálculos financeiros usam aritmética decimal e a fórmula de domínio aprovada.
- A composição permite múltiplos lançamentos conforme a cardinalidade aprovada e a estrutura real do projeto.
- Créditos e pagamentos são distinguidos e persistidos conforme as regras aprovadas.
- O saldo não pode ser alterado pelo cliente e é recalculado segundo a regra aprovada.
- A ação **Atualizar Cobrança** revalida cada cobrança selecionada no servidor, recalcula valores sem acumulação e atualiza status conforme regras de vencimento e pagamento explicitamente aprovadas.
- Juros são mensais, simples, proporcionais a 30 dias e calculados sem juros sobre juros; pagamentos parciais são tratados conforme saldo e datas dos créditos, segundo a regra aprovada.
- `errorStatus` é limpo após sucesso e registra falhas de forma segura, respeitando as fronteiras transacionais.
- O alerta da action informa a quantidade de registros selecionados efetivamente atualizados, sem contar falhas ou rejeições como sucesso.
- A ação **Pagamento** aceita somente estados elegíveis, registra o recebimento e mantém saldo e status consistentes.
- `created_by` permanece imutável; `updated_by` é atribuído no servidor.
- Operações concorrentes não produzem pagamentos duplicados nem saldo inconsistente dentro dos limites da estratégia aprovada.
- A unicidade, se aprovada, é definida uma única vez e é compatível com os dados existentes.
- Máscaras, placeholders, widgets, `help_text` e mensagens são implementados conforme as necessidades reais.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- Migrations, quando necessárias, preservam os dados e funcionam no ambiente suportado.
- Os testes pertinentes passam, sem regressões conhecidas.
- Autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.

## 12. Resultado esperado

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações realizadas.
3. Relação dos arquivos criados ou modificados, com justificativa.
4. Modelos, formulários, Admin, serviços, views, templates e JavaScript efetivamente alterados, sem afirmar que componentes não necessários foram criados.
5. Migrations criadas, se houver, e estratégia de preservação dos dados.
6. Decisões adotadas sobre status inicial, vencimento, descontos, total, saldo, créditos, pagamentos, lançamentos, unicidade, edição, exclusão e processamento em lote.
7. Testes e comandos executados, com os resultados reais.
8. Pendências, riscos e comandos que ainda precisam ser executados.
9. Confirmação explícita de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.