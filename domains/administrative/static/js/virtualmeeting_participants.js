(function($) {
    'use strict';

    function initVirtualMeetingParticipants() {
        var $groups = $('#id_participating_groups');
        var $condominium = $('#id_condominium');

        if (!$groups.length) {
            return;
        }

        var baseFieldId = 'id_participating_resident';
        var fromId = baseFieldId + '_from';
        var toId = baseFieldId + '_to';
        var url = ($groups.attr('data-participants-url') || '').trim() ||
            '/administrative/ajax/participants-by-group/';

        var controller = null;

        function currentGroupId() {
            var value = $groups.val();
            return value ? String(value) : '';
        }

        function currentCondominiumId() {
            return $condominium.length ? String($condominium.val() || '') : '';
        }

        function selectedResidentIds() {
            var toBox = document.getElementById(toId);
            if (!toBox) {
                return [];
            }
            return Array.prototype.map.call(toBox.options, function(option) {
                return String(option.value);
            });
        }

        function clearFilterInputs() {
            var suffixes = ['_input', '_selected_input'];
            suffixes.forEach(function(suffix) {
                var input = document.getElementById(baseFieldId + suffix);
                if (input) {
                    input.value = '';
                }
            });
        }

        function refreshFilteredMultipleWidget() {
            if (!window.SelectFilter) {
                return;
            }
            if (typeof window.SelectFilter.refresh_filtered_selects === 'function') {
                window.SelectFilter.refresh_filtered_selects(baseFieldId);
            }
            if (typeof window.SelectFilter.refresh_icons === 'function') {
                window.SelectFilter.refresh_icons(baseFieldId);
            }
        }

        function setParticipants(results) {
            var fromBox = document.getElementById(fromId);
            var toBox = document.getElementById(toId);

            if (!fromBox || !toBox || !window.SelectBox) {
                return;
            }

            results = results || [];

            var resultsById = {};
            results.forEach(function(item) {
                resultsById[String(item.id)] = item;
            });

            var chosen = {};
            selectedResidentIds().forEach(function(id) {
                if (Object.prototype.hasOwnProperty.call(resultsById, id)) {
                    chosen[id] = true;
                }
            });

            fromBox.innerHTML = '';
            toBox.innerHTML = '';

            results.forEach(function(item) {
                var id = String(item.id);
                var option = new Option(item.text, id, false, false);
                option.title = item.text;
                if (chosen[id]) {
                    toBox.appendChild(option);
                } else {
                    fromBox.appendChild(option);
                }
            });

            window.SelectBox.init(fromId);
            window.SelectBox.init(toId);
            clearFilterInputs();
            refreshFilteredMultipleWidget();
        }

        function loadParticipants() {
            var groupId = currentGroupId();

            if (controller) {
                controller.abort();
            }
            controller = new AbortController();

            if (!groupId) {
                setParticipants([]);
                return;
            }

            var params = new URLSearchParams();
            params.append('group_ids', groupId);
            var condominiumId = currentCondominiumId();
            if (condominiumId) {
                params.append('condominium_id', condominiumId);
            }

            fetch(url + '?' + params.toString(), {
                method: 'GET',
                credentials: 'same-origin',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                },
                signal: controller.signal
            })
                .then(function(response) {
                    if (!response.ok) {
                        throw new Error('HTTP ' + response.status);
                    }
                    return response.json();
                })
                .then(function(data) {
                    setParticipants(data.results || []);
                })
                .catch(function(error) {
                    if (error.name === 'AbortError') {
                        return;
                    }
                    setParticipants([]);
                });
        }

        function bindChangeEvent(element, handler) {
            if (!element) {
                return;
            }
            var timer = null;
            var changed = function() {
                clearTimeout(timer);
                timer = setTimeout(handler, 50);
            };
            var bound = [];
            var attach = function(jq) {
                if (!jq || typeof jq !== 'function' || !jq.fn || !jq.fn.on) {
                    return;
                }
                if (bound.indexOf(jq.fn) !== -1) {
                    return;
                }
                bound.push(jq.fn);
                try {
                    jq(element).on('change.virtual-meeting-participants', changed);
                } catch (e) {}
            };
            element.addEventListener('change', changed);
            attach($);
            attach(window.jQuery);
            attach(window.$);
        }

        function start() {
            if (!document.getElementById(fromId) ||
                !document.getElementById(toId) ||
                !window.SelectBox) {
                return false;
            }

            bindChangeEvent($groups[0], loadParticipants);

            if ($condominium.length) {
                bindChangeEvent($condominium[0], loadParticipants);
            }

            loadParticipants();
            return true;
        }

        function waitForWidget(attemptsLeft) {
            if (start()) {
                return;
            }
            if (attemptsLeft <= 0) {
                return;
            }
            setTimeout(function() {
                waitForWidget(attemptsLeft - 1);
            }, 50);
        }

        function scheduleInit() {
            var run = function() {
                setTimeout(function() {
                    waitForWidget(100);
                }, 0);
            };
            if (document.readyState === 'complete') {
                run();
            } else {
                window.addEventListener('load', run);
            }
        }

        scheduleInit();
    }

    function bootstrap() {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', initVirtualMeetingParticipants);
        } else {
            initVirtualMeetingParticipants();
        }
    }

    if (window.jQuery || window.django) {
        bootstrap();
    } else {
        document.addEventListener('DOMContentLoaded', bootstrap);
    }
})(django.jQuery || jQuery);
