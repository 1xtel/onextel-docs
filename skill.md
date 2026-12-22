---
name: onextel
description: Send WhatsApp, RCS and SMS messages through the OneXtel APIs, generate and verify one-time PINs with OneXtel Verify, and connect OneXtel to CRM and marketing platforms. Use when writing code or configuration that calls a OneXtel API, handles OneXtel delivery reports or callbacks, or sets up a OneXtel plugin.
metadata:
  author: OneXtel
  version: "1.0"
---

# OneXtel

OneXtel is a CPaaS (communications platform as a service). Businesses use it to reach their
customers on WhatsApp, RCS and SMS, from the OneXtel portal, through the OneXtel APIs, or from
the CRM and marketing tools they already use.

These docs are the source of truth. Search them before writing a request, and cite the page you
used. The details below are a map, not a substitute for the API reference.

## APIs

| API | Host | Authentication | Start at |
| --- | --- | --- | --- |
| WhatsApp | `https://YOUR_DOMAIN` | `apikey` header | /api-reference/whatsapp/overview |
| RCS | `https://YOUR_DOMAIN` | `apikey` header | /api-reference/rcs/overview |
| Omnichannel (fallback across channels) | `https://YOUR_DOMAIN` | `apikey` header | /api-reference/omnichannel/overview |
| SMS, India | `https://YOUR_DOMAIN` (`POST /send_sms`) | `apikey` header | /api-reference/sms/overview |
| SMS, international | `https://api.int.onexglobal.io` (`POST /api/jsmslist`) | `key` field in the JSON body, not a header | /api-reference/sms-international/overview |
| Verify (one-time PINs) | `https://YOUR_DOMAIN` | `Authorization: Bearer <key>` | /api-reference/verify/overview |
| Truecaller (beta, selected customers only) | `https://truecaller.onexaura.com` | `x-api-key` header | /api-reference/truecaller/overview |

`YOUR_DOMAIN` is a placeholder for the customer's OneXtel API domain. Never guess it: ask the user for
it, or tell them to ask their OneXtel account manager.

API keys are created in the OneXtel portal. See /guides/platform/api-keys.

## Rules that prevent most failed sends

- **WhatsApp:** a template message needs a template Meta has approved. A free-form session
  message needs no template, but only within the 24-hour customer service window that opens when
  the customer messages you. See /guides/whatsapp/templates and
  /api-reference/whatsapp/send-session-messages.
- **SMS to India:** every message needs a DLT-registered sender ID, template and entity, passed
  as `templateId` and `entityId`. Codes `201` to `227` are DLT rejections; fix the registration,
  don't retry. See /guides/sms/dlt and /api-reference/sms/error-codes.
- **SMS outside India:** use the international API. It has a different host and authentication,
  and no DLT fields.
- **Fallback:** to try RCS or SMS when WhatsApp fails, see /guides/omnichannel/fallback-overview
  and /api-reference/omnichannel/overview.
- **Delivery reports and inbound messages** arrive on callbacks set up in the portal under
  **Config → Callback Configuration**. See /guides/platform/callback-configuration.
- **Check a request body** before sending it with the payload validator,
  /api-reference/payload-validator.

## Plugins

OneXtel connects to MoEngage, CleverTap, WebEngage, Fyno, Salesforce, Salesforce Marketing Cloud,
LeadSquared, Shopify, Zoho CRM and Optimove. Each plugin page lists its setup steps, callbacks and
error mapping. Start at /plugins/overview.

## Keys and personal data

Never put a real API key, phone number or message content in code you share or in a prompt. Use
placeholders such as `YOUR_API_KEY`.
