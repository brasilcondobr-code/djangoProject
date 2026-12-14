(function ($) {
    "use strict";

    $(document).ready(function () {
        var $value = $("#id_value");
        if ($value.length) {
            if ($.fn.mask) {
                $value.mask("###.###,##", { reverse: true });
                // O plugin de máscara descarta o sinal "-". Removemos o sinal
                // na fase de captura (antes da máscara formatar) e o
                // reaplicamos logo depois, conforme o tipo de lançamento.
                document.addEventListener(
                    "input",
                    function (event) {
                        if (event.target !== $value[0]) {
                            return;
                        }
                        if (event.target.value.charAt(0) === "-") {
                            event.target.value = event.target.value.slice(1);
                        }
                    },
                    true
                );
            } else {
                // Fallback para o caso de o plugin não ser carregado.
                $value.on("input", function () {
                    var digits = $(this).val().replace(/\D/g, "");
                    if (!digits) {
                        $(this).val("");
                        return;
                    }
                    var amount = (parseInt(digits, 10) / 100)
                        .toFixed(2)
                        .replace(".", ",")
                        .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
                    $(this).val(amount);
                });
            }

            // Entrada é exibida como positiva e saída como negativa. O sinal
            // é apenas visual: o backend o reaplica em clean_value.
            var $releaseType = $("input[name='releaseType']");
            var shouldBeNegative = function () {
                return $releaseType.filter(":checked").val() === "outflow";
            };
            var applyValueSign = function () {
                var current = $value.val();
                if (!current) {
                    return;
                }
                var hasSign = current.charAt(0) === "-";
                var body = hasSign ? current.slice(1) : current;
                var negative = shouldBeNegative();
                if (negative === hasSign) {
                    return;
                }
                $value.val(negative ? "-" + body : body);
            };

            $value.on("input change blur", applyValueSign);
            $releaseType.on("change", applyValueSign);
            applyValueSign();
        }

        var $scope = $("#id_scope");
        if ($scope.length) {
            if ($.fn.mask) {
                // No jQuery Mask, "9" já é dígito opcional; "8" não é
                // placeholder por padrão. Registramos "8" como dígito para
                // que a máscara solicitada "99-8888" funcione como MM-AAAA.
                $scope.mask("99-8888", {
                    translation: {
                        "8": { pattern: /\d/ },
                    },
                });
            } else {
                // Fallback para o caso de o plugin não ser carregado.
                $scope.on("input", function () {
                    var digits = $(this).val().replace(/\D/g, "").slice(0, 6);
                    if (digits.length > 2) {
                        digits = digits.slice(0, 2) + "-" + digits.slice(2);
                    }
                    $(this).val(digits);
                });
            }
        }
    });
})(django.jQuery);
