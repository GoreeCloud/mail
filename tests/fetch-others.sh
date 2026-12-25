#!/bin/sh
# Downloads the email texts of 22 open-source projects, 20 of them at fixed revisions, for tests/engine.py --others FOLDER.
# Only text files are fetched. They are read as data, never run, and never copied into this repository.
# Usage: tests/fetch-others.sh FOLDER          SPDX-License-Identifier: Apache-2.0
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1"; cd "$1"
get() {
    name=$1 from=$2 at=$3; shift 3
    git init -q "$name"; git -C "$name" sparse-checkout set --no-cone "$@"
    git -C "$name" fetch -q --depth 1 --filter=blob:none "https://github.com/$from" "$at"
    git -C "$name" remote add origin "https://github.com/$from"; git -C "$name" config remote.origin.promisor true; git -C "$name" config remote.origin.partialclonefilter blob:none
    git -C "$name" -c core.symlinks=false checkout -q "$at"
}
get keycloak keycloak/keycloak ce60841c614732531770409d53d214b48e085335 '/themes/src/main/resources*/theme/base/email/messages/*'
get hanko teamhanko/hanko 6f4ba2eb6788a1c8a0955988b8cce509bc99b0dc '/backend/mail/**'
get zitadel zitadel/zitadel 3ec2edf97e50f207444b6683eb12f51cd48cf41c '/internal/notification/static/i18n/*'
get appwrite appwrite/appwrite 12db374233e87f8e1e4c52ac338bb26509d82e77 '/app/config/locale/translations/*'
get firefox mozilla/fxa-content-server-l10n 3ee46642e921418ea5ed85a709a753b99bba2769 '/locale/**/emails.ftl'
get kratos ory/kratos b86338da04a040247a07f46100a86dcfb3875909 '/courier/template/courier/builtin/templates/**'
get ghost TryGhost/Ghost 36491126c7a50f01da3cd37d162051dfddbc2571 '/packages/i18n/locales/**'
get rocketchat RocketChat/Rocket.Chat 689be010c1b48ee619b48c0ffc466905ad17959d '/packages/i18n/src/locales/*'
get matrix element-hq/matrix-authentication-service aa43aedef1a177e78e697ab857fec3192ca82b0b '/translations/*'
get nextcloud datenschutz-individuell/twofactor_email d133aa78266f835f57eb41a1596feb6ddb48291b '/l10n/*.json'
get emailauth wikimedia/mediawiki-extensions-EmailAuth f156c949b43898c38c66946651bbf6f34171757f '/i18n/*.json'
get odoo odoo/odoo dbaa4adb2b7ec7044e5db52349b487a1b057b2cc '/addons/auth_totp_mail/i18n/*'
get authentik goauthentik/authentik b42f9c284e2d7d3d1e7f234017c62ce3b74b0298 '/locale/**/django.po'
get rallly lukevella/rallly 5541bd045478ff7428cb716444d963997e3534df '/packages/emails/locales/*/emails.json'
get humhub humhub/twofa 1463bd567800fcdae264ed654b89a4298c7ad3af '/messages/**'
get registration nextcloud/registration b11421eedc4cc774ce65b517d8887bca4988c826 '/l10n/*.json'
get calcom calcom/cal.com f54cedca20f59de526c432f06d26e26ecd71b9ee '/packages/i18n/locales/*/common.json'
get gitlab gitlabhq/gitlabhq d7b9a6176ab4e279465ba3ee09922cde2b74de47 '/locale/*/gitlab.po'
get documenso documenso/documenso 1af80278910157ec04783552cfeafd2ce017fbad '/packages/lib/translations/*/web.po'
get espocrm espocrm/espocrm 2b5e94aea610a9c76183a184287272f67961b439 '/application/Espo/Resources/templates/twoFactorCode/**'
python3 "$here/fetch-packs.py" .
