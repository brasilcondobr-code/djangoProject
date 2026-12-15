(function () {
    "use strict";

    function parseOriginalToCents(raw) {
        if (!raw) {
            return null;
        }
        var text = String(raw).trim();
        if (!/^\d+(\.\d{1,2})?$/.test(text)) {
            return null;
        }
        var parts = text.split(".");
        var whole = BigInt(parts[0]);
        var frac = (parts[1] || "").padEnd(2, "0");
        return whole * 100n + BigInt(frac);
    }

    function parsePercentToHundredths(raw) {
        if (raw === null || raw === undefined) {
            return 0n;
        }
        var text = String(raw).trim();
        if (!text) {
            return 0n;
        }
        // pt-BR: quando há vírgula, pontos são separadores de milhar.
        if (text.indexOf(",") !== -1) {
            text = text.replace(/\./g, "").replace(",", ".");
        }
        if (!/^\d+(\.\d{1,2})?$/.test(text)) {
            return null;
        }
        var parts = text.split(".");
        var whole = BigInt(parts[0]);
        var frac = (parts[1] || "").padEnd(2, "0");
        var hundredths = whole * 100n + BigInt(frac);
        if (hundredths < 0n || hundredths > 10000n) {
            return null;
        }
        return hundredths;
    }

    // Retorna:
    //   null  -> vazio (desconto por percentual)
    //   false -> valor inválido
    //   BigInt em centavos -> desconto fixo informado
    function parseMoneyToCents(raw) {
        if (raw === null || raw === undefined) {
            return null;
        }
        var text = String(raw).trim();
        if (!text) {
            return null;
        }
        // pt-BR: quando há vírgula, pontos são separadores de milhar.
        if (text.indexOf(",") !== -1) {
            text = text.replace(/\./g, "").replace(",", ".");
        }
        if (!/^\d+(\.\d{1,2})?$/.test(text)) {
            return false;
        }
        var parts = text.split(".");
        if (parts[0].length > 12) {
            return false;
        }
        var whole = BigInt(parts[0]);
        var frac = (parts[1] || "").padEnd(2, "0");
        return whole * 100n + BigInt(frac);
    }

    function roundHalfUp(numerator, divisor) {
        return (numerator + divisor / 2n) / divisor;
    }

    function formatCents(cents) {
        var negative = cents < 0n;
        if (negative) {
            cents = -cents;
        }
        var whole = (cents / 100n).toString();
        var frac = (cents % 100n).toString().padStart(2, "0");
        var grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
        return (negative ? "-" : "") + grouped + "," + frac;
    }

    function parseIsoDateToUtc(raw) {
        if (!raw) {
            return null;
        }
        var match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(raw).trim());
        if (!match) {
            return null;
        }
        var year = Number(match[1]);
        var month = Number(match[2]);
        var day = Number(match[3]);
        var ms = Date.UTC(year, month - 1, day);
        var check = new Date(ms);
        if (
            check.getUTCFullYear() !== year ||
            check.getUTCMonth() !== month - 1 ||
            check.getUTCDate() !== day
        ) {
            return null;
        }
        return ms;
    }

    function init() {
        var form = document.getElementById("newrelease-billing-form");
        if (!form) {
            return;
        }

        var original = parseOriginalToCents(
            form.getAttribute("data-original-value")
        );
        var todayMs = parseIsoDateToUtc(form.getAttribute("data-today"));
        var fields = {
            discountPercent: document.getElementById("id_discountPercent"),
            penaltyPercent: document.getElementById("id_penaltyPercent"),
            feesPercent: document.getElementById("id_feesPercent"),
            chargesPercent: document.getElementById("id_chargesPercent"),
            dueDate: document.getElementById("id_dueDate"),
            discountAmount: document.getElementById("id_discountAmount"),
            fineAmount: document.getElementById("id_fineAmount"),
            interestAmount: document.getElementById("id_interestAmount"),
            chargesAmount: document.getElementById("id_chargesAmount"),
            totalAmount: document.getElementById("id_totalAmount"),
        };

        if (!fields.discountPercent) {
            return;
        }

        function setPreview(field, text, invalid) {
            if (!field) {
                return;
            }
            field.value = text;
            field.classList.toggle("is-invalid", Boolean(invalid));
        }

        function readPercent(field) {
            var value = parsePercentToHundredths(field ? field.value : "");
            if (field) {
                field.classList.toggle("is-invalid", value === null);
            }
            return value;
        }

        function clearFieldErrors() {
            [
                fields.discountPercent,
                fields.penaltyPercent,
                fields.feesPercent,
                fields.chargesPercent,
                fields.discountAmount,
            ].forEach(function (field) {
                if (field) {
                    field.classList.remove("is-invalid");
                }
            });
        }

        function render() {
            clearFieldErrors();

            if (original === null || original <= 0n) {
                setPreview(fields.fineAmount, "—", false);
                setPreview(fields.interestAmount, "—", false);
                setPreview(fields.chargesAmount, "—", false);
                setPreview(fields.totalAmount, "—", false);
                return;
            }

            var discountPercent = readPercent(fields.discountPercent);
            var penaltyPercent = readPercent(fields.penaltyPercent);
            var feesPercent = readPercent(fields.feesPercent);
            var chargesPercent = readPercent(fields.chargesPercent);

            var rawDiscountAmount = fields.discountAmount
                ? fields.discountAmount.value
                : "";
            var parsedDiscountAmount = parseMoneyToCents(rawDiscountAmount);
            var discountAmountInvalid =
                parsedDiscountAmount === false ||
                (parsedDiscountAmount !== null &&
                    parsedDiscountAmount > original);
            if (fields.discountAmount) {
                fields.discountAmount.classList.toggle(
                    "is-invalid",
                    discountAmountInvalid
                );
            }

            var discount = null;
            if (!discountAmountInvalid && discountPercent !== null) {
                if (parsedDiscountAmount !== null) {
                    // Valor informado prevalece sobre o percentual.
                    discount = parsedDiscountAmount;
                } else {
                    discount = roundHalfUp(
                        original * discountPercent,
                        10000n
                    );
                }
            }

            var penaltyInvalid = penaltyPercent === null;
            var feesInvalid = feesPercent === null;
            var chargesInvalid = chargesPercent === null;

            var charges = chargesInvalid
                ? null
                : roundHalfUp(original * chargesPercent, 10000n);

            var dueMs = parseIsoDateToUtc(
                fields.dueDate ? fields.dueDate.value : ""
            );
            var daysLate = 0;
            if (
                dueMs !== null &&
                todayMs !== null &&
                dueMs < todayMs
            ) {
                daysLate = Math.round((todayMs - dueMs) / 86400000);
            }
            var overdue = daysLate > 0;

            var fine = null;
            if (!penaltyInvalid) {
                // Multa somente é aplicada após o vencimento.
                fine = overdue
                    ? roundHalfUp(original * penaltyPercent, 10000n)
                    : 0n;
            }

            var interest = null;
            if (!feesInvalid) {
                if (!overdue || feesPercent === 0n) {
                    interest = 0n;
                } else {
                    var interestDivisor = 10000n * 30n;
                    var interestNumerator =
                        original * feesPercent * BigInt(daysLate);
                    interest = roundHalfUp(
                        interestNumerator,
                        interestDivisor
                    );
                }
            }

            setPreview(
                fields.fineAmount,
                fine === null ? "—" : formatCents(fine),
                penaltyInvalid
            );
            setPreview(
                fields.interestAmount,
                interest === null ? "—" : formatCents(interest),
                feesInvalid
            );
            setPreview(
                fields.chargesAmount,
                charges === null ? "—" : formatCents(charges),
                chargesInvalid
            );

            if (
                discount === null ||
                fine === null ||
                interest === null ||
                charges === null
            ) {
                setPreview(fields.totalAmount, "—", true);
                return;
            }

            var total = original - discount + fine + interest + charges;
            setPreview(fields.totalAmount, formatCents(total), false);
        }

        [
            fields.discountPercent,
            fields.discountAmount,
            fields.penaltyPercent,
            fields.feesPercent,
            fields.chargesPercent,
            fields.dueDate,
        ].forEach(function (field) {
            if (!field) {
                return;
            }
            field.addEventListener("input", render);
            field.addEventListener("change", render);
        });

        render();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
