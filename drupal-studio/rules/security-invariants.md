# Drupal Security Invariants & Defensive Coding Rules

## 1. Entity Query Access Enforcement

### SEC-1 Explicit Entity Query Access Check
RULE: Every entity query must explicitly call `->accessCheck(TRUE)` or `->accessCheck(FALSE)`
before `->execute()`.
SCOPE: every PHP file constructing a query via `getQuery()` or `\Drupal::entityQuery()`.
PREDICATE: violating iff regex
'(getQuery\(\)|entityQuery\([^)]*\))(?:(?!accessCheck)[\s\S])*?->execute\(\)'
matches at least once (multiline, non-greedy, bounded by the terminating `;`).
ENFORCEMENT: RUNTIME_EXCEPTION. Since Drupal 10.0 an entity query with no explicit
access-check setting throws `\Drupal\Core\Entity\Query\QueryException` with the message
"Entity queries must explicitly set whether the query should be access checked or not."
The enforcement point is Drupal core at runtime. PHPSTAN_RULE is named only as an
OPTIONAL early-detection aid and is NOT the enforcer. The previous claim that omission
"triggers a fatal PHPStan error" is factually wrong and is removed.
EXEMPTION: `->accessCheck(FALSE)` is permitted for internal maintenance routines only when
the line immediately above matches '^\s*//\s*\S' stating why the bypass is required.

Access Check Policy: user-facing operations, listings, search results, and API endpoints
MUST use `->accessCheck(TRUE)` to respect node grants, entity access handlers, and
publication status. Internal administrative maintenance routines (e.g., cron cleanup,
post-update migrations) MAY use `->accessCheck(FALSE)` ONLY under the SEC-1 EXEMPTION above.

## 2. CSRF Protection and Route Access Controls

### SEC-2a Form API Routes
RULE: A route whose `_form` requirement resolves to a `FormInterface` implementation
inherits per-form CSRF tokens from Form API and MUST NOT declare `_csrf_token`.
SCOPE: *.routing.yml entries with a `_form:` key.
PREDICATE: violating iff the route stanza contains both `_form:` and `_csrf_token:`.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: none.

### SEC-2b REST and JSON:API Routes
RULE: A route serving REST or JSON:API mutating methods enforces
`_csrf_request_header_token: 'TRUE'`, not `_csrf_token`.
SCOPE: *.routing.yml entries whose `_format`/defaults indicate json or api_json, or that
are declared under a rest / jsonapi route provider.
PREDICATE: violating iff such a stanza declares a mutating method (POST|PUT|PATCH|DELETE
in `methods:`) and does not contain `_csrf_request_header_token`.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: read-only (GET/HEAD) routes.

### SEC-2c Link-Triggered State Changes
RULE: A route performing a state change reached by a plain link (typically GET) MUST
declare `_csrf_token: 'TRUE'` and its links must be generated with a CSRF token.
SCOPE: *.routing.yml entries with `methods: [GET]` or no `methods:` key whose controller
mutates state.
PREDICATE: violating iff such a stanza lacks `_csrf_token`.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: none.

MANDATORY PROHIBITION: The blanket rule `_csrf_token: 'TRUE'` on all POST/PUT/PATCH/DELETE
routes is INCORRECT for Form API and for REST/JSON:API, and must not be stated anywhere in
this pack.

### SEC-5 Explicit Route Access
RULE: Every route definition in `*.routing.yml` MUST define explicit access requirements
(`_permission`, `_entity_access`, `_role`, `_custom_access`, or `_access`). Never leave
routes unprotected.
SCOPE: **/*.routing.yml.
PREDICATE: violating iff a route stanza has a `requirements:` block containing none of
`_permission`, `_entity_access`, `_role`, `_custom_access`, `_access`.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: none.

## 3. SQL Injection Prevention

### SEC-3 SQL Injection Prevention
RULE: Never concatenate runtime values into SQL. Use named placeholders or the query builder.
SCOPE: web/modules/custom/**/*.php.
PREDICATE: violating iff regex
'->query\(\s*(["\x27][^"\x27]*["\x27]\s*\.|["\x27][^"\x27]*\$)' matches.
ENFORCEMENT: AUDITOR_PROBE via drupal-static:trace_code_references(symbol:"query") plus the
regex over the returned sites.
EXEMPTION: none.

Correct form:
```php
$result = $database->query(
  'SELECT nid, title FROM {node_field_data} WHERE type = :type AND status = :status',
  [':type' => $bundle, ':status' => 1]
)->fetchAll();
```
Prefer the Database Abstraction Layer (`$database->select(...)`) with conditional
expressions (`condition()`) over raw SQL.

## 4. Cross-Site Scripting (XSS) Prevention

### SEC-4 XSS / Twig Raw
RULE: Untrusted values are never piped through the Twig `|raw` filter.
SCOPE: web/themes/custom/**/*.twig, web/modules/custom/**/templates/**/*.twig,
components/**/*.twig.
PREDICATE: violating iff GREP_COUNT(twigfile,'\|\s*raw\b') >= 1 and the same line lacks the
literal comment token `{# raw-safe: `.
ENFORCEMENT: AUDITOR_PROBE - the enumerated file set comes from
drupal-render:inspect_sdc_components and drupal-render:inspect_template_suggestions,
and the grep runs over that enumerated set (HOST: grep).
EXEMPTION: a line carrying `{# raw-safe: <reason> #}`.

PHP string formatting and translation:
- `@variable`: Escaped plain text (e.g. `@name`).
- `%variable`: HTML formatted and wrapped in `<em>` tags (e.g. `%title`).
- `:url`: Validated and escaped URL attribute (e.g. `:link`).
Rich Text Filtering: Use `Xss::filter()` or `Xss::filterAdmin()` only when rendering
verified HTML formatted text.