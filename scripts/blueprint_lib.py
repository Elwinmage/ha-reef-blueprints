"""What the blueprints of this repository share.

Blueprints cannot include one another, so a piece of logic needed by several
of them lives here and is spliced in by the generators.
"""

from __future__ import annotations

import textwrap

# Finds the power sensor of the switch `h`, into the Jinja variable `meter`.
#
# A redsea socket or port publishes its consumption under a role derived from
# its switch, which holds in every language and survives renames. Without a
# role, a smart plug is recognised by having a single power sensor on its
# device. A role with no matching sensor means no meter, never a guess among
# the other sockets of the strip.
METER_LOOKUP = """\
          {%- set role = state_attr(h, 'reef_role') or '' -%}
          {%- set prefix = role[:-7] if role.endswith('_on_off') else '' -%}
          {%- set d = device_id(h) -%}
          {%- set ents = device_entities(d) if d else [] -%}
          {%- set own = (ents | select('is_state_attr', 'reef_role',
                prefix ~ '_consumption') | list) if prefix else [] -%}
          {%- set meters = ents | select('match', 'sensor[.]')
                | select('is_state_attr', 'device_class', 'power') | list -%}
          {%- set meter = own[0] if own
                else meters[0] if meters | count == 1 and not prefix
                else '' -%}"""

# ---------------------------------------------------------------------------
# Who is notified.
#
# The blueprints used to take phones from a device picker. A device id does
# not outlive the phone: a replaced phone is a new device, and every
# automation had to be edited. The recipients are now notify entities, so a
# group made once is picked everywhere and edited in one place.
#
# `notify.send_message`, the action of notify entities, takes a title and a
# message and nothing else, while replacing an alert instead of stacking a new
# one needs `tag` (and `channel`, `alert_once`). So a phone of the Companion
# app, picked directly or found inside a group, is notified through its
# `notify.mobile_app_*` action, which Home Assistant registers next to the
# entity and names after the device name the app registered. Any other notify
# entity gets the title and the message through `notify.send_message`.
#
# Notify actions typed by name cover what is not an entity: a group declared
# in configuration.yaml, which forwards `data` to its members, or a phone on a
# Home Assistant older than 2026.5, where phones have no notify entity yet.
#
# The device picker stays, deprecated: the integrations update the blueprints
# they install, so without it an automation made before would stop notifying
# without a word.
# ---------------------------------------------------------------------------

# The four inputs of the recipients, for the top-level `variables` block.
NOTIFY_VARIABLES = """\
  notify_targets: !input notify_targets
  notify_actions: !input notify_actions
  notify_devices: !input notify_devices
  notify_channel: !input notify_channel"""

# Turns the three inputs into `notify_plan`: the notify actions to call with
# the full payload, the notify entities left to `notify.send_message`, and the
# recipients that no longer exist.
#
# Calling an action that does not exist stops the whole run, and
# `continue_on_error` cannot help: Home Assistant treats it as a configuration
# error. So a recipient known to be gone is left out and reported in a
# persistent notification instead, and the actions typed by name, the only
# ones a typo can break, are called last.
_NOTIFY_PLAN = """\
- alias: "Resolve the recipients"
  variables:
    notify_plan: >-
      {%- set ns = namespace(phones=[], typed=[], entities=[], missing=[]) -%}

      {#- Notify entities, groups opened up into their members. A phone is
          told apart by its integration, and its action is named the way
          Home Assistant names it: from the device name the app registered
          (`name`), never from a rename made in the UI (`name_by_user`). -#}
      {%- set targets = [notify_targets] if notify_targets is string
                        else notify_targets -%}
      {%- for e in targets if states[e] is none -%}
        {%- set ns.missing = ns.missing + [e] -%}
      {%- endfor -%}
      {%- for e in expand(targets) | map(attribute='entity_id') | list -%}
        {%- set entry = config_entry_id(e) -%}
        {%- set phone = device_attr(e, 'name') -%}
        {%- if entry and phone
              and config_entry_attr(entry, 'domain') == 'mobile_app' -%}
          {%- set ns.phones = ns.phones
                + ['notify.' ~ ('mobile_app_' ~ phone) | slugify] -%}
        {%- else -%}
          {%- set ns.entities = ns.entities + [e] -%}
        {%- endif -%}
      {%- endfor -%}

      {#- Deprecated device picker, still honoured. -#}
      {%- for d in notify_devices -%}
        {%- set phone = device_attr(d, 'name') -%}
        {%- if phone -%}
          {%- set ns.phones = ns.phones
                + ['notify.' ~ ('mobile_app_' ~ phone) | slugify] -%}
        {%- else -%}
          {%- set ns.missing = ns.missing + [d] -%}
        {%- endif -%}
      {%- endfor -%}

      {#- Notify actions typed by name, with or without `notify.`. -#}
      {%- for raw in ([notify_actions] if notify_actions is string
                      else notify_actions) -%}
        {%- set name = raw | trim -%}
        {%- if name -%}
          {%- set ns.typed = ns.typed
                + [name if name.startswith('notify.') else 'notify.' ~ name] -%}
        {%- endif -%}
      {%- endfor -%}

      {{ {'actions': (ns.phones + ns.typed) | unique | list,
          'entities': ns.entities | unique | list,
          'missing': ns.missing | unique | list} }}
- alias: "Report the recipients that no longer exist"
  if:
    - "{{ notify_plan.missing | count > 0 }}"
  then:
    - service: persistent_notification.create
      continue_on_error: true
      data:
        notification_id: "reef_recipients_{{ this.entity_id }}"
        title: "{{ this.attributes.friendly_name }}"
        message: "MISSING"
"""

# Sends one notification to everything in `notify_plan`. The entities come
# first: nothing an action does can then keep them from being notified. A
# recipient that fails to send must not stop the others, hence
# continue_on_error.
#
# ENTITIES is `notify_plan.entities` unless the blueprint narrows it: one that
# also reaches some of these entities another way leaves them out here.
_NOTIFY_SEND = """\
- alias: "Notify the notify entities"
  if:
    - "{{ ENTITIES | count > 0 }}"
  then:
    - service: notify.send_message
      continue_on_error: true
      target:
        entity_id: "{{ ENTITIES }}"
      data:
        title: "TITLE"
        message: "MESSAGE"
- alias: "Notify the phones and the notify actions"
  repeat:
    for_each: "{{ notify_plan.actions }}"
    sequence:
      - service: "{{ repeat.item }}"
        continue_on_error: true
        data:
          title: "TITLE"
          message: "MESSAGE"
          data: >-
            {%- set extra = EXTRA -%}
            {{ dict(extra, channel=notify_channel)
               if notify_channel else extra }}
"""


def notify_plan(indent: int, lang: str) -> str:
    """The steps computing `notify_plan`, indented for where they are spliced."""
    missing = NOTIFY_STRINGS[lang]["missing"].replace(
        "{missing}", "{{ notify_plan.missing | join(', ') }}"
    )
    steps = _NOTIFY_PLAN.replace("MISSING", missing)
    return textwrap.indent(steps, " " * indent).rstrip("\n")


def notify_send(
    indent: int,
    title: str,
    message: str,
    extra: str,
    entities: str = "notify_plan.entities",
) -> str:
    """The steps notifying every recipient of `notify_plan`.

    @param title: the title, as it goes between the quotes of the YAML value
    @param message: the message, likewise
    @param extra: Jinja expression of the payload a phone gets besides the
        channel: its `tag`, and `alert_once` when the alert repeats
    @param entities: Jinja expression of the notify entities that get the
        title and the message, for a blueprint that leaves some of them out
    """
    # A payload written on several lines stays inside its block scalar.
    payload = ("\n" + " " * 18).join(extra.splitlines())
    # The entities first: what is spliced in afterwards is not searched again.
    steps = (
        _NOTIFY_SEND.replace("ENTITIES", entities)
        .replace("TITLE", title)
        .replace("MESSAGE", message)
        .replace("EXTRA", payload)
    )
    return textwrap.indent(steps, " " * indent).rstrip("\n")


NOTIFY_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "targets": "Recipients",
        "targets_desc": (
            "Who receives the notifications: a phone running the Home "
            "Assistant app, a notify group (the Group helper), or any other "
            "notify entity. A group is opened up into its members, so a "
            "replaced phone is changed once, in the group. A phone still "
            "gets `tag` and `channel`, so a new alert replaces the previous "
            "one; the other entities get the title and the message. Phones "
            "are listed from Home Assistant 2026.5 on."
        ),
        "actions": "Notify actions (optional)",
        "actions_desc": (
            "For what is not a notify entity, typed by name: a group "
            "declared in `configuration.yaml` (`notify.family`), or a phone "
            "on an older Home Assistant (`notify.mobile_app_my_phone`). Each "
            "one receives `tag` and `channel` as well."
        ),
        "legacy_section": "Former setting",
        "devices": "Mobile devices (deprecated)",
        "devices_desc": (
            "Still notified, so that an automation made with an earlier "
            "version keeps working. Pick your phones in the recipients "
            "above, then empty this list: a replaced phone is a new device "
            "here, and this picker will go away in a later version."
        ),
        "missing": (
            "These recipients no longer exist in Home Assistant and are not "
            "notified any more: {missing}. Edit this automation and choose "
            "your recipients again."
        ),
    },
    "fr": {
        "targets": "Destinataires",
        "targets_desc": (
            "Qui reçoit les notifications : un téléphone équipé de "
            "l'application Home Assistant, un groupe de notification "
            "(l'entrée « Groupe »), ou toute autre entité notify. Un groupe "
            "est déplié en ses membres : un téléphone remplacé se change donc "
            "une seule fois, dans le groupe. Un téléphone reçoit toujours "
            "`tag` et `channel`, si bien qu'une nouvelle alerte remplace la "
            "précédente ; les autres entités reçoivent le titre et le "
            "message. Les téléphones apparaissent à partir de Home Assistant "
            "2026.5."
        ),
        "actions": "Actions notify (optionnel)",
        "actions_desc": (
            "Pour ce qui n'est pas une entité notify, saisi par son nom : un "
            "groupe déclaré dans `configuration.yaml` (`notify.famille`), ou "
            "un téléphone sur un Home Assistant plus ancien "
            "(`notify.mobile_app_mon_telephone`). Chacune reçoit aussi `tag` "
            "et `channel`."
        ),
        "legacy_section": "Ancien réglage",
        "devices": "Mobiles (obsolète)",
        "devices_desc": (
            "Toujours notifiés, pour qu'une automatisation créée avec une "
            "version antérieure continue de fonctionner. Choisissez vos "
            "téléphones dans les destinataires ci-dessus, puis videz cette "
            "liste : un téléphone remplacé est ici un nouvel appareil, et ce "
            "sélecteur disparaîtra dans une prochaine version."
        ),
        "missing": (
            "Ces destinataires n'existent plus dans Home Assistant et ne "
            "sont plus notifiés : {missing}. Modifiez cette automatisation "
            "et choisissez de nouveau vos destinataires."
        ),
    },
    "de": {
        "targets": "Empfänger",
        "targets_desc": (
            "Wer die Benachrichtigungen erhält: ein Telefon mit der Home-"
            "Assistant-App, eine Benachrichtigungsgruppe (der Helfer "
            "„Gruppe“) oder jede andere notify-Entität. Eine Gruppe wird in "
            "ihre Mitglieder aufgelöst: ein ersetztes Telefon wird also nur "
            "einmal geändert, in der Gruppe. Ein Telefon erhält weiterhin "
            "`tag` und `channel`, sodass eine neue Meldung die vorherige "
            "ersetzt; die anderen Entitäten erhalten Titel und Nachricht. "
            "Telefone erscheinen ab Home Assistant 2026.5."
        ),
        "actions": "Notify-Aktionen (optional)",
        "actions_desc": (
            "Für alles, was keine notify-Entität ist, mit Namen eingegeben: "
            "eine in `configuration.yaml` definierte Gruppe "
            "(`notify.familie`) oder ein Telefon unter einem älteren Home "
            "Assistant (`notify.mobile_app_mein_telefon`). Jede erhält "
            "ebenfalls `tag` und `channel`."
        ),
        "legacy_section": "Frühere Einstellung",
        "devices": "Mobilgeräte (veraltet)",
        "devices_desc": (
            "Werden weiterhin benachrichtigt, damit eine mit einer früheren "
            "Version erstellte Automatisierung weiter funktioniert. Wählen "
            "Sie Ihre Telefone oben bei den Empfängern und leeren Sie dann "
            "diese Liste: ein ersetztes Telefon ist hier ein neues Gerät, und "
            "diese Auswahl entfällt in einer späteren Version."
        ),
        "missing": (
            "Diese Empfänger gibt es in Home Assistant nicht mehr, sie "
            "werden nicht mehr benachrichtigt: {missing}. Bearbeiten Sie "
            "diese Automatisierung und wählen Sie Ihre Empfänger erneut."
        ),
    },
    "es": {
        "targets": "Destinatarios",
        "targets_desc": (
            "Quién recibe las notificaciones: un teléfono con la app Home "
            "Assistant, un grupo de notificación (el ayudante «Grupo») o "
            "cualquier otra entidad notify. Un grupo se despliega en sus "
            "miembros: un teléfono sustituido se cambia así una sola vez, en "
            "el grupo. Un teléfono sigue recibiendo `tag` y `channel`, de "
            "modo que una alerta nueva reemplaza a la anterior; las demás "
            "entidades reciben el título y el mensaje. Los teléfonos aparecen "
            "a partir de Home Assistant 2026.5."
        ),
        "actions": "Acciones notify (opcional)",
        "actions_desc": (
            "Para lo que no es una entidad notify, escrito por su nombre: un "
            "grupo declarado en `configuration.yaml` (`notify.familia`) o un "
            "teléfono en un Home Assistant más antiguo "
            "(`notify.mobile_app_mi_telefono`). Cada una recibe también `tag` "
            "y `channel`."
        ),
        "legacy_section": "Ajuste anterior",
        "devices": "Móviles (obsoleto)",
        "devices_desc": (
            "Se les sigue notificando, para que una automatización creada "
            "con una versión anterior siga funcionando. Elija sus teléfonos "
            "en los destinatarios de arriba y vacíe después esta lista: un "
            "teléfono sustituido es aquí un dispositivo nuevo, y este "
            "selector desaparecerá en una versión posterior."
        ),
        "missing": (
            "Estos destinatarios ya no existen en Home Assistant y han "
            "dejado de recibir notificaciones: {missing}. Edite esta "
            "automatización y vuelva a elegir sus destinatarios."
        ),
    },
    "it": {
        "targets": "Destinatari",
        "targets_desc": (
            "Chi riceve le notifiche: un telefono con l'app Home Assistant, "
            "un gruppo di notifica (l'aiutante «Gruppo») o qualsiasi altra "
            "entità notify. Un gruppo viene espanso nei suoi membri: un "
            "telefono sostituito si cambia quindi una sola volta, nel gruppo. "
            "Un telefono riceve sempre `tag` e `channel`, così una nuova "
            "notifica sostituisce la precedente; le altre entità ricevono "
            "titolo e messaggio. I telefoni compaiono da Home Assistant "
            "2026.5."
        ),
        "actions": "Azioni notify (facoltativo)",
        "actions_desc": (
            "Per ciò che non è un'entità notify, indicato per nome: un gruppo "
            "dichiarato in `configuration.yaml` (`notify.famiglia`) o un "
            "telefono su un Home Assistant meno recente "
            "(`notify.mobile_app_mio_telefono`). Ognuna riceve anche `tag` e "
            "`channel`."
        ),
        "legacy_section": "Impostazione precedente",
        "devices": "Dispositivi mobili (obsoleto)",
        "devices_desc": (
            "Vengono ancora avvisati, affinché un'automazione creata con una "
            "versione precedente continui a funzionare. Scegliete i telefoni "
            "nei destinatari qui sopra, poi svuotate questo elenco: un "
            "telefono sostituito è qui un nuovo dispositivo, e questo "
            "selettore sparirà in una versione successiva."
        ),
        "missing": (
            "Questi destinatari non esistono più in Home Assistant e non "
            "vengono più avvisati: {missing}. Modificate questa automazione "
            "e scegliete di nuovo i destinatari."
        ),
    },
    "nl": {
        "targets": "Ontvangers",
        "targets_desc": (
            "Wie de meldingen ontvangt: een telefoon met de Home Assistant-"
            "app, een meldingsgroep (de helper 'Groep') of elke andere "
            "notify-entiteit. Een groep wordt uitgeklapt in zijn leden: een "
            "vervangen telefoon wijzigt u dus één keer, in de groep. Een "
            "telefoon krijgt nog steeds `tag` en `channel`, zodat een nieuwe "
            "melding de vorige vervangt; de andere entiteiten krijgen de "
            "titel en het bericht. Telefoons verschijnen vanaf Home Assistant "
            "2026.5."
        ),
        "actions": "Notify-acties (optioneel)",
        "actions_desc": (
            "Voor wat geen notify-entiteit is, op naam ingevoerd: een groep "
            "uit `configuration.yaml` (`notify.familie`) of een telefoon op "
            "een oudere Home Assistant (`notify.mobile_app_mijn_telefoon`). "
            "Elke actie krijgt ook `tag` en `channel`."
        ),
        "legacy_section": "Vroegere instelling",
        "devices": "Mobiele apparaten (verouderd)",
        "devices_desc": (
            "Krijgen nog steeds meldingen, zodat een automatisering die met "
            "een eerdere versie is gemaakt blijft werken. Kies uw telefoons "
            "bij de ontvangers hierboven en maak daarna deze lijst leeg: een "
            "vervangen telefoon is hier een nieuw apparaat, en deze "
            "keuzelijst verdwijnt in een latere versie."
        ),
        "missing": (
            "Deze ontvangers bestaan niet meer in Home Assistant en krijgen "
            "geen meldingen meer: {missing}. Bewerk deze automatisering en "
            "kies uw ontvangers opnieuw."
        ),
    },
    "pl": {
        "targets": "Odbiorcy",
        "targets_desc": (
            "Kto otrzymuje powiadomienia: telefon z aplikacją Home Assistant, "
            "grupa powiadomień (pomocnik „Grupa”) lub dowolna inna encja "
            "notify. Grupa jest rozwijana na swoich członków, więc wymieniony "
            "telefon zmienia się tylko raz, w grupie. Telefon nadal otrzymuje "
            "`tag` i `channel`, dzięki czemu nowy alert zastępuje poprzedni; "
            "pozostałe encje otrzymują tytuł i treść. Telefony są widoczne od "
            "Home Assistant 2026.5."
        ),
        "actions": "Akcje notify (opcjonalnie)",
        "actions_desc": (
            "Dla tego, co nie jest encją notify, wpisane z nazwy: grupa "
            "zadeklarowana w `configuration.yaml` (`notify.rodzina`) albo "
            "telefon w starszym Home Assistant "
            "(`notify.mobile_app_moj_telefon`). Każda otrzymuje również `tag` "
            "i `channel`."
        ),
        "legacy_section": "Poprzednie ustawienie",
        "devices": "Urządzenia mobilne (przestarzałe)",
        "devices_desc": (
            "Nadal są powiadamiane, aby automatyzacja utworzona we "
            "wcześniejszej wersji dalej działała. Wybierz telefony w "
            "odbiorcach powyżej, a potem opróżnij tę listę: wymieniony "
            "telefon jest tu nowym urządzeniem, a ten selektor zniknie w "
            "jednej z kolejnych wersji."
        ),
        "missing": (
            "Ci odbiorcy nie istnieją już w Home Assistant i nie są już "
            "powiadamiani: {missing}. Edytuj tę automatyzację i wybierz "
            "odbiorców ponownie."
        ),
    },
    "pt": {
        "targets": "Destinatários",
        "targets_desc": (
            "Quem recebe as notificações: um telemóvel com a aplicação Home "
            "Assistant, um grupo de notificação (o auxiliar «Grupo») ou "
            "qualquer outra entidade notify. Um grupo é desdobrado nos seus "
            "membros: um telemóvel substituído muda-se assim uma só vez, no "
            "grupo. Um telemóvel continua a receber `tag` e `channel`, pelo "
            "que um novo alerta substitui o anterior; as outras entidades "
            "recebem o título e a mensagem. Os telemóveis aparecem a partir "
            "do Home Assistant 2026.5."
        ),
        "actions": "Ações notify (opcional)",
        "actions_desc": (
            "Para o que não é uma entidade notify, escrito pelo nome: um "
            "grupo declarado em `configuration.yaml` (`notify.familia`) ou um "
            "telemóvel num Home Assistant mais antigo "
            "(`notify.mobile_app_meu_telemovel`). Cada uma recebe também "
            "`tag` e `channel`."
        ),
        "legacy_section": "Definição anterior",
        "devices": "Telemóveis (obsoleto)",
        "devices_desc": (
            "Continuam a ser notificados, para que uma automatização criada "
            "com uma versão anterior continue a funcionar. Escolha os "
            "telemóveis nos destinatários acima e depois esvazie esta lista: "
            "um telemóvel substituído é aqui um novo aparelho, e este seletor "
            "desaparecerá numa versão posterior."
        ),
        "missing": (
            "Estes destinatários já não existem no Home Assistant e "
            "deixaram de ser notificados: {missing}. Edite esta "
            "automatização e escolha de novo os destinatários."
        ),
    },
}


def notify_inputs(lang: str) -> str:
    """The inputs choosing the recipients, for the notification section."""
    s = NOTIFY_STRINGS[lang]
    return f"""\
        notify_targets:
          name: {s["targets"]}
          description: >
            {s["targets_desc"]}
          default: []
          selector:
            entity:
              domain: notify
              multiple: true
        notify_actions:
          name: {s["actions"]}
          description: >
            {s["actions_desc"]}
          default: []
          selector:
            text:
              multiple: true"""


def notify_legacy_section(lang: str) -> str:
    """The folded section keeping the deprecated device picker."""
    s = NOTIFY_STRINGS[lang]
    return f"""\
    legacy_section:
      name: {s["legacy_section"]}
      icon: mdi:history
      collapsed: true
      input:
        notify_devices:
          name: {s["devices"]}
          description: >
            {s["devices_desc"]}
          default: []
          selector:
            device:
              integration: mobile_app
              multiple: true
"""
