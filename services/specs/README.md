# Example Services

This folder holds minimal working examples of UnitySVC services under
`unitysvc-demo/`, one per delivery pattern. HTTP examples relay to
`https://echo.unitysvc.dev`; S3 uses `s3.unitysvc.dev`;
SMTP uses `mailpit.unitysvc.dev`. Use them as copy-paste starting
points for your own services.

## Service overview

| Service            | Gateway | Enrollment | Secrets                            | Demonstrates                                      |
| ------------------ | ------- | ---------- | ---------------------------------- | ------------------------------------------------- |
| `relay`            | HTTP    | no         | none                               | minimal managed service                           |
| `llm`              | HTTP    | no         | none                               | LLM service with token pricing + request template |
| `byok`             | HTTP    | no         | customer `api_key`                 | BYOK pattern                                      |
| `byoe`             | HTTP    | no         | customer `base_url` + `api_key`    | BYOE pattern                                      |
| `params`           | HTTP    | yes        | none                               | user parameter as routing key                     |
| `byoe-params`      | HTTP    | yes        | customer, values via params        | endpoint and key given per enrollment             |
| `enrollment`       | HTTP    | yes        | none                               | `{{ enrollment.code }}` in the upstream URL       |
| `multi-channel`    | HTTP    | plus only  | customer `api_key` (plus, optional)| two channels in one offering + channel pricing    |
| `recurrent`        | HTTP    | yes        | none                               | `prompt_recurrence` scheduling                    |
| `routing_vars`     | HTTP    | no         | none                               | post-activation seller knobs via `routing_vars`   |
| `s3`               | S3      | no         | seller `access_key` / `secret_key` | S3-specific upstream fields                       |
| `s3-byoe`          | S3      | no         | customer (all 5 S3 fields)         | BYOE for S3                                       |
| `s3-byoe-params`   | S3      | yes        | customer, names via params         | parameterized S3                                  |
| `smtp`             | SMTP    | no         | none                               | SMTP gateway + username routing                   |
| `smtp-byoe`        | SMTP    | no         | customer (host/port/user/pass)     | BYOE for SMTP                                     |
| `smtp-byoe-params` | SMTP    | yes        | customer, names via params         | parameterized SMTP                                |
| `t1-ads-only`      | none    | no         | none                               | T1: listing only, customers use and pay on your site |
| `t7-human-services`| none    | yes        | none                               | T7: hourly work in a private room, billed here (trusted sellers) |

## Service descriptions

### `relay` — Managed HTTP relay

The minimal service definition: seller-supplied static upstream, no auth. The
gateway maps `${API_GATEWAY_BASE_URL}/demo/echo-relay` to the upstream echo URL.

- **offering.json** required fields: `schema`, `name`, `service_type`,
  `upstream_access_config` (with `access_method` and `base_url`), `time_created`.
- **listing.json** required fields: `schema`, `user_access_interfaces` (with
  `access_method` and gateway `base_url`), `time_created`.

### `llm` — LLM service

An LLM-flavored relay: same mechanics as `relay`, but showcases the fields
that make a service an LLM on the marketplace.

- **offering.json** sets `service_type: "llm"`, `capabilities: ["llm"]`,
  a `details` block with `context_window`, `max_input_tokens`,
  `max_output_tokens`, `mode: "chat"`, and a token-based `payout_price`
  (`type: "one_million_tokens"`) with split `input` / `output` rates.
  Upstream is `https://mock.unitysvc.dev/openai/v1` (OpenAI-compatible).
- **listing.json** uses token-based `list_price` (input/output split), gateway
  path `${API_GATEWAY_BASE_URL}/demo/llm`, and a `request_template` document
  (`docs/llm/request-template.json`) that pre-fills the marketplace playground
  with a standard chat completion payload.

### `byok` — Bring Your Own Key

BYOK is the pattern used when the upstream requires an API key that the customer
must provide. The key is referenced in `upstream_access_config` as
`${ customer_secrets.NAME }` and resolved at request time from the customer's
own secret store.

- **offering.json**: adds `api_key = "${ customer_secrets.ECHO_API_KEY }"` in
  `upstream_access_config`, plus the `byok` tag.
- **listing.json**: distinct gateway path (`${API_GATEWAY_BASE_URL}/demo/echo-byok`)
  so this service does not collide with `relay`.

### `byoe` — Bring Your Own Endpoint

BYOE extends BYOK: both the upstream `base_url` and `api_key` are customer-supplied
via `customer_secrets`. Each customer routes to their own backend.

- **offering.json**: `base_url = "${ customer_secrets.ECHO_BYOE_BASE_URL }"` and
  `api_key = "${ customer_secrets.ECHO_BYOE_API_KEY }"`, plus the `byoe` tag.
- **listing.json**: gateway path `${API_GATEWAY_BASE_URL}/demo/echo-byoe`.

### `params` — User parameters and routing keys

Some services need per-enrollment configuration. `params` declares a single
string parameter, `model`, that each customer supplies at enrollment time. The
channel sends it upstream as the `routing_key` model, so every enrollment
serves the model its customer chose.

- **listing.json** adds:
  - `user_parameters_schema` — JSON Schema declaring `model` (required string).
  - `service_options.ops_testing_parameters.model` — default value used by
    automated tests (`usvc data run-tests` / gateway tests). `ops_testing_parameters`
    is mandatory whenever a required parameter has no schema `default`.
  - `user_access_interfaces.http_gateway` — a static address. A user access
    interface never reads `{{ params.* }}` or `{{ enrollment.* }}`
    (unitysvc/unitysvc#2726): it is the same for every caller.
- **offering.json** reads the parameter inside
  `upstream_access_config.echo_service.routing_key = {"model": "{{ params.model }}"}`,
  which makes the channel enrollable. Each enrollment is reached at its own
  `/e/<code>` URL, which the platform provides.

### `byoe-params` — BYOE with the endpoint and key given per enrollment

Like `byoe`, but the customer gives the upstream endpoint and its key as
enrollment parameters, so one offering serves many independent backends per
customer — each enrollment has its own.

- **offering.json** reads the parameters directly: `base_url = "{{ params.base_url }}"`
  and `api_key = "{{ params.api_key }}"`. The channel declares them in
  `params.schema`: `base_url` (required) is an ordinary value, and `api_key`
  (optional, default `""`) is marked `"writeOnly": true`, so the platform keeps
  it as a customer secret (unitysvc/unitysvc#3108). The customer pastes the key
  or picks one of their own secrets when enrolling; nothing has to be created
  beforehand.
- `params.testing_defaults` gives the test values: the echo endpoint, and
  `${ customer_secrets.ECHO_BYOE_API_KEY }` for the key.

### `enrollment` — Per-enrollment code in URLs

Demonstrates per-enrollment routing using the intrinsic `{{ enrollment.code }}`.
Every enrollment has a unique `code`, so the channel can use it directly — no
per-enrollment variable to declare.

- **offering.json** references `{{ enrollment.code }}` inside
  `upstream_access_config.echo_service.base_url`, so each enrollment forwards to
  its own upstream path. That reference makes the channel enrollable.
- **listing.json** declares a static `user_access_interfaces.http_gateway`
  (`${API_GATEWAY_BASE_URL}/demo/echo-enrollment`). A user access interface
  never reads `{{ enrollment.* }}` or `{{ params.* }}` (unitysvc/unitysvc#2726);
  each enrollment is reached at its own `/e/<code>` URL, which the platform
  provides.

On the SMTP and S3 gateways, which have no `/e/` path, the enrollment code itself
is the address: an SMTP `routing_key.username` or an S3 bucket segment that is
exactly `{{ enrollment.code }}` (as `smtp-relay` in unitysvc-services-smtp and
`s3-proxy` in unitysvc-services-s3 do).

### `multi-channel` — Multiple upstream channels in one offering

The capstone HTTP pattern: a single offering exposes **two upstream access
channels** and the gateway picks one per request — roughly `relay` and the
enrollable half of `byoe-params` combined into one service. It demonstrates the
multi-channel model (unitysvc/unitysvc#1281) and channel-based pricing
(unitysvc/unitysvc#1305).

- **offering.json** `upstream_access_config` declares two channels:
  - `echo` — **managed**: a static upstream URL (`https://echo.unitysvc.dev/multi-channel`),
    reached on the canonical gateway URL with no customer setup. The free *open*
    channel.
  - `plus` — **enrollable**: `base_url = "{{ params.base_url }}"` and
    `api_key = "{{ params.api_key }}"`, where `api_key` is a `"writeOnly": true`
    parameter the platform keeps as a customer secret (unitysvc/unitysvc#3108). Each
    enrollment binds its own upstream via parameters and is reached at its own
    `/e/<code>` URL. The metered channel.
- **listing.json** uses **channel-based pricing** (`list_price.type: "channel"`):
  the `echo` channel is free, `plus` is `$0.0001`/request, and `default: "echo"`.
  The channel keys here must match the `upstream_access_config` keys. The `plus`
  channel's own `params.schema` (in offering.json) declares its parameters
  (`base_url` required, `api_key` optional), and `params.testing_defaults` gives
  the test endpoint.

The enrollable `plus` channel co-exists with the free open `echo` channel: a
canonical request is served by `echo`, while every `plus` enrollment gets its own
`/e/<code>` route. The channel the gateway selects is also the pricing channel,
so `echo` traffic is billed free and `plus` traffic is metered. The connectivity
test exercises the default `echo` channel, so it runs with no secrets configured.

### `recurrent` — Scheduled execution

Demonstrates recurrent services: the platform fires requests on a schedule the
customer picks at enrollment time.

- **listing.json** adds under `service_options`:
  - `prompt_recurrence: true` — the **master switch**. Frontend checks
    `serviceOptions?.prompt_recurrence === true` in `EnrollButton.tsx` to open
    the schedule wizard; backend derives `is_recurrent` in the `service_mview`
    from the same field.
  - `recurrence_min_interval_seconds` / `recurrence_max_interval_seconds` —
    bounds on the customer-chosen interval.
  - `recurrence_allow_cron` — whether cron expressions are allowed.

There is no separate `recurrence_enabled` flag; `prompt_recurrence` alone
controls both the enrollment UI and backend scheduling.

### `routing_vars` — Post-activation seller knobs

Demonstrates `routing_vars` (unitysvc/unitysvc#555): operational variables
the seller can edit **after** a service is live, without another approval
cycle. Because the admin approves the _template_ at publish time, changing
values it references is safe.

- **listing.json** declares the initial values under
  `service_options.routing_vars` (`backend_host: "https://echo.unitysvc.dev/routing-vars"`).
- **offering.json** references them as `{{ routing_vars.backend_host }}` in
  `upstream_access_config."Echo Service".base_url`. Rendered at request time
  only (not at enrollment).
- After activation the seller can retarget without re-upload:

  ```
  usvc services update routing_vars --set-routing-var backend_host=https://echo.other.example.com
  ```

Contrast with `enrollment` (per-enrollment, customer-initiated) and
`customer_secrets` (customer-owned, looked up at request time).
The same pattern works for S3 (`{{ routing_vars.bucket }}`) or SMTP
(`{{ routing_vars.host }}`).

### `s3` — S3 content service

Demonstrates a content-delivery service routed through the **S3 gateway** rather
than the HTTP API gateway. No user enrollment or customer secrets; the seller
supplies upstream S3 credentials via seller secrets.

- **offering.json** `upstream_access_config` uses S3-specific fields in addition
  to `access_method`: `storage_type: "s3"`, `s3_endpoint`, `bucket`, `region`,
  and `access_key` / `secret_key` referencing `${ secrets.S3_ACCESS_KEY_ID }`
  / `${ secrets.S3_SECRET_KEY }` from the seller's secret store.
- **listing.json** `user_access_interfaces."S3 Gateway".base_url` uses
  `${S3_GATEWAY_BASE_URL}/s3` (not `${API_GATEWAY_BASE_URL}`), since S3 traffic
  goes through the dedicated S3 gateway.
- `service_type` is `content`, capabilities are `s3_browse` and `s3_download`.

Seller must create `S3_ACCESS_KEY_ID` and `S3_SECRET_KEY` in the
seller secret store before the service can relay to the upstream bucket.

### `s3-byoe` — BYOE for S3

S3 equivalent of the HTTP `byoe` service. The customer brings their own
bucket — all of `s3_endpoint`, `bucket`, `region`, `access_key`, `secret_key`
are resolved from `customer_secrets`.

- **offering.json** `upstream_access_config` fields all reference
  `${ customer_secrets.S3_* }`.
- **listing.json** gateway path is `${S3_GATEWAY_BASE_URL}/s3-byoe`.

### `s3-byoe-params` — BYOE S3 with parameterized secret names

S3 equivalent of `byoe-params`. Enrollment parameters declare which of the
customer's secrets hold each piece of upstream config, using the Jinja-
rendered dot form
`${ customer_secrets.{{ params.NAME }} }` — the inner `{{ params.NAME }}`
resolves to the secret's name, which the secret resolver then looks up.

- **offering.json** uses this pattern for all five upstream fields
  (matches the same pattern as `smtp-byoe-params`).
- **listing.json** declares a `user_parameters_schema` with the five
  parameter names (all required) and pins them to `SVCPASS_S3_*` in
  `service_options.ops_testing_parameters` for automated tests.

### `smtp` — SMTP relay

Demonstrates an email service routed through the **SMTP gateway** (not the
HTTP or S3 gateway). Seller-managed upstream; no customer enrollment or
secrets required.

- **offering.json** `upstream_access_config` uses `access_method: "smtp"` plus
  SMTP-specific fields: `host: "mailpit.unitysvc.dev"`, `port: 587`,
  `tls: true`.
- **listing.json** `user_access_interfaces."SMTP Gateway"` uses
  `access_method: "smtp"`, `base_url: "${SMTP_GATEWAY_BASE_URL}"`, and a
  `routing_key` on `username` so the SMTP gateway can dispatch mail
  submissions (authenticated with a UnitySVC API key) to this service.
- `service_type` is `email`, capability is `smtp_relay`.

### `smtp-byoe` — BYOE for SMTP

SMTP equivalent of `byoe`: the customer brings their own SMTP server. All
four upstream fields (`host`, `port`, `username`, `password`) are resolved
from fixed `customer_secrets` names.

- **offering.json** `upstream_access_config."Customer SMTP"` references
  `${ customer_secrets.SMTP_HOST }`, `SMTP_PORT`, `SMTP_USERNAME`,
  `SMTP_PASSWORD`, with `tls: true`.
- **listing.json** routes through the SMTP gateway with
  `routing_key.username = "smtp-byoe"`.

### `smtp-byoe-params` — BYOE SMTP with parameterized secret names

Multi-enrollment SMTP relay, equivalent to `byoe-params` and `s3-byoe-params`.
The customer supplies the **names** of their secrets as enrollment
parameters, so one offering can serve multiple SMTP configurations per
customer (personal Gmail, work SendGrid, transactional SES, etc.).

- **offering.json** uses the Jinja-inside-secret form:
  `"host": "${ customer_secrets.{{ params.SMTP_HOST_SECRET }} }"` (and the
  three other fields).
- **listing.json** declares `user_parameters_schema` with the four
  `*_SECRET` params (all required) and pins them to `SMTP_HOST` /
  `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD` in
  `service_options.ops_testing_parameters` for automated tests.

## Environment variables for local testing

`usvc_seller data run-tests` resolves every `${ secrets.NAME }` and
`${ customer_secrets.NAME }` reference in an offering's
`upstream_access_config` by reading `NAME` from the current process
environment. A service is skipped (with a clear "missing environment
variables: …" message) if any referenced variable is unset.

Export the variables below before running the tests. Services not
listed here require no environment configuration.

| Service            | Required env vars                                            | Optional                    |
| ------------------ | ------------------------------------------------------------ | --------------------------- |
| `byok`             | —                                                            | `ECHO_API_KEY` (→ empty)    |
| `multi-channel`    | —                                                            |                             |
| `byoe`             | `ECHO_BYOE_BASE_URL`, `ECHO_BYOE_API_KEY`                    |                             |
| `byoe-params`      | `ECHO_BYOE_API_KEY`                                          |                             |
| `s3`               | `S3_ACCESS_KEY`, `S3_SECRET_KEY`                             |                             |
| `s3-byoe`          | `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` | `S3_REGION` (→ `us-east-1`) |
| `s3-byoe-params`   | `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` | `S3_REGION` (→ `us-east-1`) |
| `smtp-byoe`        | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`   |                             |
| `smtp-byoe-params` | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`   |                             |

Notes:

- The `s3` family all use the same `S3_*` env vars whether referenced
  as seller `${ secrets.* }` (in `s3`) or customer `${ customer_secrets.* }`
  (in the BYOE variants) — at local-test time both resolve from the
  process environment.
- `s3-byoe-params` and `smtp-byoe-params` declare the secret names via
  `service_options.ops_testing_parameters` in their listing. Changing
  those mappings changes which env vars the tests read.
- `S3_REGION` is optional for both S3 BYOE services — the `?? us-east-1`
  default in their offerings is used when the env var is unset.
- `byok`'s `ECHO_API_KEY` is optional (`?? ` default empty): the echo
  upstream accepts any key, so local tests work without it set.
