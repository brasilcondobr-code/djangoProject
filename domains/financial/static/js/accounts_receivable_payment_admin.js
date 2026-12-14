(function ($) {
    "use strict";

    // Mesma máscara usada em "Valor original" no formulário de contas.
    if (!$ || !$.fn || !$.fn.mask) {
        return;
    }

    $(function () {
        $("#id_amountCredit").mask("###.###,##", { reverse: true });
    });
})(window.jQuery);
