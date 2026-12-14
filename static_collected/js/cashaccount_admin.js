(function (window, document) {
    'use strict';

    var BOUND_FLAG = 'cashAccountFilterBound';

    function escapeHtml(value) {
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/"/g, '&quot;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }

    function populate(element, items) {
        if (!element) {
            return;
        }

        var html = '<option value="">---------</option>';
        if (items && items.length) {
            for (var i = 0; i < items.length; i++) {
                html += '<option value="' + escapeHtml(items[i].id) + '">'
                    + escapeHtml(items[i].text) + '</option>';
            }
        }

        element.innerHTML = html;
        element.value = '';

        if (window.jQuery) {
            window.jQuery(element).trigger('change');
        }
    }

    function fetchOptions(url, params, element) {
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
                populate(element, []);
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

        // O script pode ser carregado duas vezes (arquivo estático e cópia
        // embutida no formulário). Este marcador evita duplicar os eventos.
        if (condominium.getAttribute('data-' + BOUND_FLAG) === '1') {
            return true;
        }
        condominium.setAttribute('data-' + BOUND_FLAG, '1');

        function loadOptions() {
            var condominiumId = condominium.value;

            if (!condominiumId) {
                populate(bankAccount, []);
                populate(chartOfAccount, []);
                return;
            }

            fetchOptions(
                getUrl(
                    condominium,
                    'data-bank-accounts-url',
                    '/administrative/ajax/bank-accounts-by-condominium/'
                ),
                { condominium_id: condominiumId },
                bankAccount
            );
            fetchOptions(
                getUrl(
                    condominium,
                    'data-chart-accounts-url',
                    '/administrative/ajax/chart-accounts-by-condominium/'
                ),
                { condominium_id: condominiumId },
                chartOfAccount
            );
        }

        condominium.addEventListener('change', function () {
            populate(bankAccount, []);
            populate(chartOfAccount, []);
            loadOptions();
        });

        // Preenche as opções também ao abrir uma conta caixa já existente.
        if (condominium.value) {
            loadOptions();
        }

        return true;
    }

    window.initCashAccountFilter = bind;

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', bind);
    } else {
        bind();
    }
})(window, document);
