(function (window, document) {
    'use strict';

    var BOUND_FLAG = 'cashAccountFilterBound';

    function getJQuery() {
        // O Django Admin remove o jQuery global (jQuery.noConflict) e o Jazzmin
        // carrega sua própria instância depois. Por isso o jQuery precisa ser
        // resolvido em tempo de execução, nunca no momento em que este arquivo
        // é interpretado.
        return window.jQuery
            || (window.django && window.django.jQuery)
            || null;
    }

    function getJQueryCandidates() {
        var candidates = [];
        [
            window.jQuery,
            window.$,
            window.django && window.django.jQuery,
        ].forEach(function ($candidate) {
            if (
                $candidate
                && typeof $candidate === 'function'
                && $candidate.fn
                && candidates.indexOf($candidate) === -1
            ) {
                candidates.push($candidate);
            }
        });
        return candidates;
    }

    function disableSelect2(elements) {
        // O Jazzmin aplica Select2 em todos os <select>. O Select2 dispara
        // "change" via jQuery e usa uma instância de jQuery que pode variar
        // entre carregamentos, dificultando a vinculação confiável. Para
        // garantir o filtro, usamos os <select> nativos nestes três campos.
        getJQueryCandidates().forEach(function ($candidate) {
            if (typeof $candidate.fn.select2 !== 'function') {
                return;
            }
            elements.forEach(function (element) {
                try {
                    if ($candidate(element).data('select2')) {
                        $candidate(element).select2('destroy');
                    }
                } catch (error) {
                    // Se não for possível remover, seguimos com o evento
                    // nativo e com os vínculos jQuery abaixo.
                }
            });
        });
    }

    function escapeHtml(value) {
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/"/g, '&quot;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }

    function hasOption(element, value) {
        if (!value) {
            return false;
        }
        for (var i = 0; i < element.options.length; i++) {
            if (element.options[i].value === value) {
                return true;
            }
        }
        return false;
    }

    function notify(element) {
        if (!element) {
            return;
        }

        var $ = getJQuery();

        // O Jazzmin aplica Select2 em todos os <select> do Admin. Alterar
        // apenas o DOM do <select> original não atualiza a lista visível do
        // Select2, então disparamos o evento que ele escuta.
        if ($) {
            $(element).trigger('change');
        } else if (typeof window.Event === 'function') {
            element.dispatchEvent(new window.Event('change', { bubbles: true }));
        }
    }

    function populate(element, items) {
        if (!element) {
            return;
        }

        // Preserva o valor atual quando ele continua existindo na nova lista
        // (necessário ao abrir uma conta caixa já cadastrada).
        var previousValue = element.value;
        var html = '<option value="">---------</option>';

        if (items && items.length) {
            for (var i = 0; i < items.length; i++) {
                html += '<option value="' + escapeHtml(items[i].id) + '">'
                    + escapeHtml(items[i].text) + '</option>';
            }
        }

        element.innerHTML = html;
        element.value = hasOption(element, previousValue)
            ? previousValue
            : '';

        notify(element);
    }

    function fetchOptions(url, params, element, requestToken) {
        if (!element) {
            return;
        }

        var query = Object.keys(params).map(function (key) {
            return encodeURIComponent(key) + '='
                + encodeURIComponent(params[key]);
        }).join('&');
        var fullUrl = url + (query ? '?' + query : '');

        window.fetch(fullUrl, { credentials: 'same-origin' })
            .then(function (response) {
                if (!response.ok) {
                    throw new Error('HTTP ' + response.status);
                }
                return response.json();
            })
            .then(function (payload) {
                // Ignora respostas antigas se o condomínio já mudou.
                if (element.__cashAccountRequestToken !== requestToken) {
                    return;
                }
                var items = (payload && payload.results) ? payload.results : [];
                populate(element, items);
            })
            .catch(function (error) {
                if (window.console) {
                    window.console.warn(
                        'Falha ao carregar opções da conta caixa.',
                        error
                    );
                }
                if (element.__cashAccountRequestToken === requestToken) {
                    populate(element, []);
                }
            });
    }

    function getUrl(element, attribute, fallback) {
        return element.getAttribute(attribute) || fallback;
    }

    function bind() {
        var condominium = document.getElementById('id_condominium');
        var bankAccount = document.getElementById('id_bank_account');
        var chartOfAccount = document.getElementById('id_chart_of_account');

        if (!condominium || !bankAccount || !chartOfAccount) {
            return false;
        }

        // Evita vincular os eventos mais de uma vez caso o script seja
        // carregado duas vezes.
        if (condominium.getAttribute('data-' + BOUND_FLAG) === '1') {
            return true;
        }
        condominium.setAttribute('data-' + BOUND_FLAG, '1');

        // Torna os três campos <select> nativos para que o evento "change"
        // dispare de forma consistente (o Select2 não propaga evento nativo).
        disableSelect2([condominium, bankAccount, chartOfAccount]);

        var requestCounter = 0;

        function loadOptions() {
            var condominiumId = condominium.value;
            var token = ++requestCounter;

            if (!condominiumId) {
                bankAccount.__cashAccountRequestToken = token;
                chartOfAccount.__cashAccountRequestToken = token;
                populate(bankAccount, []);
                populate(chartOfAccount, []);
                return;
            }

            bankAccount.__cashAccountRequestToken = token;
            chartOfAccount.__cashAccountRequestToken = token;

            fetchOptions(
                getUrl(
                    condominium,
                    'data-bank-accounts-url',
                    '/administrative/ajax/bank-accounts-by-condominium/'
                ),
                { condominium_id: condominiumId },
                bankAccount,
                token
            );
            fetchOptions(
                getUrl(
                    condominium,
                    'data-chart-accounts-url',
                    '/administrative/ajax/chart-accounts-by-condominium/'
                ),
                { condominium_id: condominiumId },
                chartOfAccount,
                token
            );
        }

        var lastRun = 0;

        function onChange() {
            var now = Date.now();
            // Um evento nativo também é ouvido pelo jQuery; evita disparar o
            // AJAX duas vezes para a mesma alteração.
            if (now - lastRun < 50) {
                return;
            }
            lastRun = now;
            populate(bankAccount, []);
            populate(chartOfAccount, []);
            loadOptions();
        }

        function jQueryCandidates() {
            return getJQueryCandidates();
        }

        // O Select2 (aplicado pelo Jazzmin) dispara "change" via jQuery, que
        // não aciona listeners nativos. O Jazzmin carrega mais de uma cópia do
        // jQuery, então registramos em todas as instâncias disponíveis e
        // também nativamente como fallback.
        jQueryCandidates().forEach(function ($candidate) {
            try {
                $candidate(condominium).on('change', onChange);
            } catch (error) {
                // Instância incompatível: ignora e segue com as demais.
            }
        });
        condominium.addEventListener('change', onChange);

        // Preenche as opções também ao abrir uma conta caixa já existente.
        if (condominium.value) {
            loadOptions();
        }

        return true;
    }

    window.initCashAccountFilter = bind;

    // O jQuery usado pelo Jazzmin/Select2 só está garantidamente pronto
    // quando a página termina de carregar. Vincular antes disso pode prender
    // o evento a uma instância de jQuery diferente da usada pelo Select2.
    if (document.readyState === 'complete') {
        bind();
    } else {
        window.addEventListener('load', bind);
    }
})(window, document);
