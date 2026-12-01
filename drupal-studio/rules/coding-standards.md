# Drupal Coding Standards & Architecture Invariants

## 1. Strict Typing and File Initialization

### CS-1 Strict Types
RULE: Every authored PHP class or interface begins with `declare(strict_types=1);` as the first statement after the `<?php` tag.
SCOPE: web/modules/custom/**/src/**/*.php, web/themes/custom/**/src/**/*.php, tests/src/**/*.php
PREDICATE: a file violates CS-1 iff GREP_COUNT(file,'^declare\(strict_types=1\);$') == 0 OR the line index of that match is not exactly 1 greater than the line index of '^<\?php$', ignoring intervening blank and comment-only lines.
ENFORCEMENT: AUDITOR_PROBE via HOST: regex check; backstop via drupal-testing:run_quality_checks(project_root, checks:["phpcs"]).
EXEMPTION: none.

### CS-5 ASCII Encoding
RULE: All repository and project files use 100% 7-bit ASCII English. Zero book typography (no em-dashes, en-dashes, curly quotation marks, or ellipsis glyphs).
SCOPE: all repository files.
PREDICATE: NO_MATCH(file,'[^\x00-\x7F]').
ENFORCEMENT: AUDITOR_PROBE.
EXEMPTION: none.

### CS-4 PSR-4 Namespacing
RULE: Namespacing strictly follows PSR-4 matching directory layout under `web/modules/custom/{module}/src/` or `web/themes/custom/{theme}/`.
SCOPE: web/modules/custom/**/src/**/*.php, web/themes/custom/**/src/**/*.php.
PREDICATE: violating iff the declared `namespace` statement does not match the directory path segments following `src/`.
ENFORCEMENT: PHPCS_SNIFF (PSR4 sniff) via drupal-testing:run_quality_checks(project_root, checks:["phpcs"]).
EXEMPTION: none.

## 2. Object-Oriented Discipline and Dependency Injection

### CS-2 Dependency Injection Over Static Container Access
RULE: Inside an object-oriented class, resolve services by injection. Never call
`\Drupal::service()`, `\Drupal::database()`, `\Drupal::entityTypeManager()`,
`\Drupal::currentUser()`, `\Drupal::config()`, `\Drupal::entityQuery()`, or any other
`\Drupal::` static accessor.
SCOPE: any PHP file containing a class, interface, trait or enum declaration.
PREDICATE: a site violates CS-2 iff it matches '\\Drupal::' AND the enclosing file matches
'^\s*(final |abstract |readonly )*(class|trait|enum|interface)\s' AND the match is not
inside a function whose name matches
'^(hook_[a-z0-9_]+|[a-z0-9_]+_(update|post_update)_[0-9]+)$'.
Detector composition used by the auditor:
HOST: grep for '\\Drupal::' across classes,
cross-referenced against drupal-static:find_plugin_classes and
drupal-static:find_service_definitions to keep only OOP sites.
ENFORCEMENT: PHPSTAN_RULE (mglaman/phpstan-drupal level 5+) via
drupal-testing:run_quality_checks(project_root, checks:["phpstan"]); AUDITOR_PROBE.
EXEMPTION: PROCEDURAL CONTEXT CARVE-OUT (D-37): The ban is scoped to object-oriented
classes. Procedural contexts - `hook_update_N()`, `hook_post_update_NAME()`, `*.module`
files, `*.theme` files and `*.install` files - are EXEMPT, because no container
injection point exists in a procedural function. The flagship batching template in
`skills/update-hook-safety/SKILL.md` relies on this exemption and is conformant.

Plugin and Controller Injection: Use `ContainerInjectionInterface` or
`create(ContainerInterface $container, array $configuration, $plugin_id, $plugin_definition)`
to resolve services. Service Constructor Injection: pass typed dependencies into the
constructor and store them in typed, readonly or private properties.

### CS-7 Constructor Property Promotion
RULE: Constructor Property Promotion: use constructor property promotion (a PHP 8.1 language
feature, available throughout the PHP 8.3-8.4 baseline) with explicit type declarations:
```php
public function __construct(
  protected readonly EntityTypeManagerInterface $entityTypeManager,
  protected readonly Connection $database,
) {}
```
SCOPE: web/modules/custom/**/*.php, web/themes/custom/**/*.php.
PREDICATE: violating iff a constructor assigns constructor parameters to properties via
body statements instead of promoted parameters.
ENFORCEMENT: PHPCS_SNIFF; AUDITOR_PROBE.
EXEMPTION: none.

## 3. Native PHP 8 Attributes (Drupal 10.3+ and Drupal 11)

### CS-3 Native PHP 8 Attributes
RULE: Plugin discovery uses native PHP 8 attributes. Legacy docblock annotations are
prohibited as authored code.
- Blocks: `#[Block(id: 'custom_block', admin_label: new TranslatableMarkup('Custom Block'))]`
- Field Formatters: `#[FieldFormatter(id: 'custom_formatter', label: new TranslatableMarkup('Custom Formatter'), field_types: ['string'])]`
- Field Widgets: `#[FieldWidget(id: 'custom_widget', label: new TranslatableMarkup('Custom Widget'), field_types: ['string'])]`
- Queue Workers: `#[QueueWorker(id: 'custom_queue', title: new TranslatableMarkup('Custom Queue'))]`
- Actions: `#[Action(id: 'custom_action', label: new TranslatableMarkup('Custom Action'), type: 'node')]`
SCOPE: web/modules/custom/**/src/Plugin/**/*.php
PREDICATE: violating iff
GREP_COUNT(file,'^\s*\*\s*@(Block|FieldFormatter|FieldWidget|Filter|QueueWorker|Action)\b') >= 1
ENFORCEMENT: PHPSTAN_RULE + AUDITOR_PROBE.
EXEMPTION: occurrences inside a fenced block captioned "Negative Counter-Example" or inside
a `prohibited_output_patterns` array are NOT violations.

## 4. Modern PHP Features and Code Quality

### CS-6 Formatting
RULE: PHP is enforced with PHPCS `Drupal` and `DrupalPractice` standards (2-space indentation,
braces on new line for classes/methods); YAML uses 2-space indentation, no tabs, and is valid
against Drupal Core config schema definitions.
SCOPE: web/modules/custom/**/*.php, web/themes/custom/**/*.php, **/*.yml.
PREDICATE: run_quality_checks(project_root, checks:["phpcs"]) returns zero findings of severity error or
warning.
ENFORCEMENT: PHPCS_SNIFF via drupal-testing:run_quality_checks(project_root, checks:["phpcs"]).
EXEMPTION: none.

Additional conventions (non-gated, convention only):
1. Match Expressions: Prefer PHP 8 `match()` expressions over loose `switch` statements.
2. Nullsafe Operator: Use `$entity?->id()` where nullability is expected and handled.
3. String Translations:
   - Inside classes: `$this->t('User @name updated', ['@name' => $name])`
   - Procedural (hooks only): `t('Welcome to @site', ['@site' => $site_name])`
   - Static string literals in attributes: `new TranslatableMarkup('Label')`
ENFORCEMENT: CONVENTION_ONLY.
EXEMPTION: none.

## Version Baseline
Target platform: Drupal core 10.3+ and 11.x. PHP 8.3-8.4. Drush 13 (minimum 13.0).