#!/usr/bin/env python3
"""Generate the reef maintenance blueprint in the eight supported languages.

Usage, from the repository root::

    python3 scripts/gen_blueprints.py
    python3 scripts/check_blueprints.py

Home Assistant blueprints have no i18n mechanism: one file per language, each
imported separately. Writing them by hand means eight copies of the same 200
lines of Jinja drifting apart, so only the translatable strings live here and
the logic exists once.

Edit STRINGS and BODY below, never the generated YAML.
"""

from __future__ import annotations

import sys
from pathlib import Path

import gen_heater_test
import gen_relay_watch
from blueprint_lib import (
    NOTIFY_VARIABLES,
    notify_inputs,
    notify_legacy_section,
    notify_plan,
    notify_send,
)

VERSION = "1.4.0"
REPO = "https://github.com/Elwinmage/ha-reef-blueprints"
OUT = Path("blueprints/automation")

LANGS = ["en", "fr", "de", "es", "it", "nl", "pl", "pt"]

# ---------------------------------------------------------------------------
# Logic, shared by every language.
#
# Two checks, deliberately built on different foundations:
#
#   * Maintenance uses the `reef_role` attribute, so any integration that
#     publishes the contract is covered without touching this file.
#
#   * Reachability cannot: Home Assistant drops extra_state_attributes from an
#     unavailable entity, so `reef_role` vanishes exactly when the device goes
#     offline. It therefore works from a device list the user picks, which is
#     also why there is no "exclude" selector -- you choose what to watch.
#
# Notification throttling:
#
#   * Maintenance alerts are gated by a modulo check on local clock time so
#     they fire only once per `reminder_hours`-wide window. The windows are
#     counted from the daily start time and there is none before it: hours
#     0, 4, 8, 12, 16, 20 for a 4-hour interval and the default start, hours
#     8, 12, 16, 20 for a start at 08:00.
#
#   * Unreachable alerts are sent every run (fast detection) but carry
#     `alert_once: true` so Android does not re-buzz after the first
#     delivery.  iOS silently replaces the notification via the existing
#     `tag`, so neither platform spams the user.
#
# Who is notified, and how, is shared with the other blueprints: see
# blueprint_lib.py. The formatted emails come on top of it, and an email
# recipient that is also one of the general recipients gets the formatted
# email of an alert in place of its plain message, never both.
# ---------------------------------------------------------------------------

BODY = """
trigger:
  - platform: time_pattern
    minutes: "/5"

variables:
NOTIFY_VARIABLES
  notify_maintenance: !input notify_maintenance
  maintenance_respect_switch: !input maintenance_respect_switch
  reminder_hours: !input reminder_hours
  notify_unavailable: !input notify_unavailable
  watched_devices: !input watched_devices
  start_time: !input start_time
  notify_email: !input notify_email
  notify_unreachable_email: !input notify_unreachable_email
  email_entity: !input email_entity
  email_base_url: !input email_base_url
  # The shared contract. Every integration of the ecosystem tags its
  # maintenance buttons with a reef_role starting with this prefix.
  role_maintenance_prefix: "maint_"

action:
  - alias: "Build the alerts list"
    variables:
      alerts: >
        {%- set ns = namespace(items=[]) -%}

        {#- The day of the reminders runs from start_time to midnight:
            nothing before start_time, then one reminder every
            reminder_hours, counted again from start_time the next day so
            an interval that does not divide 24 hours does not drift.
            The checks run on the five-minute grid, so the start is moved
            to the next check; for a start in the last minutes of the day
            that check is midnight. A five-minute window then holds one /5
            tick on an ordinary day (seconds are ignored). With the default
            00:00 this is the schedule there was before start_time. -#}
        {%- set anchor_parts = start_time.split(':') -%}
        {%- set anchor_minutes = (anchor_parts[0] | int) * 60
                                 + (anchor_parts[1] | int) -%}
        {%- set first_check = (((anchor_minutes + 4) // 5) * 5) % 1440 -%}
        {%- set clock = now() -%}
        {%- set minutes_of_day = clock.hour * 60 + clock.minute -%}
        {%- set elapsed_minutes = minutes_of_day - first_check -%}
        {%- set maint_window = elapsed_minutes >= 0
                               and (elapsed_minutes
                                    % ((reminder_hours | int) * 60)) < 5 -%}

        {#- 1) Maintenance overdue -- gated by maint_window so the user
            is not buzzed every five minutes.
            Scans the button domain only: a maintenance task is always a
            button, and iterating one domain instead of the whole state
            machine keeps this cheap at every run. -#}
        {%- if notify_maintenance and maint_window -%}
          {%- for e in states.button -%}
            {%- set role = e.attributes.get('reef_role') or '' -%}
            {%- if role.startswith(role_maintenance_prefix) -%}
              {#- Per-task opt-out: the button mirrors its companion notify
                  switch in the `notify` attribute. A missing attribute is
                  treated as enabled, so an older integration still works. -#}
              {%- set notify_flag = e.attributes.get('notify') -%}
              {%- set muted = maintenance_respect_switch and notify_flag is false -%}
              {%- set dl = e.attributes.get('days_left') -%}
              {%- if dl is number and dl <= 0 and not muted -%}
                {%- set d = device_id(e.entity_id) -%}
                {%- set dname = (d and (device_attr(d, 'name_by_user')
                                        or device_attr(d, 'name')))
                                or e.entity_id -%}
                {%- set ns.items = ns.items + [{
                  'type': 'maintenance',
                  'device': dname,
                  'message': MSG_OVERDUE,
                  'name': e.attributes.get('friendly_name') or e.entity_id,
                  'entity_id': e.entity_id,
                  'days_left': dl,
                }] -%}
              {%- endif -%}
            {%- endif -%}
          {%- endfor -%}
        {%- endif -%}

        {#- 2) Unreachable devices: every entity of a watched device is
            unavailable. Driven by the picked list rather than by reef_role,
            which an unavailable entity no longer exposes.
            Checked every run for fast detection; alert_once in the
            notification data prevents repeated buzzing. -#}
        {%- if notify_unavailable -%}
          {%- for d in watched_devices -%}
            {%- set dents = device_entities(d) -%}
            {%- set total = dents | count -%}
            {%- set unav = dents | select('is_state', 'unavailable') | list | count -%}
            {%- if total > 0 and unav == total -%}
              {%- set ns.items = ns.items + [{
                'type': 'unreachable',
                'device_id': d,
                'device': device_attr(d, 'name_by_user')
                          or device_attr(d, 'name') or d,
                'message': MSG_UNREACHABLE,
              }] -%}
            {%- endif -%}
          {%- endfor -%}
        {%- endif -%}

        {{ ns.items }}

  - alias: "Resolve the email recipients"
    variables:
      # Resolved before the two deliveries run side by side, which share no
      # variable: the formatted emails go to these entities, and the plain
      # notifications leave them out.
      smtp_recipients: >-
        {%- set ns = namespace(items=[]) -%}
        {%- set selected = [email_entity] if email_entity is string else email_entity -%}
        {%- if (notify_email or (notify_unavailable and notify_unreachable_email))
              and selected is sequence
              and config_entry_id is defined and config_entry_attr is defined -%}
          {%- set available = states.notify | map(attribute='entity_id') | list -%}
          {%- for entity in selected | unique | list -%}
            {%- if entity in available -%}
              {%- set entry_id = config_entry_id(entity) -%}
              {%- if entry_id and config_entry_attr(entry_id, 'domain') == 'smtp' -%}
                {%- set ns.items = ns.items + [entity] -%}
              {%- endif -%}
            {%- endif -%}
          {%- endfor -%}
        {%- endif -%}
        {{ ns.items }}

  - alias: "Deliver notifications independently"
    parallel:
      - sequence:
          - alias: "Notify for each alert"
            if:
              - "{{ alerts | length > 0 }}"
            then:
NOTIFY_PLAN
              - repeat:
                  for_each: "{{ alerts }}"
                  sequence:
                    - variables:
                        title: "TITLE_PREFIX{{ repeat.item.device }}"
                        message: "{{ repeat.item.message }}"
                        # Unique tag per (device, alert type) so a new notification
                        # replaces the previous one instead of stacking.
                        notif_tag: "reef_{{ repeat.item.device }}_{{ repeat.item.type }}"
                        # Decides the alert_once flag when the alert is sent.
                        alert_type: "{{ repeat.item.type }}"
                        # An email recipient that is also a general recipient,
                        # picked directly or found inside a group, gets the
                        # formatted email of this kind of alert when that
                        # email is enabled, not the plain message as well.
                        plain_entities: >-
                          {%- set formatted = notify_email
                                if repeat.item.type == 'maintenance'
                                else notify_unreachable_email -%}
                          {{ notify_plan.entities
                             | reject('in', smtp_recipients if formatted else [])
                             | list }}
NOTIFY_SEND
      - sequence:
          - alias: "Send the formatted emails"
            if:
              - "{{ smtp_recipients | length > 0 }}"
            then:
              - variables:
                  maint_tasks: >-
                    {{ alerts | selectattr('type', 'eq', 'maintenance') | list }}
              - parallel:
                  - sequence:
                      - if:
                          - "{{ smtp_recipients | length > 0 and notify_email and maint_tasks | length > 0 }}"
                        then:
                          - variables:
                              digest_text: >-
                                {%- set due_today = maint_tasks | selectattr('days_left', 'eq', 0) | list | count -%}
                                {%- set overdue = maint_tasks | selectattr('days_left', 'lt', 0) | list | count -%}
                                {%- set ns = namespace(lines=[]) -%}
                                {%- for t in maint_tasks -%}
                                  {%- set status = MSG_EMAIL_STATUS_DUE if t.days_left == 0 else MSG_EMAIL_STATUS_OVERDUE.replace('{days}', (-t.days_left) | string) -%}
                                  {%- set ns.lines = ns.lines + ['• ' ~ t.name ~ ' (' ~ t.device ~ ') — ' ~ status] -%}
                                {%- endfor -%}
                                {{ MSG_EMAIL_TITLE }}

                                {{ MSG_EMAIL_DUE_OVERDUE }}

                                {{ ns.lines | join('\\n') }}

                                {{ MSG_EMAIL_INTRO }}
                                {%- set base = email_base_url | trim -%}
                                {% if base.startswith('https://') or base.startswith('http://') %}
                                {{ MSG_EMAIL_OPEN_TASK }}: {{ base }}
                                {% endif %}
                              digest_html: >-
                                {%- set due_today = maint_tasks | selectattr('days_left', 'eq', 0) | list | count -%}
                                {%- set overdue = maint_tasks | selectattr('days_left', 'lt', 0) | list | count -%}
                                {%- set base = email_base_url | trim -%}
                                {%- if not (base.startswith('https://') or base.startswith('http://')) -%}
                                  {%- set base = '' -%}
                                {%- endif -%}
                                <div style="margin:0;padding:24px;background-color:#f1f5f9;font-family:Arial,sans-serif;color:#0f172a;color-scheme:light;forced-color-adjust:none;">
                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" bgcolor="#ffffff" style="max-width:640px;margin:0 auto;border-collapse:separate;background-color:#ffffff;border:1px solid #fde68a;border-radius:14px;">
                                <tr>
                                <td style="padding:24px;border-left:4px solid #d97706;">
                                <div style="font-size:13px;line-height:20px;color:#b45309;font-weight:bold;text-transform:uppercase;letter-spacing:1px;">{{ MSG_EMAIL_EYEBROW }}</div>
                                <div style="margin-top:12px;font-size:18px;line-height:26px;font-weight:bold;color:#0f172a;">{{ MSG_EMAIL_TITLE }}</div>
                                <div style="margin-top:8px;font-size:32px;line-height:40px;font-weight:bold;color:#0f172a;">{{ maint_tasks | length }}</div>
                                <div style="margin-top:4px;font-size:15px;line-height:23px;color:#475569;">{{ MSG_EMAIL_TASKS_LABEL }}</div>
                                <div style="margin-top:8px;font-size:15px;line-height:23px;color:#475569;">{{ MSG_EMAIL_DUE_OVERDUE }}</div>
                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top:24px;background-color:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;">
                                <tr>
                                <td valign="top" style="padding:14px;font-size:12px;line-height:18px;color:#64748b;">{{ MSG_EMAIL_REPORT_DATE | upper }}<br>
                                <span style="font-size:15px;line-height:22px;font-weight:bold;color:#0f172a;">{{ now().strftime("%Y-%m-%d") }}</span>
                                <br>
                                <span style="font-size:12px;line-height:18px;color:#64748b;">{{ now().strftime("%H:%M") }}</span>
                                </td>
                                </tr>
                                </table>
                                {%- for t in maint_tasks %}<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top:12px;table-layout:fixed;">
                                <tr>
                                <td width="100%" valign="top" style="padding:14px;border:1px solid #e2e8f0;border-top:4px solid {% if t.days_left < 0 %}#dc2626{% else %}#d97706{% endif %};border-radius:8px;background-color:#ffffff;">
                                <div style="font-size:15px;line-height:22px;font-weight:bold;color:#0f172a;">{{ t.name | e }}</div>
                                <div style="margin-top:4px;font-size:12px;line-height:18px;color:#64748b;">{{ t.device | e }}</div>
                                <div style="margin-top:8px;font-size:12px;line-height:18px;font-weight:bold;color:{% if t.days_left < 0 %}#dc2626{% else %}#b45309{% endif %};">{% if t.days_left < 0 %}{{ MSG_EMAIL_STATUS_OVERDUE.replace('{days}', (-t.days_left) | string) }}{% else %}{{ MSG_EMAIL_STATUS_DUE }}{% endif %}</div>
                                </td></tr>
                                </table>{% endfor %}
                                <div style="margin-top:28px;font-size:15px;line-height:22px;font-weight:bold;color:#0f172a;">{{ MSG_EMAIL_ROUTINE_TITLE }}</div>
                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top:12px;table-layout:fixed;">
                                <tr>
                                <td width="32%" valign="top" style="padding:12px 8px;border-top:4px solid #d97706;background-color:#fffbeb;font-size:12px;line-height:18px;color:#64748b;">
                                <b style="color:#b45309;">1 &nbsp; {{ MSG_EMAIL_STEP_DUE }}</b>
                                <br>{{ MSG_EMAIL_STEP_DUE_DESC }}</td>
                                <td width="2%" align="center" style="font-size:16px;color:#94a3b8;">&rarr;</td>
                                <td width="32%" valign="top" style="padding:12px 8px;border-top:4px solid #2563eb;background-color:#eff6ff;font-size:12px;line-height:18px;color:#64748b;">
                                <b style="color:#1d4ed8;">2 &nbsp; {{ MSG_EMAIL_STEP_COMPLETE }}</b>
                                <br>{{ MSG_EMAIL_STEP_COMPLETE_DESC }}</td>
                                <td width="2%" align="center" style="font-size:16px;color:#94a3b8;">&rarr;</td>
                                <td width="32%" valign="top" style="padding:12px 8px;border-top:4px solid #15803d;background-color:#f0fdf4;font-size:12px;line-height:18px;color:#64748b;">
                                <b style="color:#15803d;">3 &nbsp; {{ MSG_EMAIL_STEP_RESET }}</b>
                                <br>{{ MSG_EMAIL_STEP_RESET_DESC }}</td>
                                </tr>
                                </table>
                                <div style="margin-top:22px;font-size:15px;line-height:22px;color:#475569;">{{ MSG_EMAIL_INTRO }}</div>
                                {% if base %}<table role="presentation" cellspacing="0" cellpadding="0" align="center" style="margin:24px auto 0;">
                                <tr><td bgcolor="#245b80" align="center" style="padding:12px 18px;border-radius:8px;">
                                <a href="{{ base | e }}" style="display:inline-block;color:#ffffff !important;-webkit-text-fill-color:#ffffff !important;text-decoration:none;font-weight:bold;font-size:14px;"><font color="#ffffff">{{ MSG_EMAIL_OPEN_TASK }}</font></a>
                                </td></tr></table>{% endif %}
                                </td>
                                </tr>
                                </table>
                                </div>
                          - repeat:
                              for_each: "{{ smtp_recipients }}"
                              sequence:
                                - service: smtp.send_message
                                  continue_on_error: true
                                  target:
                                    entity_id: "{{ repeat.item }}"
                                  data:
                                    title: >-
                                      TITLE_PREFIX{{ MSG_EMAIL_TITLE }}
                                    message: "{{ digest_text }}"
                                    html: "{{ digest_html }}"
                  - sequence:
                      - alias: "Send new unreachable-device emails"
                        if:
                          - >-
                            {{ notify_unavailable and notify_unreachable_email
                               and smtp_recipients | length > 0 and trigger is defined
                               and trigger.platform | default('') == 'time_pattern' }}
                        then:
                          - variables:
                              new_outages: >-
                                {#- Use half-open UTC five-minute ranges. The previous
                                    run's snapshot of last_triggered is rounded to
                                    the same tick boundary as trigger.now. A change
                                    exactly on the current boundary is eligible at
                                    the NEXT tick, never both. Missed ticks extend the
                                    range from the previous started run. No helper
                                    stores a durable per-device history: after HA
                                    restarts and synthesizes unavailable states an
                                    existing outage may be reported again. -#}
                                {%- set previous = as_timestamp(this.attributes.last_triggered | default(none), 0)
                                    if this is defined and this is not none else 0 -%}
                                {%- set lower = (previous // 300) * 300 -%}
                                {%- set upper = (as_timestamp(trigger.now) // 300) * 300 -%}
                                {%- set ns = namespace(items=[]) -%}
                                {%- for alert in alerts | selectattr('type', 'eq', 'unreachable') | unique(attribute='device_id') -%}
                                  {%- set dents = device_entities(alert.device_id) -%}
                                  {%- if dents | count > 0 and (dents | select('is_state', 'unavailable') | list | count) == dents | count -%}
                                    {%- set latest = namespace(at=0) -%}
                                    {%- for eid in dents -%}
                                      {%- set entity = states[eid] -%}
                                      {%- if entity is not none and entity is defined -%}
                                        {%- set latest.at = [latest.at, as_timestamp(entity.last_changed, 0)] | max -%}
                                      {%- endif -%}
                                    {%- endfor -%}
                                    {%- if latest.at > 0 and lower <= latest.at < upper -%}
                                      {%- set ns.items = ns.items + [alert] -%}
                                    {%- endif -%}
                                  {%- endif -%}
                                {%- endfor -%}
                                {{ ns.items }}
                          - if:
                              - "{{ new_outages | length > 0 }}"
                            then:
                              - variables:
                                  outage_text: |-
                                    {{ MSG_OUTAGE_EYEBROW }} — {{ MSG_OUTAGE_TITLE }}
                                    {{ MSG_OUTAGE_COUNT }}: {{ new_outages | length }}
                                    {{ MSG_OUTAGE_DETECTED }}: {{ trigger.now.strftime("%Y-%m-%d %H:%M") }}

                                    {% for alert in new_outages -%}
                                    • {{ alert.device }} — {{ MSG_OUTAGE_STATUS }}
                                    {% endfor %}
                                    {{ MSG_OUTAGE_ACTION }}
                                    {{ MSG_OUTAGE_INTRO }}
                                  outage_html: >-
                                    <div style="margin:0;padding:16px 10px;background-color:#f4f5f7;font-family:Arial,sans-serif;color:#1f2937;">
                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" bgcolor="#ffffff" style="max-width:610px;margin:0 auto;border:1px solid #e5babb;border-radius:12px;background-color:#ffffff;border-collapse:separate;">
                                    <tr><td bgcolor="#991b1b" style="padding:22px 24px;background-color:#991b1b;border-radius:11px 11px 0 0;color:#ffffff;">
                                    <div style="font-size:12px;line-height:18px;font-weight:bold;text-transform:uppercase;letter-spacing:1.5px;color:#ffe4e6;">{{ MSG_OUTAGE_EYEBROW }}</div>
                                    <div style="margin-top:6px;font-size:24px;line-height:30px;font-weight:bold;color:#ffffff;">{{ MSG_OUTAGE_TITLE }}</div>
                                    </td></tr>
                                    <tr><td style="padding:20px 24px 24px;">
                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="table-layout:fixed;">
                                    <tr><td width="46%" valign="top" style="padding-right:8px;">
                                    <div style="font-size:13px;line-height:18px;color:#475569;">{{ MSG_OUTAGE_COUNT }}</div>
                                    <div style="margin-top:4px;font-size:28px;line-height:32px;font-weight:bold;color:#b91c1c;">{{ new_outages | length }}</div>
                                    </td><td valign="top">
                                    <div style="font-size:13px;line-height:18px;color:#475569;">{{ MSG_OUTAGE_DETECTED }}</div>
                                    <div style="margin-top:6px;font-size:16px;line-height:23px;font-weight:bold;color:#1f2937;">{{ trigger.now.strftime("%Y-%m-%d %H:%M") }}</div>
                                    </td></tr></table>
                                    {% for alert in new_outages %}
                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" bgcolor="#fff1f2" style="margin-top:14px;table-layout:fixed;background-color:#fff1f2;border-radius:6px;">
                                    <tr><td style="padding:14px 16px;border-left:4px solid #dc2626;overflow-wrap:anywhere;word-break:break-word;">
                                    <div style="font-size:16px;line-height:22px;font-weight:bold;color:#1f2937;">{{ alert.device | e }}</div>
                                    <div style="margin-top:4px;font-size:14px;line-height:20px;font-weight:bold;color:#b91c1c;">{{ MSG_OUTAGE_STATUS }}</div>
                                    </td></tr></table>
                                    {% endfor %}
                                    <div style="margin-top:22px;font-size:16px;line-height:22px;font-weight:bold;color:#991b1b;">{{ MSG_OUTAGE_ACTION }}</div>
                                    <div style="margin-top:5px;font-size:15px;line-height:22px;color:#374151;">{{ MSG_OUTAGE_INTRO }}</div>
                                    </td></tr></table></div>
                              - repeat:
                                  for_each: "{{ smtp_recipients }}"
                                  sequence:
                                    - service: smtp.send_message
                                      continue_on_error: true
                                      target:
                                        entity_id: "{{ repeat.item }}"
                                      data:
                                        title: >-
                                          TITLE_PREFIX{{ MSG_OUTAGE_TITLE }}
                                        message: "{{ outage_text }}"
                                        html: "{{ outage_html }}"
"""

# ---------------------------------------------------------------------------
# Translations
# ---------------------------------------------------------------------------

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "name": "Reef maintenance watch",
        "description": (
            "Receive notifications when aquarium maintenance tasks become due or overdue, or when monitored devices become unreachable.\n\n"
            "Maintenance tasks are automatically discovered across compatible ReefTech integrations. No manual task selection is required.\n\n"
            "Choose your notification preferences, reminder schedule, and the devices you wish to monitor below."
        ),
        "notify_section": "Notification targets",
        "notify_channel": "Android channel (optional)",
        "notify_channel_desc": (
            "Group Android notifications in a named channel so you can customize their sound and "
            "priority on the device. Leave empty for the default channel. This setting does not "
            "affect iOS devices."
        ),
        "maintenance_section": "Maintenance reminders",
        "notify_maintenance": "Enable maintenance reminders",
        "notify_maintenance_desc": "Automatically notify you when maintenance tasks are due or overdue.",
        "respect_switch": "Respect individual task notification settings",
        "respect_switch_desc": "Skip maintenance tasks whose individual notifications have been turned off.",
        "reminder_hours": "Reminder interval (hours)",
        "reminder_hours_desc": (
            "How often to repeat maintenance reminders. Set to 24 hours for one reminder per day."
        ),
        "unreachable_section": "Unreachable devices",
        "notify_unavailable": "Enable unreachable-device notifications",
        "notify_unavailable_desc": (
            "Monitor devices and send notifications through your selected delivery channels."
        ),
        "watched_devices": "Devices to monitor",
        "watched_devices_desc": (
            "A device is reported unreachable when all its entities are unavailable. Select the "
            "devices to monitor. Leave empty to disable device monitoring."
        ),
        "msg_overdue": "Maintenance overdue by {days} days: {task}",
        "msg_due_today": "Maintenance due today: {task}",
        "msg_unreachable": "Device unreachable",
        "title_prefix": "Reef — ",
        "start_time": "Daily start time",
        "start_time_desc": (
            "Time of the first maintenance reminder each day. No reminder is "
            "sent before it; the next ones follow at the reminder interval "
            "until midnight. Checks run every five minutes, so a start time "
            "of 6:02 AM will send the reminder at 6:05 AM."
        ),
        "notify_email": "Send email notifications",
        "notify_email_desc": (
            "Send a summary of all due and overdue maintenance tasks by email at each scheduled "
            "reminder."
        ),
        "email_entity": "Email recipients",
        "email_entity_desc": (
            "Choose one or more SMTP recipients for formatted emails. "
            "Requires Home Assistant 2026.8 or later. Leave empty to skip "
            "formatted emails. A recipient also picked above, directly or "
            "through a group, gets the formatted email in place of the plain "
            "message, never both."
        ),
        "email_base_url": "Maintenance dashboard URL (optional)",
        "email_base_url_desc": (
            "Enter the full URL of your aquarium maintenance dashboard to include a direct link "
            "in the email. Use an address accessible from your email device. Leave empty for no "
            "link."
        ),
        "email_eyebrow": "Reef Maintenance",
        "email_title": "Maintenance Due",
        "email_tasks_label": "Tasks needing attention",
        "email_due_overdue": "{due_today} due today, {overdue} overdue",
        "email_intro": (
            "Complete each task, then press its button in Home Assistant to reset the"
            " timer."
        ),
        "email_status_due": "Due today",
        "email_status_overdue": "Days overdue: {days}",
        "email_open_task": "Open Maintenance Dashboard",
        "email_report_date": "Report date",
        "email_routine_title": "Routine",
        "email_step_due": "DUE",
        "email_step_due_desc": "A task is due or overdue",
        "email_step_complete": "COMPLETE",
        "email_step_complete_desc": "Perform the maintenance",
        "email_step_reset": "RESET",
        "email_step_reset_desc": "Press the task button in Home Assistant",
        "notify_unreachable_email": "Send email notifications",
        "notify_unreachable_email_desc": (
            "Email the selected recipients when monitored devices become newly unreachable. "
            "Existing outages may alert again after a Home Assistant restart."
        ),
        "outage_eyebrow": "Reef Monitoring",
        "outage_title": "Device Communication Fault",
        "outage_count": "Affected devices",
        "outage_detected": "Detected",
        "outage_status": "Communication lost",
        "outage_action": "Action required",
        "outage_intro": "Check the affected equipment, its power supply, and network connectivity.",
    },
    "fr": {
        "name": "Surveillance maintenance récif",
        "description": (
            "Recevez des notifications lorsque des tâches d’entretien de l’aquarium sont à faire ou en retard, ou lorsque des appareils surveillés deviennent injoignables.\n\n"
            "Les tâches d’entretien sont détectées automatiquement dans les intégrations ReefTech compatibles. Aucune sélection manuelle des tâches n’est nécessaire.\n\n"
            "Choisissez ci-dessous vos préférences de notification, la fréquence des rappels et les appareils à surveiller."
        ),
        "notify_section": "Destinataires des notifications",
        "notify_channel": "Canal Android (optionnel)",
        "notify_channel_desc": (
            "Regroupez les notifications Android dans un canal nommé pour personnaliser leur son "
            "et leur priorité sur l’appareil. Laissez vide pour utiliser le canal par défaut. Ce "
            "réglage n’affecte pas iOS."
        ),
        "maintenance_section": "Rappels d’entretien",
        "notify_maintenance": "Activer les rappels d’entretien",
        "notify_maintenance_desc": (
            "Vous avertit automatiquement lorsque des tâches d’entretien sont à faire ou en "
            "retard."
        ),
        "respect_switch": "Respecter les réglages de notification de chaque tâche",
        "respect_switch_desc": (
            "Ignorer les tâches d’entretien dont les notifications individuelles sont "
            "désactivées."
        ),
        "reminder_hours": "Intervalle de rappel (heures)",
        "reminder_hours_desc": "Fréquence des rappels d’entretien. Choisissez 24 heures pour un rappel par jour.",
        "unreachable_section": "Appareils injoignables",
        "notify_unavailable": "Activer les notifications d’appareils injoignables",
        "notify_unavailable_desc": (
            "Surveille les appareils et envoie des notifications via les canaux de votre choix."
        ),
        "watched_devices": "Appareils à surveiller",
        "watched_devices_desc": (
            "Un appareil est signalé comme injoignable lorsque toutes ses entités sont "
            "indisponibles. Sélectionnez les appareils à surveiller. Laissez vide pour désactiver "
            "la surveillance."
        ),
        "msg_overdue": "Entretien en retard de {days} jours : {task}",
        "msg_due_today": "Entretien à faire aujourd'hui : {task}",
        "msg_unreachable": "Appareil injoignable",
        "title_prefix": "Récif — ",
        "start_time": "Heure de début quotidienne",
        "start_time_desc": (
            "Heure du premier rappel d’entretien de la journée. Aucun rappel "
            "n’est envoyé avant ; les suivants se succèdent selon "
            "l’intervalle de rappel jusqu’à minuit. Les vérifications ont "
            "lieu toutes les cinq minutes. Si vous choisissez 6 h 02, le "
            "rappel sera envoyé à 6 h 05."
        ),
        "notify_email": "Envoyer des notifications par e-mail",
        "notify_email_desc": (
            "Envoyer un récapitulatif des tâches d’entretien à faire ou en retard par e-mail à "
            "chaque rappel programmé."
        ),
        "email_entity": "Destinataires des e-mails",
        "email_entity_desc": (
            "Choisissez un ou plusieurs destinataires SMTP pour les e-mails "
            "mis en forme. Home Assistant 2026.8 ou ultérieur est requis. "
            "Laissez ce champ vide pour désactiver ces e-mails. Un "
            "destinataire également choisi ci-dessus, directement ou par un "
            "groupe, reçoit l’e-mail mis en forme à la place du message "
            "simple, jamais les deux."
        ),
        "email_base_url": "URL du tableau de bord d’entretien (facultatif)",
        "email_base_url_desc": (
            "Indiquez l’URL complète du tableau de bord d’entretien de votre aquarium pour "
            "inclure un lien direct dans l’e-mail. Utilisez une adresse accessible depuis votre "
            "appareil de messagerie. Laissez vide pour ne pas inclure de lien."
        ),
        "email_eyebrow": "Entretien de l’aquarium récifal",
        "email_title": "Entretien requis",
        "email_tasks_label": "Tâches à effectuer",
        "email_due_overdue": "À faire aujourd’hui : {due_today}, en retard : {overdue}",
        "email_intro": (
            "Effectuez chaque tâche, puis appuyez sur le bouton correspondant dans "
            "Home Assistant pour réinitialiser le minuteur."
        ),
        "email_status_due": "À faire aujourd’hui",
        "email_status_overdue": "Jours de retard : {days}",
        "email_open_task": "Ouvrir le tableau de bord d’entretien",
        "email_report_date": "Date du rapport",
        "email_routine_title": "Étapes",
        "email_step_due": "À FAIRE",
        "email_step_due_desc": "Une tâche est à faire ou en retard",
        "email_step_complete": "EFFECTUER",
        "email_step_complete_desc": "Effectuez l’entretien",
        "email_step_reset": "RÉINITIALISER",
        "email_step_reset_desc": "Appuyez sur le bouton de la tâche dans Home Assistant",
        "notify_unreachable_email": "Envoyer des notifications par e-mail",
        "notify_unreachable_email_desc": (
            "Envoyer un e-mail aux destinataires sélectionnés lorsque des appareils surveillés "
            "deviennent injoignables. Les pannes en cours peuvent déclencher une nouvelle alerte "
            "après un redémarrage de Home Assistant."
        ),
        "outage_eyebrow": "Surveillance de l’aquarium récifal",
        "outage_title": "Défaut de communication avec les appareils",
        "outage_count": "Appareils concernés",
        "outage_detected": "Détection",
        "outage_status": "Communication interrompue",
        "outage_action": "Action requise",
        "outage_intro": (
            "Vérifiez les appareils concernés, leur alimentation électrique et leur connexion "
            "réseau."
        ),
    },
    "de": {
        "name": "Riff-Wartungsüberwachung",
        "description": (
            "Erhalten Sie Benachrichtigungen, wenn Wartungsaufgaben am Aquarium fällig oder überfällig sind oder überwachte Geräte nicht mehr erreichbar sind.\n\n"
            "Wartungsaufgaben werden in kompatiblen ReefTech-Integrationen automatisch erkannt. Eine manuelle Auswahl der Aufgaben ist nicht erforderlich.\n\n"
            "Wählen Sie unten Ihre Benachrichtigungseinstellungen, den Erinnerungszeitplan und die zu überwachenden Geräte."
        ),
        "notify_section": "Benachrichtigungsziele",
        "notify_channel": "Android-Kanal (optional)",
        "notify_channel_desc": (
            "Gruppieren Sie Android-Benachrichtigungen in einem benannten Kanal, um Ton und "
            "Priorität am Gerät anzupassen. Leer lassen für den Standardkanal. Diese Einstellung "
            "hat keinen Einfluss auf iOS."
        ),
        "maintenance_section": "Wartungserinnerungen",
        "notify_maintenance": "Wartungserinnerungen aktivieren",
        "notify_maintenance_desc": (
            "Benachrichtigt Sie automatisch, wenn Wartungsaufgaben fällig oder überfällig sind."
        ),
        "respect_switch": "Benachrichtigungseinstellungen einzelner Aufgaben beachten",
        "respect_switch_desc": (
            "Wartungsaufgaben überspringen, deren individuelle Benachrichtigungen deaktiviert "
            "sind."
        ),
        "reminder_hours": "Erinnerungsintervall (Stunden)",
        "reminder_hours_desc": (
            "Legt fest, wie oft Wartungserinnerungen wiederholt werden. Wählen Sie 24 Stunden für "
            "eine tägliche Erinnerung."
        ),
        "unreachable_section": "Nicht erreichbare Geräte",
        "notify_unavailable": "Benachrichtigungen bei Geräteausfällen aktivieren",
        "notify_unavailable_desc": "Überwacht Geräte und sendet Benachrichtigungen über die ausgewählten Kanäle.",
        "watched_devices": "Zu überwachende Geräte",
        "watched_devices_desc": (
            "Ein Gerät gilt als nicht erreichbar, wenn alle seine Entitäten nicht verfügbar sind. "
            "Wählen Sie die zu überwachenden Geräte. Leer lassen, um die Überwachung zu "
            "deaktivieren."
        ),
        "msg_overdue": "Wartung {days} Tage überfällig: {task}",
        "msg_due_today": "Wartung heute fällig: {task}",
        "msg_unreachable": "Gerät nicht erreichbar",
        "title_prefix": "Riff — ",
        "start_time": "Tägliche Startzeit",
        "start_time_desc": (
            "Uhrzeit der ersten Wartungserinnerung des Tages. Davor wird "
            "keine Erinnerung gesendet; die weiteren folgen im "
            "Erinnerungsintervall bis Mitternacht. Die Prüfung erfolgt alle "
            "fünf Minuten. Bei einer Startzeit von 6:02 Uhr wird die "
            "Erinnerung um 6:05 Uhr gesendet."
        ),
        "notify_email": "E-Mail-Benachrichtigungen senden",
        "notify_email_desc": (
            "Zu jeder geplanten Erinnerung eine E-Mail mit allen fälligen oder überfälligen "
            "Wartungsaufgaben senden."
        ),
        "email_entity": "E-Mail-Empfänger",
        "email_entity_desc": (
            "Wählen Sie einen oder mehrere SMTP-Empfänger für formatierte "
            "E-Mails aus. Erfordert Home Assistant 2026.8 oder neuer. Leer "
            "lassen, um diese E-Mails zu deaktivieren. Ein Empfänger, der "
            "auch oben gewählt ist, direkt oder über eine Gruppe, erhält die "
            "formatierte E-Mail anstelle der einfachen Nachricht, nie beides."
        ),
        "email_base_url": "URL des Wartungsdashboards (optional)",
        "email_base_url_desc": (
            "Geben Sie die vollständige URL Ihres Aquarium-Wartungsdashboards ein, um einen "
            "direkten Link in die E-Mail aufzunehmen. Verwenden Sie eine vom E-Mail-Gerät "
            "erreichbare Adresse. Leer lassen für keinen Link."
        ),
        "email_eyebrow": "Riffaquariumpflege",
        "email_title": "Fällige Wartungsaufgaben",
        "email_tasks_label": "Zu erledigende Aufgaben",
        "email_due_overdue": "{due_today} heute fällig, {overdue} überfällig",
        "email_intro": (
            "Erledigen Sie jede Aufgabe und drücken Sie anschließend die zugehörige "
            "Schaltfläche in Home Assistant, um den Timer zurückzusetzen."
        ),
        "email_status_due": "Heute fällig",
        "email_status_overdue": "Überfällig (Tage): {days}",
        "email_open_task": "Wartungsdashboard öffnen",
        "email_report_date": "Berichtsdatum",
        "email_routine_title": "Ablauf",
        "email_step_due": "FÄLLIG",
        "email_step_due_desc": "Eine Aufgabe ist fällig oder überfällig",
        "email_step_complete": "ERLEDIGEN",
        "email_step_complete_desc": "Führen Sie die Wartung durch",
        "email_step_reset": "ZURÜCKSETZEN",
        "email_step_reset_desc": "Drücken Sie die Aufgabenschaltfläche in Home Assistant",
        "notify_unreachable_email": "E-Mail-Benachrichtigungen senden",
        "notify_unreachable_email_desc": (
            "Eine E-Mail an die ausgewählten Empfänger senden, wenn überwachte Geräte nicht mehr "
            "erreichbar sind. Bestehende Ausfälle können nach einem Neustart von Home Assistant "
            "erneut gemeldet werden."
        ),
        "outage_eyebrow": "Riffaquariumüberwachung",
        "outage_title": "Kommunikationsstörung mit Geräten",
        "outage_count": "Betroffene Geräte",
        "outage_detected": "Erkannt am",
        "outage_status": "Verbindung unterbrochen",
        "outage_action": "Handlung erforderlich",
        "outage_intro": (
            "Überprüfen Sie die betroffenen Geräte, ihre Stromversorgung und ihre "
            "Netzwerkverbindung."
        ),
    },
    "es": {
        "name": "Vigilancia de mantenimiento del arrecife",
        "description": (
            "Recibe notificaciones cuando las tareas de mantenimiento del acuario estén pendientes o atrasadas, o cuando los dispositivos supervisados dejen de estar accesibles.\n\n"
            "Las tareas de mantenimiento se detectan automáticamente en las integraciones ReefTech compatibles. No es necesario seleccionar las tareas manualmente.\n\n"
            "Elige tus preferencias de notificación, el horario de recordatorios y los dispositivos que quieras supervisar."
        ),
        "notify_section": "Destinatarios de las notificaciones",
        "notify_channel": "Canal de Android (opcional)",
        "notify_channel_desc": (
            "Agrupa las notificaciones de Android en un canal con nombre para personalizar su "
            "sonido y prioridad en el dispositivo. Déjalo vacío para usar el canal "
            "predeterminado. No afecta a iOS."
        ),
        "maintenance_section": "Recordatorios de mantenimiento",
        "notify_maintenance": "Activar recordatorios de mantenimiento",
        "notify_maintenance_desc": (
            "Te avisa automáticamente cuando las tareas de mantenimiento estén pendientes o "
            "atrasadas."
        ),
        "respect_switch": "Respetar los ajustes de notificación de cada tarea",
        "respect_switch_desc": (
            "Omite las tareas de mantenimiento cuyas notificaciones individuales estén "
            "desactivadas."
        ),
        "reminder_hours": "Intervalo de recordatorio (horas)",
        "reminder_hours_desc": (
            "Frecuencia con la que se repiten los recordatorios de mantenimiento. Selecciona 24 "
            "horas para un recordatorio diario."
        ),
        "unreachable_section": "Dispositivos no disponibles",
        "notify_unavailable": "Activar notificaciones de dispositivos inaccesibles",
        "notify_unavailable_desc": (
            "Supervisa los dispositivos y envía notificaciones por los canales seleccionados."
        ),
        "watched_devices": "Dispositivos que supervisar",
        "watched_devices_desc": (
            "Un dispositivo se considera inaccesible cuando todas sus entidades están no "
            "disponibles. Selecciona los dispositivos que quieras supervisar. Déjalo vacío para "
            "desactivar la supervisión."
        ),
        "msg_overdue": "Mantenimiento vencido hace {days} días: {task}",
        "msg_due_today": "Mantenimiento pendiente hoy: {task}",
        "msg_unreachable": "Dispositivo no disponible",
        "title_prefix": "Arrecife — ",
        "start_time": "Hora de inicio diaria",
        "start_time_desc": (
            "Hora del primer recordatorio de mantenimiento del día. Antes no "
            "se envía ningún recordatorio; los siguientes llegan según el "
            "intervalo de recordatorio hasta la medianoche. Las "
            "comprobaciones se realizan cada cinco minutos. Si eliges las "
            "6:02, el recordatorio se enviará a las 6:05."
        ),
        "notify_email": "Enviar notificaciones por correo electrónico",
        "notify_email_desc": (
            "Envía un resumen de todas las tareas de mantenimiento pendientes o atrasadas por "
            "correo electrónico en cada recordatorio programado."
        ),
        "email_entity": "Destinatarios del correo electrónico",
        "email_entity_desc": (
            "Selecciona uno o varios destinatarios SMTP para los correos con "
            "formato. Requiere Home Assistant 2026.8 o posterior. Deja el "
            "campo vacío para desactivar estos correos. Un destinatario "
            "elegido también arriba, directamente o mediante un grupo, recibe "
            "el correo con formato en lugar del mensaje simple, nunca ambos."
        ),
        "email_base_url": "URL del panel de mantenimiento (opcional)",
        "email_base_url_desc": (
            "Introduce la URL completa del panel de mantenimiento de tu acuario para incluir un "
            "enlace directo en el correo. Usa una dirección accesible desde el dispositivo con el "
            "que lees el correo. Déjalo vacío para omitir el enlace."
        ),
        "email_eyebrow": "Mantenimiento del acuario de arrecife",
        "email_title": "Mantenimiento pendiente",
        "email_tasks_label": "Tareas por realizar",
        "email_due_overdue": "Para hoy: {due_today}, con retraso: {overdue}",
        "email_intro": (
            "Complete cada tarea y, a continuación, pulse el botón correspondiente en"
            " Home Assistant para reiniciar el temporizador."
        ),
        "email_status_due": "Para hoy",
        "email_status_overdue": "Días de retraso: {days}",
        "email_open_task": "Abrir panel de mantenimiento",
        "email_report_date": "Fecha del informe",
        "email_routine_title": "Pasos",
        "email_step_due": "PENDIENTE",
        "email_step_due_desc": "Una tarea está pendiente o atrasada",
        "email_step_complete": "COMPLETAR",
        "email_step_complete_desc": "Realice el mantenimiento",
        "email_step_reset": "REINICIAR",
        "email_step_reset_desc": "Pulse el botón de la tarea en Home Assistant",
        "notify_unreachable_email": "Enviar notificaciones por correo electrónico",
        "notify_unreachable_email_desc": (
            "Envía un correo a los destinatarios seleccionados cuando los dispositivos "
            "supervisados dejen de estar accesibles. Las interrupciones existentes pueden generar "
            "otra alerta tras reiniciar Home Assistant."
        ),
        "outage_eyebrow": "Supervisión del acuario",
        "outage_title": "Fallo de comunicación con los dispositivos",
        "outage_count": "Dispositivos afectados",
        "outage_detected": "Detectado",
        "outage_status": "Comunicación perdida",
        "outage_action": "Se requiere atención",
        "outage_intro": (
            "Comprueba los equipos afectados, su alimentación eléctrica y su conexión a la "
            "red."
        ),
    },
    "it": {
        "name": "Sorveglianza manutenzione barriera",
        "description": (
            "Ricevi notifiche quando le attività di manutenzione dell’acquario sono in scadenza o in ritardo, oppure quando i dispositivi monitorati diventano irraggiungibili.\n\n"
            "Le attività di manutenzione vengono rilevate automaticamente nelle integrazioni ReefTech compatibili. Non è necessario selezionare manualmente le attività.\n\n"
            "Scegli di seguito le preferenze di notifica, la programmazione dei promemoria e i dispositivi da monitorare."
        ),
        "notify_section": "Destinatari delle notifiche",
        "notify_channel": "Canale Android (facoltativo)",
        "notify_channel_desc": (
            "Raggruppa le notifiche Android in un canale con nome per personalizzare suono e "
            "priorità sul dispositivo. Lascia vuoto per il canale predefinito. Non influisce su "
            "iOS."
        ),
        "maintenance_section": "Promemoria di manutenzione",
        "notify_maintenance": "Attiva i promemoria di manutenzione",
        "notify_maintenance_desc": (
            "Ti avvisa automaticamente quando le attività di manutenzione sono in scadenza o in "
            "ritardo."
        ),
        "respect_switch": "Rispetta le impostazioni di notifica delle singole attività",
        "respect_switch_desc": (
            "Ignora le attività di manutenzione per cui le notifiche individuali sono "
            "disattivate."
        ),
        "reminder_hours": "Intervallo di promemoria (ore)",
        "reminder_hours_desc": (
            "Frequenza di ripetizione dei promemoria di manutenzione. Imposta 24 ore per un "
            "promemoria al giorno."
        ),
        "unreachable_section": "Dispositivi irraggiungibili",
        "notify_unavailable": "Attiva le notifiche dei dispositivi irraggiungibili",
        "notify_unavailable_desc": "Monitora i dispositivi e invia notifiche attraverso i canali selezionati.",
        "watched_devices": "Dispositivi da monitorare",
        "watched_devices_desc": (
            "Un dispositivo è considerato irraggiungibile quando tutte le sue entità non sono "
            "disponibili. Seleziona i dispositivi da monitorare. Lascia vuoto per disattivare il "
            "monitoraggio."
        ),
        "msg_overdue": "Manutenzione scaduta da {days} giorni: {task}",
        "msg_due_today": "Manutenzione da fare oggi: {task}",
        "msg_unreachable": "Dispositivo irraggiungibile",
        "title_prefix": "Barriera — ",
        "start_time": "Ora di inizio giornaliera",
        "start_time_desc": (
            "Ora del primo promemoria di manutenzione della giornata. Prima "
            "non viene inviato alcun promemoria; i successivi seguono "
            "l’intervallo di promemoria fino a mezzanotte. Il controllo "
            "avviene ogni cinque minuti. Se scegli le 6:02, il promemoria "
            "verrà inviato alle 6:05."
        ),
        "notify_email": "Invia notifiche via e-mail",
        "notify_email_desc": (
            "Invia via e-mail un riepilogo di tutte le attività di manutenzione in scadenza o in "
            "ritardo a ogni promemoria programmato."
        ),
        "email_entity": "Destinatari e-mail",
        "email_entity_desc": (
            "Seleziona uno o più destinatari SMTP per le email formattate. "
            "Richiede Home Assistant 2026.8 o successivo. Lascia vuoto per "
            "disattivare queste email. Un destinatario scelto anche sopra, "
            "direttamente o tramite un gruppo, riceve l’email formattata al "
            "posto del messaggio semplice, mai entrambi."
        ),
        "email_base_url": "URL del pannello di manutenzione (facoltativo)",
        "email_base_url_desc": (
            "Inserisci l’URL completo del pannello di manutenzione dell’acquario per includere un "
            "collegamento diretto nell’e-mail. Usa un indirizzo accessibile dal dispositivo con "
            "cui leggi le e-mail. Lascia vuoto per omettere il collegamento."
        ),
        "email_eyebrow": "Manutenzione dell’acquario di barriera",
        "email_title": "Manutenzione da eseguire",
        "email_tasks_label": "Attività da completare",
        "email_due_overdue": "In scadenza oggi: {due_today}, in ritardo: {overdue}",
        "email_intro": (
            "Completate ogni attività, quindi premete il pulsante corrispondente in "
            "Home Assistant per reimpostare il timer."
        ),
        "email_status_due": "In scadenza oggi",
        "email_status_overdue": "Giorni di ritardo: {days}",
        "email_open_task": "Apri il pannello di manutenzione",
        "email_report_date": "Data del rapporto",
        "email_routine_title": "Passaggi",
        "email_step_due": "DA FARE",
        "email_step_due_desc": "Un’attività è in scadenza o in ritardo",
        "email_step_complete": "COMPLETARE",
        "email_step_complete_desc": "Eseguite la manutenzione",
        "email_step_reset": "REIMPOSTARE",
        "email_step_reset_desc": "Premete il pulsante dell’attività in Home Assistant",
        "notify_unreachable_email": "Invia notifiche via e-mail",
        "notify_unreachable_email_desc": (
            "Invia un’e-mail ai destinatari selezionati quando i dispositivi monitorati diventano "
            "irraggiungibili. Le interruzioni in corso possono generare un nuovo avviso dopo il "
            "riavvio di Home Assistant."
        ),
        "outage_eyebrow": "Monitoraggio dell’acquario",
        "outage_title": "Errore di comunicazione con i dispositivi",
        "outage_count": "Dispositivi interessati",
        "outage_detected": "Rilevato",
        "outage_status": "Comunicazione interrotta",
        "outage_action": "Intervento richiesto",
        "outage_intro": (
            "Controlla i dispositivi interessati, la loro alimentazione elettrica e la "
            "connessione di rete."
        ),
    },
    "nl": {
        "name": "Rif-onderhoudsbewaking",
        "description": (
            "Ontvang meldingen wanneer aquariumonderhoudstaken aan de beurt of achterstallig zijn, of wanneer bewaakte apparaten onbereikbaar worden.\n\n"
            "Onderhoudstaken worden automatisch gevonden in compatibele ReefTech-integraties. Handmatige selectie van taken is niet nodig.\n\n"
            "Kies hieronder je meldingsvoorkeuren, herinneringsschema en de apparaten die je wilt bewaken."
        ),
        "notify_section": "Ontvangers van meldingen",
        "notify_channel": "Android-kanaal (optioneel)",
        "notify_channel_desc": (
            "Groepeer Android-meldingen in een kanaal met een naam om geluid en prioriteit op het "
            "apparaat aan te passen. Laat leeg voor het standaardkanaal. Deze instelling heeft "
            "geen invloed op iOS."
        ),
        "maintenance_section": "Onderhoudsherinneringen",
        "notify_maintenance": "Onderhoudsherinneringen inschakelen",
        "notify_maintenance_desc": (
            "Ontvang automatisch meldingen wanneer onderhoudstaken aan de beurt of achterstallig "
            "zijn."
        ),
        "respect_switch": "Meldingsinstellingen per taak respecteren",
        "respect_switch_desc": "Sla onderhoudstaken over waarvan de individuele meldingen zijn uitgeschakeld.",
        "reminder_hours": "Herinneringsinterval (uren)",
        "reminder_hours_desc": (
            "Hoe vaak onderhoudsherinneringen worden herhaald. Kies 24 uur voor één herinnering "
            "per dag."
        ),
        "unreachable_section": "Onbereikbare apparaten",
        "notify_unavailable": "Meldingen over onbereikbare apparaten inschakelen",
        "notify_unavailable_desc": "Bewaak apparaten en verstuur meldingen via de geselecteerde kanalen.",
        "watched_devices": "Te bewaken apparaten",
        "watched_devices_desc": (
            "Een apparaat wordt als onbereikbaar gemeld wanneer al zijn entiteiten niet "
            "beschikbaar zijn. Selecteer de te bewaken apparaten. Laat leeg om bewaking uit te "
            "schakelen."
        ),
        "msg_overdue": "Onderhoud {days} dagen achterstallig: {task}",
        "msg_due_today": "Onderhoud vandaag gepland: {task}",
        "msg_unreachable": "Apparaat onbereikbaar",
        "title_prefix": "Rif — ",
        "start_time": "Dagelijkse starttijd",
        "start_time_desc": (
            "Tijd van de eerste onderhoudsherinnering van de dag. Daarvoor "
            "wordt geen herinnering verzonden; de volgende volgen het "
            "herinneringsinterval tot middernacht. Er wordt elke vijf minuten "
            "gecontroleerd. Kies je 6:02 uur, dan wordt de herinnering om "
            "6:05 uur verzonden."
        ),
        "notify_email": "E-mailmeldingen verzenden",
        "notify_email_desc": (
            "Stuur bij elke geplande herinnering een e-mail met alle onderhoudstaken die aan de "
            "beurt of achterstallig zijn."
        ),
        "email_entity": "E-mailontvangers",
        "email_entity_desc": (
            "Kies een of meer SMTP-ontvangers voor opgemaakte e-mails. "
            "Vereist Home Assistant 2026.8 of hoger. Laat leeg om deze "
            "e-mails uit te schakelen. Een ontvanger die ook hierboven is "
            "gekozen, rechtstreeks of via een groep, krijgt de opgemaakte "
            "e-mail in plaats van het gewone bericht, nooit beide."
        ),
        "email_base_url": "URL van het onderhoudsdashboard (optioneel)",
        "email_base_url_desc": (
            "Voer de volledige URL van je aquariumonderhoudsdashboard in om een directe link in "
            "de e-mail op te nemen. Gebruik een adres dat bereikbaar is vanaf je e-mailapparaat. "
            "Laat leeg voor geen link."
        ),
        "email_eyebrow": "Rifaquariumonderhoud",
        "email_title": "Onderhoud vereist",
        "email_tasks_label": "Uit te voeren taken",
        "email_due_overdue": "Vandaag te doen: {due_today}, achterstallig: {overdue}",
        "email_intro": (
            "Voer elke taak uit en druk vervolgens op de bijbehorende knop in Home "
            "Assistant om de timer opnieuw in te stellen."
        ),
        "email_status_due": "Vandaag te doen",
        "email_status_overdue": "Dagen te laat: {days}",
        "email_open_task": "Onderhoudsdashboard openen",
        "email_report_date": "Rapportdatum",
        "email_routine_title": "Stappen",
        "email_step_due": "TE DOEN",
        "email_step_due_desc": "Een taak is aan de beurt of achterstallig",
        "email_step_complete": "UITVOEREN",
        "email_step_complete_desc": "Voer het onderhoud uit",
        "email_step_reset": "RESETTEN",
        "email_step_reset_desc": "Druk op de knop van de taak in Home Assistant",
        "notify_unreachable_email": "E-mailmeldingen verzenden",
        "notify_unreachable_email_desc": (
            "Stuur een e-mail naar de geselecteerde ontvangers wanneer bewaakte apparaten "
            "onbereikbaar worden. Bestaande storingen kunnen na een herstart van Home Assistant "
            "opnieuw worden gemeld."
        ),
        "outage_eyebrow": "Aquariumbewaking",
        "outage_title": "Communicatiestoring met apparatuur",
        "outage_count": "Betrokken apparaten",
        "outage_detected": "Gedetecteerd",
        "outage_status": "Verbinding verbroken",
        "outage_action": "Actie vereist",
        "outage_intro": (
            "Controleer de betrokken apparaten, hun stroomvoorziening en hun "
            "netwerkverbinding."
        ),
    },
    "pl": {
        "name": "Monitor konserwacji rafy",
        "description": (
            "Otrzymuj powiadomienia, gdy zadania konserwacyjne akwarium są do wykonania lub zaległe albo gdy monitorowane urządzenia stają się niedostępne.\n\n"
            "Zadania konserwacyjne są wykrywane automatycznie w zgodnych integracjach ReefTech. Nie trzeba wybierać zadań ręcznie.\n\n"
            "Wybierz poniżej preferencje powiadomień, harmonogram przypomnień i urządzenia do monitorowania."
        ),
        "notify_section": "Odbiorcy powiadomień",
        "notify_channel": "Kanał Androida (opcjonalnie)",
        "notify_channel_desc": (
            "Grupuj powiadomienia Androida w nazwanym kanale, aby dostosować dźwięk i priorytet "
            "na urządzeniu. Pozostaw puste, aby użyć kanału domyślnego. Nie wpływa na iOS."
        ),
        "maintenance_section": "Przypomnienia o konserwacji",
        "notify_maintenance": "Włącz przypomnienia o konserwacji",
        "notify_maintenance_desc": (
            "Automatycznie powiadamia o zadaniach konserwacyjnych do wykonania lub zaległych."
        ),
        "respect_switch": "Uwzględniaj ustawienia powiadomień poszczególnych zadań",
        "respect_switch_desc": "Pomijaj zadania konserwacyjne, dla których wyłączono indywidualne powiadomienia.",
        "reminder_hours": "Interwał przypomnienia (godziny)",
        "reminder_hours_desc": (
            "Częstotliwość powtarzania przypomnień o konserwacji. Ustaw 24 godziny, aby "
            "otrzymywać jedno przypomnienie dziennie."
        ),
        "unreachable_section": "Niedostępne urządzenia",
        "notify_unavailable": "Włącz powiadomienia o niedostępnych urządzeniach",
        "notify_unavailable_desc": "Monitoruje urządzenia i wysyła powiadomienia przez wybrane kanały.",
        "watched_devices": "Urządzenia do monitorowania",
        "watched_devices_desc": (
            "Urządzenie jest zgłaszane jako niedostępne, gdy wszystkie jego encje są niedostępne. "
            "Wybierz urządzenia do monitorowania. Pozostaw puste, aby wyłączyć monitorowanie."
        ),
        "msg_overdue": "Konserwacja zaległa o {days} dni: {task}",
        "msg_due_today": "Konserwacja do wykonania dzisiaj: {task}",
        "msg_unreachable": "Urządzenie niedostępne",
        "title_prefix": "Rafa — ",
        "start_time": "Codzienna godzina rozpoczęcia",
        "start_time_desc": (
            "Godzina pierwszego przypomnienia o konserwacji w danym dniu. "
            "Wcześniej żadne przypomnienie nie jest wysyłane; kolejne "
            "następują zgodnie z interwałem przypomnienia aż do północy. "
            "Sprawdzanie odbywa się co pięć minut. Jeśli wybierzesz 6:02, "
            "przypomnienie zostanie wysłane o 6:05."
        ),
        "notify_email": "Wysyłaj powiadomienia e-mail",
        "notify_email_desc": (
            "Wysyłaj e-mailem podsumowanie wszystkich zadań konserwacyjnych do wykonania lub "
            "zaległych przy każdym zaplanowanym przypomnieniu."
        ),
        "email_entity": "Odbiorcy e-mail",
        "email_entity_desc": (
            "Wybierz jednego lub kilku odbiorców SMTP dla sformatowanych "
            "e-maili. Wymagany jest Home Assistant 2026.8 lub nowszy. "
            "Pozostaw puste, aby wyłączyć te e-maile. Odbiorca wybrany "
            "również powyżej, bezpośrednio lub przez grupę, otrzymuje "
            "sformatowany e-mail zamiast zwykłej wiadomości, nigdy obie."
        ),
        "email_base_url": "URL panelu konserwacji (opcjonalnie)",
        "email_base_url_desc": (
            "Wprowadź pełny adres URL panelu konserwacji akwarium, aby dodać bezpośredni link w "
            "e-mailu. Użyj adresu dostępnego z urządzenia, na którym czytasz pocztę. Pozostaw "
            "puste, aby pominąć link."
        ),
        "email_eyebrow": "Pielęgnacja akwarium rafowego",
        "email_title": "Wymagana konserwacja",
        "email_tasks_label": "Zadania do wykonania",
        "email_due_overdue": "Na dziś: {due_today}, zaległe: {overdue}",
        "email_intro": (
            "Po wykonaniu każdego zadania naciśnij odpowiedni przycisk w Home "
            "Assistant, aby zresetować licznik czasu."
        ),
        "email_status_due": "Do wykonania dziś",
        "email_status_overdue": "Dni opóźnienia: {days}",
        "email_open_task": "Otwórz panel konserwacji",
        "email_report_date": "Data raportu",
        "email_routine_title": "Kroki",
        "email_step_due": "DO ZROBIENIA",
        "email_step_due_desc": "Zadanie jest na dziś lub zaległe",
        "email_step_complete": "WYKONAĆ",
        "email_step_complete_desc": "Wykonaj konserwację",
        "email_step_reset": "ZRESETOWAĆ",
        "email_step_reset_desc": "Naciśnij przycisk zadania w Home Assistant",
        "notify_unreachable_email": "Wysyłaj powiadomienia e-mail",
        "notify_unreachable_email_desc": (
            "Wysyłaj e-mail do wybranych odbiorców, gdy monitorowane urządzenia stają się "
            "niedostępne. Trwające awarie mogą wywołać ponowne powiadomienie po restarcie Home "
            "Assistant."
        ),
        "outage_eyebrow": "Monitorowanie akwarium",
        "outage_title": "Błąd komunikacji z urządzeniami",
        "outage_count": "Liczba urządzeń",
        "outage_detected": "Wykryto",
        "outage_status": "Utracono łączność",
        "outage_action": "Wymagane działanie",
        "outage_intro": "Sprawdź wskazane urządzenia, ich zasilanie i połączenie z siecią.",
    },
    "pt": {
        "name": "Vigilância de manutenção do recife",
        "description": (
            "Receba notificações quando as tarefas de manutenção do aquário estiverem pendentes ou atrasadas, ou quando os dispositivos monitorizados ficarem inacessíveis.\n\n"
            "As tarefas de manutenção são detetadas automaticamente nas integrações ReefTech compatíveis. Não é necessário selecionar as tarefas manualmente.\n\n"
            "Escolha abaixo as preferências de notificação, o horário dos lembretes e os dispositivos que pretende monitorizar."
        ),
        "notify_section": "Destinatários das notificações",
        "notify_channel": "Canal Android (opcional)",
        "notify_channel_desc": (
            "Agrupe as notificações Android num canal com nome para personalizar o som e a "
            "prioridade no dispositivo. Deixe em branco para usar o canal predefinido. Não afeta "
            "o iOS."
        ),
        "maintenance_section": "Lembretes de manutenção",
        "notify_maintenance": "Ativar lembretes de manutenção",
        "notify_maintenance_desc": (
            "Avisa automaticamente quando as tarefas de manutenção estão pendentes ou atrasadas."
        ),
        "respect_switch": "Respeitar as definições de notificação de cada tarefa",
        "respect_switch_desc": (
            "Ignorar as tarefas de manutenção cujas notificações individuais estão desativadas."
        ),
        "reminder_hours": "Intervalo de lembrete (horas)",
        "reminder_hours_desc": (
            "Frequência de repetição dos lembretes de manutenção. Defina 24 horas para um "
            "lembrete por dia."
        ),
        "unreachable_section": "Aparelhos inacessíveis",
        "notify_unavailable": "Ativar notificações de dispositivos inacessíveis",
        "notify_unavailable_desc": "Monitoriza os dispositivos e envia notificações pelos canais selecionados.",
        "watched_devices": "Dispositivos a monitorizar",
        "watched_devices_desc": (
            "Um dispositivo é considerado inacessível quando todas as suas entidades estão "
            "indisponíveis. Selecione os dispositivos a monitorizar. Deixe em branco para "
            "desativar a monitorização."
        ),
        "msg_overdue": "Manutenção em atraso de {days} dias: {task}",
        "msg_due_today": "Manutenção para hoje: {task}",
        "msg_unreachable": "Aparelho inacessível",
        "title_prefix": "Recife — ",
        "start_time": "Hora de início diária",
        "start_time_desc": (
            "Hora do primeiro lembrete de manutenção do dia. Antes dela não é "
            "enviado nenhum lembrete; os seguintes seguem o intervalo de "
            "lembrete até à meia-noite. As verificações ocorrem a cada cinco "
            "minutos. Se escolher as 6:02, o lembrete será enviado às 6:05."
        ),
        "notify_email": "Enviar notificações por e-mail",
        "notify_email_desc": (
            "Envia um resumo de todas as tarefas de manutenção pendentes ou atrasadas por e-mail "
            "a cada lembrete agendado."
        ),
        "email_entity": "Destinatários de e-mail",
        "email_entity_desc": (
            "Selecione um ou mais destinatários SMTP para os emails "
            "formatados. Requer o Home Assistant 2026.8 ou posterior. Deixe "
            "em branco para desativar estes emails. Um destinatário escolhido "
            "também acima, diretamente ou através de um grupo, recebe o email "
            "formatado em vez da mensagem simples, nunca ambos."
        ),
        "email_base_url": "URL do painel de manutenção (opcional)",
        "email_base_url_desc": (
            "Introduza o URL completo do painel de manutenção do aquário para incluir uma ligação "
            "direta no e-mail. Utilize um endereço acessível a partir do dispositivo onde lê o "
            "e-mail. Deixe em branco para omitir a ligação."
        ),
        "email_eyebrow": "Manutenção do aquário de recife",
        "email_title": "Manutenção pendente",
        "email_tasks_label": "Tarefas a realizar",
        "email_due_overdue": "Para hoje: {due_today}, em atraso: {overdue}",
        "email_intro": (
            "Conclua cada tarefa e, em seguida, pressione o botão correspondente no "
            "Home Assistant para reiniciar o temporizador."
        ),
        "email_status_due": "Para hoje",
        "email_status_overdue": "Dias de atraso: {days}",
        "email_open_task": "Abrir painel de manutenção",
        "email_report_date": "Data do relatório",
        "email_routine_title": "Passos",
        "email_step_due": "A FAZER",
        "email_step_due_desc": "Uma tarefa está por fazer ou em atraso",
        "email_step_complete": "CONCLUIR",
        "email_step_complete_desc": "Efetue a manutenção",
        "email_step_reset": "REINICIAR",
        "email_step_reset_desc": "Prima o botão da tarefa no Home Assistant",
        "notify_unreachable_email": "Enviar notificações por e-mail",
        "notify_unreachable_email_desc": (
            "Envia um e-mail aos destinatários selecionados quando os dispositivos monitorizados "
            "ficam inacessíveis. As falhas existentes podem gerar um novo alerta após reiniciar o "
            "Home Assistant."
        ),
        "outage_eyebrow": "Monitorização do aquário",
        "outage_title": "Falha de comunicação com os dispositivos",
        "outage_count": "Dispositivos afetados",
        "outage_detected": "Detetada",
        "outage_status": "Comunicação perdida",
        "outage_action": "Ação necessária",
        "outage_intro": (
            "Verifique os equipamentos afetados, a respetiva alimentação elétrica e a ligação "
            "à rede."
        ),
    },
}


def header(lang: str) -> str:
    """The blueprint metadata and inputs, in one language."""
    s = STRINGS[lang]
    description = "\n".join("    " + line if line else "" for line in s["description"].splitlines())
    return f"""# Generated by scripts/gen_blueprints.py -- do not edit by hand.
# Edit the strings in that script and run it again.
blueprint:
  name: {s["name"]} ({lang}) — v{VERSION}
  description: |-
{description}
  domain: automation
  source_url: {REPO}
  input:
    notify_section:
      name: {s["notify_section"]}
      icon: mdi:bell-outline
      input:
{notify_inputs(lang)}
        notify_channel:
          name: {s["notify_channel"]}
          description: >
            {s["notify_channel_desc"]}
          default: "Reef"
          selector:
            text:
        email_entity:
          name: {s["email_entity"]}
          description: >
            {s["email_entity_desc"]}
          default: []
          selector:
            entity:
              multiple: true
              filter:
                - domain: notify
                  integration: smtp

    maintenance_section:
      name: {s["maintenance_section"]}
      icon: mdi:wrench-clock
      input:
        notify_maintenance:
          name: {s["notify_maintenance"]}
          description: >
            {s["notify_maintenance_desc"]}
          default: true
          selector: {{boolean: {{}}}}
        notify_email:
          name: {s["notify_email"]}
          description: >
            {s["notify_email_desc"]}
          default: false
          selector: {{boolean: {{}}}}
        maintenance_respect_switch:
          name: {s["respect_switch"]}
          description: >
            {s["respect_switch_desc"]}
          default: true
          selector: {{boolean: {{}}}}
        reminder_hours:
          name: {s["reminder_hours"]}
          description: >
            {s["reminder_hours_desc"]}
          default: 4
          selector:
            number:
              min: 1
              max: 24
              unit_of_measurement: "h"
              mode: slider
        start_time:
          name: {s["start_time"]}
          description: >
            {s["start_time_desc"]}
          default: "00:00:00"
          selector:
            time:
        email_base_url:
          name: {s["email_base_url"]}
          description: >
            {s["email_base_url_desc"]}
          default: ""
          selector:
            text:

    unreachable_section:
      name: {s["unreachable_section"]}
      icon: mdi:lan-disconnect
      input:
        notify_unavailable:
          name: {s["notify_unavailable"]}
          description: >
            {s["notify_unavailable_desc"]}
          default: true
          selector: {{boolean: {{}}}}
        notify_unreachable_email:
          name: {s["notify_unreachable_email"]}
          description: >
            {s["notify_unreachable_email_desc"]}
          default: false
          selector: {{boolean: {{}}}}
        watched_devices:
          name: {s["watched_devices"]}
          description: >
            {s["watched_devices_desc"]}
          default: []
          selector:
            device:
              multiple: true

{notify_legacy_section(lang)}"""


def render(lang: str) -> str:
    """Header plus the shared body, with the message strings substituted."""
    s = STRINGS[lang]

    # The message is a Jinja expression, not a literal: the placeholders are
    # spliced into a concatenation. A trailing `~ ""` is stripped so a message
    # ending on a placeholder does not leave a dangling concat.
    #
    # Two messages now: one for the day the task is due (dl == 0), one for
    # when it is already overdue (dl < 0).
    due_today = (
        s["msg_due_today"]
        .replace(
            "{task}", "\" ~ (e.attributes.get('friendly_name') or e.entity_id) ~ \""
        )
    )
    due_today = f'"{due_today}"'.replace(' ~ ""', "").replace('"" ~ ', "")

    overdue = (
        s["msg_overdue"]
        .replace("{days}", '" ~ (-dl) ~ "')
        .replace(
            "{task}", "\" ~ (e.attributes.get('friendly_name') or e.entity_id) ~ \""
        )
    )
    overdue = f'"{overdue}"'.replace(' ~ ""', "").replace('"" ~ ', "")

    combined = f"({due_today} if dl == 0 else {overdue})"

    # The email digest line splices the two counts into the translated
    # sentence with the same concatenation pattern, so leading and trailing
    # placeholders clean up the same way.
    duo = (
        s["email_due_overdue"]
        .replace("{due_today}", '" ~ due_today ~ "')
        .replace("{overdue}", '" ~ overdue ~ "')
    )
    duo = f'"{duo}"'.replace(' ~ ""', "").replace('"" ~ ', "")
    duo = f"({duo})"

    def jlit(value: str) -> str:
        # A double-quoted Jinja string literal, escaped for safe splicing.
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'

    body = (
        BODY.replace("NOTIFY_VARIABLES", NOTIFY_VARIABLES)
        .replace("NOTIFY_PLAN", notify_plan(14, lang))
        .replace(
            "NOTIFY_SEND",
            notify_send(
                20,
                title="{{ title }}",
                message="{{ message }}",
                # alert_once: an unreachable device is reported at every run.
                extra=(
                    "({'tag': notif_tag, 'alert_once': true}\n"
                    "   if alert_type == 'unreachable' else {'tag': notif_tag})"
                ),
                # Without the recipients of the formatted email of this alert.
                entities="plain_entities",
            ),
        )
        .replace("MSG_OVERDUE", combined)
        .replace("MSG_UNREACHABLE", f"'{s['msg_unreachable']}'")
        # _DESC markers before their prefixes, or the short one eats them.
        .replace("MSG_EMAIL_STEP_DUE_DESC", jlit(s["email_step_due_desc"]))
        .replace("MSG_EMAIL_STEP_COMPLETE_DESC", jlit(s["email_step_complete_desc"]))
        .replace("MSG_EMAIL_STEP_RESET_DESC", jlit(s["email_step_reset_desc"]))
        .replace("MSG_EMAIL_STEP_DUE", jlit(s["email_step_due"]))
        .replace("MSG_EMAIL_STEP_COMPLETE", jlit(s["email_step_complete"]))
        .replace("MSG_EMAIL_STEP_RESET", jlit(s["email_step_reset"]))
        .replace("MSG_EMAIL_ROUTINE_TITLE", jlit(s["email_routine_title"]))
        .replace("MSG_EMAIL_STATUS_OVERDUE", jlit(s["email_status_overdue"]))
        .replace("MSG_EMAIL_STATUS_DUE", jlit(s["email_status_due"]))
        .replace("MSG_EMAIL_TASKS_LABEL", jlit(s["email_tasks_label"]))
        .replace("MSG_EMAIL_DUE_OVERDUE", duo)
        .replace("MSG_EMAIL_REPORT_DATE", jlit(s["email_report_date"]))
        .replace("MSG_EMAIL_OPEN_TASK", jlit(s["email_open_task"]))
        .replace("MSG_EMAIL_EYEBROW", jlit(s["email_eyebrow"]))
        .replace("MSG_EMAIL_TITLE", jlit(s["email_title"]))
        .replace("MSG_EMAIL_INTRO", jlit(s["email_intro"]))
        .replace("MSG_OUTAGE_EYEBROW", jlit(s["outage_eyebrow"]))
        .replace("MSG_OUTAGE_TITLE", jlit(s["outage_title"]))
        .replace("MSG_OUTAGE_COUNT", jlit(s["outage_count"]))
        .replace("MSG_OUTAGE_DETECTED", jlit(s["outage_detected"]))
        .replace("MSG_OUTAGE_STATUS", jlit(s["outage_status"]))
        .replace("MSG_OUTAGE_ACTION", jlit(s["outage_action"]))
        .replace("MSG_OUTAGE_INTRO", jlit(s["outage_intro"]))
        .replace("TITLE_PREFIX", s["title_prefix"])
    )
    return header(lang) + body


def main() -> None:
    missing = [
        (lang, key)
        for lang in LANGS
        for key in STRINGS["en"]
        if key not in STRINGS.get(lang, {})
    ]
    if missing:
        raise SystemExit(f"untranslated keys: {missing}")

    OUT.mkdir(parents=True, exist_ok=True)
    for lang in LANGS:
        path = OUT / f"reef_maintenance_notify.{lang}.yaml"
        path.write_text(render(lang), encoding="utf-8")
        print("written", path)

    gen_heater_test.generate(LANGS, OUT, VERSION)
    gen_relay_watch.generate(LANGS, OUT, VERSION)


if __name__ == "__main__":
    sys.exit(main())
