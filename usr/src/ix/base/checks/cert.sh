#!/bin/sh
test "$(grep -c '^-----BEGIN CERTIFICATE-----' /etc/cert.pem)" -eq 118 || exit 1
test "$(grep -c '^-----END CERTIFICATE-----' /etc/cert.pem)" -eq 118 || exit 1
got=$(box sha256sum /etc/cert.pem) || exit 1
test "${got%% *}" = 427c064216761a1e72a8b30f0d954d08cb6e4435a82091fb865afd20c8497285 || exit 1
echo 'cert: 118 complete certificate blocks in the pinned Mozilla bundle'
