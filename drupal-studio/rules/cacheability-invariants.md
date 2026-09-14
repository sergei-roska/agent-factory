# Drupal Cacheability Invariants & Metadata Bubbling Rules

## 1. Cache Tags (Invalidation Discipline)

### CACHE-1 Entity Cache Tags
RULE: Any render array or response presenting entity data attaches that entity's cache tags.
SCOPE: any method returning an array containing `#markup`, `#theme` or `#type`, and any
controller returning a Response.
PREDICATE: violating iff the method body matches '\$[a-z_]+->(label|get|id)\(' AND
GREP_COUNT(method,'#cache.{0,20}tags') == 0 AND
GREP_COUNT(method,'addCacheableDependency') == 0.
ENFORCEMENT: AUDITOR_PROBE. DETECTION IS STATIC. It MUST NOT be bound to
drupal-render:inspect_render_array, which strips `#cache` and `#attached` from its
output by design (mcp-forge/drupal-render/bin/server.php:94). The detector enumerates
render-array-producing classes via drupal-static:find_plugin_classes and
drupal-static:find_controller_handlers, then greps those files.
EXEMPTION: a build explicitly marked `'#cache' => ['max-age' => 0]`.

Example (constructor-injected, conformant with CS-2):
```php
// Injected via constructor: EntityTypeManagerInterface $entityTypeManager
$build['#cache']['tags'] = $this->entityTypeManager
  ->getDefinition('node')
  ->getListCacheTags();
// e.g. ['node_list', 'node_list:article']
```

### CACHE-2 List Cache Tags
RULE: Collections, views and multi-entity queries attach the bundle list cache tag.
SCOPE: any method calling `loadMultiple(` or executing an entity query.
PREDICATE: violating iff the method calls `loadMultiple(` or `->execute()` on an entity query
AND GREP_COUNT(method,'getListCacheTags|_list') == 0.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: none.

### CACHE-3 Config Cache Tags
RULE: Output depending on configuration attaches `config:<name>` tags.
SCOPE: any method reading a config object.
PREDICATE: violating iff the method calls `->get('` on a config object AND
GREP_COUNT(method,'config:') == 0.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: none.

Custom blocks or components depending on configuration must attach configuration tags
(e.g. `['config:system.site']`).

## 2. Cache Contexts (Variation Discipline)

### CACHE-4 Cache Contexts
RULE: Declare the narrowest cache context that covers the actual variation.
SCOPE: any method building a render array or response that varies by request or user state.
COMPUTATION TABLE (normative; each row is a detector -> required context literal):
  output branches on `$account->hasPermission(` or `->access(`      -> 'user.permissions'
  output embeds user-unique data (`->getAccountName`, `->getEmail`) -> 'user'
  output varies by role only                                        -> 'user.roles'
  output reads route parameters                                     -> 'route'
  output reads a query argument `$request->query->get('X')`         -> 'url.query_args:X'
  output is language-dependent on dynamic content                   -> 'languages:language_interface'
  output is theme-dependent                                         -> 'theme'
PREDICATE: violating iff any left-hand detector matches in a method AND the corresponding
right-hand literal context string is absent from that method's `#cache` contexts.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: none. GRANULARITY SUB-RULE: `'url'` is a violation whenever `'route'` or
`'route.name'` suffices; PREDICATE: contexts contains 'url' and the method reads no
query argument.

## 3. Cache Max-Age (Time Sensitivity)

### CACHE-5 Max-Age
RULE: max-age is `Cache::PERMANENT` (-1) by default; volatile output declares an explicit
positive integer TTL in seconds; genuinely uncacheable output declares 0 and is
isolated into a lazy builder or SDC so `max-age: 0` does not bubble to the page.
SCOPE: any method setting `#cache`/`max-age` in a render array.
PREDICATE: violating iff a method sets `'max-age' => 0` AND the enclosing class is not a
lazy builder callback (no `#lazy_builder` in the same module) AND the method also
emits `#theme` or `#markup` for a full page or route response.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: lazy builders and SDC-scoped fragments.

Dynamic non-cacheable content (e.g. CSRF tokens, active shopping cart checkout steps) MUST
set `'max-age' => 0` and MUST be contained per the CACHE-5 exemption path.

## 4. Bubbleable Metadata & CacheableDependency

### CACHE-6 Bubbleable Metadata
RULE: In custom filters, tokens, and normalizers, pass cache metadata into the bubbleable
metadata object.
SCOPE: any filter, token, or normalizer receiving a `BubbleableMetadata $bubbleable_metadata`
parameter.
PREDICATE: a filter, token or normalizer that touches an entity and receives a
`BubbleableMetadata $bubbleable_metadata` parameter violates CACHE-6 iff it never calls
`addCacheTags(` or `addCacheContexts(`.
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: none.

Example:
```php
$bubbleable_metadata->addCacheTags($entity->getCacheTags())
  ->addCacheContexts(['languages:language_interface']);
```
Use `CacheableMetadata::createFromRenderArray($build)` or
`CacheableResponse::addCacheableDependency($entity)` to preserve cache metadata through
response pipelines.