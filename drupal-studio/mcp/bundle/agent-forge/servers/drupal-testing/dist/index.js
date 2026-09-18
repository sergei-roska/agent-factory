#!/usr/bin/env node

// servers/drupal-testing/src/index.ts
import { readFileSync } from "node:fs";
import { dirname as dirname3, resolve as resolve8 } from "node:path";
import { fileURLToPath } from "node:url";

// packages/mcp-core/src/contracts/base.ts
import { z } from "zod";
var VerbositySchema = z.enum(["minimal", "normal", "diagnostic", "raw"]).default("minimal");
var PaginationArgsSchema = z.object({
  limit: z.number().int().min(1).max(1e3).default(50).describe("Maximum number of items to return."),
  cursor: z.string().optional().describe("Opaque cursor for keyset pagination."),
  offset: z.number().int().min(0).optional().describe("Offset-based pagination alternative to cursor."),
  sort: z.string().optional().describe("Field name to sort by."),
  sort_direction: z.enum(["ASC", "DESC"]).default("ASC").describe("Sort direction.")
});
var FilterArgsSchema = z.object({
  query: z.string().optional().describe("Free-text search query."),
  filters: z.record(z.string(), z.unknown()).optional().describe("Key-value filters specific to the tool domain.")
});
var ProjectionArgsSchema = z.object({
  fields: z.array(z.string()).optional().describe("Include only these fields in each item."),
  exclude_fields: z.array(z.string()).optional().describe("Exclude these fields from each item."),
  expand: z.array(z.string()).optional().describe("Expand nested references for these fields.")
});
var NoiseControlArgsSchema = z.object({
  verbosity: VerbositySchema,
  summary_only: z.boolean().default(false).describe("Return only the summary field, omit data array."),
  include_counts: z.boolean().default(true).describe("Include count metadata in the response."),
  exclude_noise: z.boolean().default(true).describe("Suppress common Drupal metadata noise.")
});
var WindowingArgsSchema = z.object({
  max_chars: z.number().int().min(100).max(1e5).default(1e4).describe("Maximum character length for large text payloads."),
  start_char: z.number().int().min(0).default(0).describe("Start offset within the text payload."),
  end_char: z.number().int().optional().describe("End offset within the text payload."),
  truncate_strategy: z.enum(["head", "middle", "tail"]).default("tail").describe("Where to truncate when payload exceeds max_chars.")
});
var SharedArgsSchema = PaginationArgsSchema.merge(FilterArgsSchema).merge(ProjectionArgsSchema).merge(NoiseControlArgsSchema).merge(WindowingArgsSchema);

// packages/mcp-core/src/contracts/response.ts
import { z as z2 } from "zod";
var PaginationMetaSchema = z2.object({
  total: z2.number().int().min(0).describe("Total number of items available."),
  returned: z2.number().int().min(0).describe("Number of items in this response."),
  limit: z2.number().int().min(1).describe("Limit used for this request."),
  next_cursor: z2.string().nullable().default(null).describe("Cursor for the next page, or null if this is the last page."),
  has_more: z2.boolean().default(false).describe("Whether additional pages exist.")
});
var WindowMetaSchema = z2.object({
  start_char: z2.number().int().min(0).default(0),
  end_char: z2.number().int().min(0),
  total_chars: z2.number().int().min(0),
  truncated: z2.boolean().default(false),
  truncate_strategy: z2.enum(["head", "middle", "tail"]).optional()
});
var NoiseControlMetaSchema = z2.object({
  verbosity: z2.string(),
  excluded: z2.array(z2.string()).default([]).describe("List of field names or categories that were excluded.")
});
var SourceOfTruthSchema = z2.enum([
  "runtime",
  // Live Drupal API
  "config_sync",
  // Exported YAML config
  "codebase",
  // PHP/Twig files
  "database",
  // Direct DB query
  "browser",
  // Browser/DOM observation
  "mixed"
  // Multiple sources
]);
var McpResponseEnvelopeSchema = z2.object({
  summary: z2.string().describe("One-line human-readable explanation of the result."),
  data: z2.array(z2.unknown()).default([]).describe("Array of result items."),
  pagination: PaginationMetaSchema.optional().describe("Pagination metadata. Present on list/search tools."),
  window: WindowMetaSchema.optional().describe("Windowing metadata. Present when text payloads are bounded."),
  noise_control: NoiseControlMetaSchema.optional().describe("Noise control metadata showing what was filtered."),
  source_of_truth: SourceOfTruthSchema.optional().describe("Where this data originated."),
  warnings: z2.array(z2.string()).optional().describe("Non-fatal warnings about the response (e.g. truncated, stale).")
});
function buildEnvelope(opts) {
  const total = opts.total ?? opts.data.length;
  const returned = opts.data.length;
  const limit = opts.limit ?? returned;
  const hasMore = total > opts.data.length;
  const envelope = {
    summary: opts.summary,
    data: opts.data
  };
  if (opts.total !== void 0 || opts.limit !== void 0 || opts.cursor !== void 0) {
    envelope.pagination = {
      total,
      returned,
      limit,
      next_cursor: opts.cursor ?? null,
      has_more: hasMore
    };
  }
  if (opts.verbosity || opts.excluded && opts.excluded.length > 0) {
    envelope.noise_control = {
      verbosity: opts.verbosity ?? "minimal",
      excluded: opts.excluded ?? []
    };
  }
  if (opts.source) {
    envelope.source_of_truth = opts.source;
  }
  if (opts.warnings && opts.warnings.length > 0) {
    envelope.warnings = opts.warnings;
  }
  return envelope;
}

// packages/mcp-core/src/contracts/n8n.ts
import { z as z3 } from "zod";
var WorkflowTriggerArgsObject = z3.object({
  workflow_id: z3.string().optional().describe("The ID or Slug of the n8n workflow to trigger (use for API triggers)."),
  webhook_path: z3.string().optional().describe("The custom path of the n8n Webhook node (use for direct webhook triggers)."),
  payload: z3.record(z3.string(), z3.unknown()).optional().describe("Input data for the workflow."),
  sync: z3.boolean().default(false).describe("If true, waits for workflow completion (only for short-running tasks)."),
  priority: z3.enum(["high", "normal", "low"]).default("normal").describe("Execution priority for the workflow.")
});
var WorkflowTriggerArgsSchema = WorkflowTriggerArgsObject.refine((data) => data.workflow_id || data.webhook_path, {
  message: "Either workflow_id or webhook_path must be provided",
  path: ["workflow_id"]
});
var WorkflowStatusArgsSchema = z3.object({
  execution_id: z3.string().describe("The unique identifier for the workflow execution (returned by trigger).")
});
var WorkflowListArgsSchema = SharedArgsSchema.extend({
  tags: z3.array(z3.string()).optional().describe('Filter workflows by tags (e.g., ["agent-forge-safe"]).')
});
var WorkflowExecutionStatusSchema = z3.enum([
  "started",
  "queued",
  "running",
  "success",
  "failed",
  "waiting_for_input",
  "canceled"
]);
var WorkflowResponseSchema = z3.object({
  execution_id: z3.string(),
  status: WorkflowExecutionStatusSchema,
  progress: z3.number().min(0).max(100).optional(),
  last_node: z3.string().optional(),
  output: z3.record(z3.string(), z3.unknown()).optional(),
  error: z3.string().optional()
});
var WorkflowMetadataSchema = z3.object({
  id: z3.string(),
  name: z3.string(),
  description: z3.string().optional(),
  active: z3.boolean(),
  tags: z3.array(z3.string()).default([]),
  input_schema: z3.record(z3.string(), z3.unknown()).optional()
});

// packages/mcp-core/src/errors.ts
var McpError = class extends Error {
  code;
  details;
  recoverable;
  constructor(code, message, options) {
    super(message);
    this.name = "McpError";
    this.code = code;
    this.details = options?.details;
    this.recoverable = options?.recoverable ?? false;
  }
  /**
   * Serialize to a structured object suitable for MCP error responses.
   */
  toJSON() {
    return {
      error: this.code,
      message: this.message,
      recoverable: this.recoverable,
      ...this.details ? { details: this.details } : {}
    };
  }
};

// packages/mcp-core/src/server/createServer.ts
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";

// packages/mcp-core/src/server/foundationTools.ts
function getFoundationTools(manifest2, domainTools) {
  return [
    // ---- health_check ----
    {
      name: "health_check",
      description: "Return server metadata, version, tool count, and transport readiness.",
      inputSchema: {},
      handler: async () => buildEnvelope({
        summary: `${manifest2.id} v${manifest2.version} is ready.`,
        data: [{
          id: manifest2.id,
          name: manifest2.name ?? manifest2.id,
          version: manifest2.version,
          domain: manifest2.domain,
          source_of_truth: manifest2.source_of_truth ?? "unknown",
          tool_count: domainTools.length + 4,
          // domain tools + 4 foundation tools
          status: "ready",
          timestamp: (/* @__PURE__ */ new Date()).toISOString()
        }],
        source: "runtime"
      })
    },
    // ---- describe_server_contract ----
    {
      name: "describe_server_contract",
      description: "Return server domain, prohibitions, default settings, and boundary rules.",
      inputSchema: {},
      handler: async () => buildEnvelope({
        summary: `Contract for ${manifest2.id}: ${manifest2.domain}`,
        data: [{
          domain: manifest2.domain,
          description: manifest2.description ?? "",
          source_of_truth: manifest2.source_of_truth ?? "unknown",
          prohibitions: manifest2.prohibitions,
          defaults: manifest2.defaults,
          related_servers: manifest2.related_servers
        }],
        source: "runtime"
      })
    },
    // ---- list_server_tools ----
    {
      name: "list_server_tools",
      description: "Return compact metadata for every tool registered on this server.",
      inputSchema: {},
      handler: async () => {
        const allTools = [...domainTools];
        const toolMeta = allTools.map((t) => ({
          name: t.name,
          description: t.description
        }));
        const foundationMeta = [
          { name: "health_check", description: "Return server metadata, version, tool count, and transport readiness." },
          { name: "describe_server_contract", description: "Return server domain, prohibitions, default settings, and boundary rules." },
          { name: "list_server_tools", description: "Return compact metadata for every tool registered on this server." },
          { name: "explain_response_controls", description: "Explain supported projection, truncation, windowing, and verbosity controls." }
        ];
        return buildEnvelope({
          summary: `${manifest2.id} exposes ${toolMeta.length + foundationMeta.length} tools.`,
          data: [...foundationMeta, ...toolMeta],
          total: toolMeta.length + foundationMeta.length,
          source: "runtime"
        });
      }
    },
    // ---- explain_response_controls ----
    {
      name: "explain_response_controls",
      description: "Explain supported projection, truncation, windowing, and verbosity controls for this server.",
      inputSchema: {},
      handler: async () => buildEnvelope({
        summary: "Response control reference for agent callers.",
        data: [{
          verbosity: {
            levels: ["minimal", "normal", "diagnostic", "raw"],
            default: manifest2.defaults.verbosity,
            description: 'Controls response detail level. Use "minimal" (default) for discovery, "diagnostic" or "raw" for debugging.'
          },
          pagination: {
            args: ["limit", "cursor", "offset", "sort", "sort_direction"],
            default_limit: manifest2.defaults.limit,
            description: "All list tools support cursor or offset pagination."
          },
          projection: {
            args: ["fields", "exclude_fields", "expand"],
            description: 'Include or exclude specific fields. Use "expand" to inline nested references.'
          },
          windowing: {
            args: ["max_chars", "start_char", "end_char", "truncate_strategy"],
            strategies: ["head", "middle", "tail"],
            default_max_chars: 1e4,
            description: "Bound large text payloads. Response includes window metadata when truncated."
          },
          noise_control: {
            args: ["summary_only", "include_counts", "exclude_noise"],
            description: 'Suppress Drupal metadata noise. "summary_only" returns only the summary string.'
          }
        }],
        source: "runtime"
      })
    }
  ];
}

// packages/mcp-core/src/server/createServer.ts
function createMcpServer(options) {
  const { manifest: manifest2, tools = [] } = options;
  const server2 = new McpServer(
    { name: manifest2.id, version: manifest2.version },
    { capabilities: { logging: {} } }
  );
  const foundationTools = getFoundationTools(manifest2, tools);
  for (const tool of foundationTools) {
    registerTool(server2, tool);
  }
  for (const tool of tools) {
    registerTool(server2, tool);
  }
  return server2;
}
function registerTool(server2, tool) {
  server2.tool(
    tool.name,
    tool.description,
    tool.inputSchema,
    async (args) => {
      try {
        const result = await tool.handler(args);
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(result, null, 2)
            }
          ]
        };
      } catch (error) {
        const errorPayload = error instanceof McpError ? error.toJSON() : { error: "INTERNAL_ERROR", message: error instanceof Error ? error.message : String(error) };
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(errorPayload, null, 2)
            }
          ],
          isError: true
        };
      }
    }
  );
}
async function startServer(server2) {
  const transport = new StdioServerTransport();
  await server2.connect(transport);
  console.error(`[MCP] Server connected via stdio`);
}

// packages/mcp-core/src/server/manifest.ts
import { z as z4 } from "zod";
var ServerManifestSchema = z4.object({
  /** Machine name matching the server directory. */
  id: z4.string(),
  /** SemVer string. */
  version: z4.string(),
  /** Human-readable display name. */
  name: z4.string().optional(),
  /** One-line description of the server's purpose. */
  description: z4.string().optional(),
  /** MCP capability flags. */
  capabilities: z4.object({
    tools: z4.boolean().default(true),
    resources: z4.boolean().default(false),
    prompts: z4.boolean().default(false)
  }).default({ tools: true, resources: false, prompts: false }),
  /** Domain of truth this server owns (from the blueprint). */
  domain: z4.string(),
  /** Actions this server must never perform (boundary rules). */
  prohibitions: z4.array(z4.string()).default([]),
  /** Default argument values applied to all tools unless overridden. */
  defaults: z4.object({
    verbosity: z4.enum(["minimal", "normal", "diagnostic", "raw"]).default("minimal"),
    summary_only: z4.boolean().default(false),
    include_counts: z4.boolean().default(true),
    exclude_noise: z4.boolean().default(true),
    limit: z4.number().int().min(1).max(1e3).default(50)
  }).default({
    verbosity: "minimal",
    summary_only: false,
    include_counts: true,
    exclude_noise: true,
    limit: 50
  }),
  /** Source of truth this server primarily uses. */
  source_of_truth: z4.enum([
    "runtime",
    "config_sync",
    "codebase",
    "database",
    "browser",
    "mixed"
  ]).optional(),
  /** Servers this server may cross-reference (for documentation only). */
  related_servers: z4.array(z4.string()).default([])
});
function parseManifest(raw) {
  return ServerManifestSchema.parse(raw);
}

// servers/drupal-testing/src/config.ts
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
var DEFAULT_CONFIG = {
  artifact_dir: ".agent-forge/artifacts/drupal-testing",
  default_executor: "auto",
  allowed_executors: ["local", "lando", "ddev"],
  allowed_test_db_fingerprints: [],
  allowed_package_scripts: ["test", "test:unit", "test:js"],
  default_timeout_ms: 9e5,
  max_timeout_ms: 36e5,
  max_output_bytes: 2 * 1024 * 1024,
  max_run_bytes: 50 * 1024 * 1024,
  retention_days: 14,
  allow_network_checks: false
};
function finiteInt(value, fallback, min, max) {
  return typeof value === "number" && Number.isFinite(value) ? Math.min(max, Math.max(min, Math.floor(value))) : fallback;
}
function stringArray(value, fallback) {
  return Array.isArray(value) && value.every((item) => typeof item === "string") ? [...new Set(value)] : fallback;
}
async function loadTestingConfig(projectRoot) {
  const configPath = resolve(projectRoot, ".drupal-testing.json");
  let raw = {};
  try {
    raw = JSON.parse(await readFile(configPath, "utf8"));
  } catch (error) {
    const code = error.code;
    if (code !== "ENOENT") {
      throw new Error("Invalid .drupal-testing.json: " + (error instanceof Error ? error.message : String(error)));
    }
  }
  const allowedExecutors = stringArray(raw.allowed_executors, DEFAULT_CONFIG.allowed_executors).filter((item) => item === "local" || item === "lando" || item === "ddev");
  const defaultExecutor = raw.default_executor;
  const normalizedDefault = defaultExecutor === "local" || defaultExecutor === "lando" || defaultExecutor === "ddev" || defaultExecutor === "auto" ? defaultExecutor : DEFAULT_CONFIG.default_executor;
  return {
    artifact_dir: typeof raw.artifact_dir === "string" && raw.artifact_dir.trim() ? raw.artifact_dir : DEFAULT_CONFIG.artifact_dir,
    default_executor: normalizedDefault,
    allowed_executors: allowedExecutors.length ? allowedExecutors : DEFAULT_CONFIG.allowed_executors,
    allowed_test_db_fingerprints: stringArray(
      raw.allowed_test_db_fingerprints,
      DEFAULT_CONFIG.allowed_test_db_fingerprints
    ),
    allowed_package_scripts: stringArray(raw.allowed_package_scripts, DEFAULT_CONFIG.allowed_package_scripts),
    default_timeout_ms: finiteInt(
      raw.default_timeout_ms,
      DEFAULT_CONFIG.default_timeout_ms,
      1e3,
      DEFAULT_CONFIG.max_timeout_ms
    ),
    max_timeout_ms: finiteInt(
      raw.max_timeout_ms,
      DEFAULT_CONFIG.max_timeout_ms,
      1e3,
      36e5
    ),
    max_output_bytes: finiteInt(
      raw.max_output_bytes,
      DEFAULT_CONFIG.max_output_bytes,
      1024,
      10 * 1024 * 1024
    ),
    max_run_bytes: finiteInt(
      raw.max_run_bytes,
      DEFAULT_CONFIG.max_run_bytes,
      1024,
      250 * 1024 * 1024
    ),
    retention_days: finiteInt(raw.retention_days, DEFAULT_CONFIG.retention_days, 1, 365),
    allow_network_checks: raw.allow_network_checks === true
  };
}
function resolveTimeout(config, requested) {
  const value = requested ?? config.default_timeout_ms;
  return Math.min(config.max_timeout_ms, Math.max(1e3, Math.floor(value)));
}

// servers/drupal-testing/src/contracts/schemas.ts
import { z as z5 } from "zod";

// servers/drupal-testing/src/runtime/quality.ts
import { access as access3 } from "node:fs/promises";
import { constants as constants3 } from "node:fs";
import { resolve as resolve6 } from "node:path";

// servers/drupal-testing/src/runtime/artifacts.ts
import { createHash as createHash2, randomUUID } from "node:crypto";
import {
  mkdir,
  readFile as readFile2,
  readdir,
  rm,
  stat as stat2,
  writeFile
} from "node:fs/promises";
import { basename, relative as relative2, resolve as resolve3 } from "node:path";

// servers/drupal-testing/src/runtime/safety.ts
import { createHash } from "node:crypto";
import { realpath, stat } from "node:fs/promises";
import { dirname, isAbsolute, relative, resolve as resolve2 } from "node:path";
var SECRET_PATTERNS = [
  [/\b(BEARER\s+)[A-Za-z0-9._~+\/=-]+/gi, "$1[REDACTED]"],
  [/\b(password|passwd|pwd|token|secret|api[_-]?key)\s*[=:]\s*([^\s"'&]+)/gi, "$1=[REDACTED]"],
  [/(https?:\/\/[^:\s\/]+:)[^@\s\/]+@/gi, "$1[REDACTED]@"],
  [/(mysql|pgsql|postgres|sqlite):\/\/([^:\s\/]+):([^@\s\/]+)@/gi, "$1://$2:[REDACTED]@"],
  [/\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b/g, "[REDACTED_JWT]"]
];
function redactSecrets(value) {
  return SECRET_PATTERNS.reduce(
    (current, [pattern, replacement]) => current.replace(pattern, replacement),
    value
  );
}
async function resolveProjectRoot(input) {
  if (!isAbsolute(input)) {
    throw new Error("project_root must be an absolute path.");
  }
  const canonical = await realpath(input);
  const info = await stat(canonical);
  if (!info.isDirectory()) {
    throw new Error("project_root must resolve to a directory.");
  }
  return canonical;
}
function resolveInside(root, candidate) {
  const absolute = isAbsolute(candidate) ? resolve2(candidate) : resolve2(root, candidate);
  const rel = relative(root, absolute);
  if (rel === ".." || rel.startsWith("../") || isAbsolute(rel)) {
    throw new Error("Path escapes project_root: " + candidate);
  }
  return absolute;
}
async function resolveSafeWritePath(root, candidate) {
  const absolute = resolveInside(root, candidate);
  const canonicalRoot = await realpath(root);
  let ancestor = dirname(absolute);
  while (true) {
    try {
      const canonicalAncestor = await realpath(ancestor);
      const rel = relative(canonicalRoot, canonicalAncestor);
      if (rel === ".." || rel.startsWith("../") || isAbsolute(rel)) {
        throw new Error("Write path traverses a symlink outside project_root: " + candidate);
      }
      return absolute;
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
      const parent = dirname(ancestor);
      if (parent === ancestor) {
        throw new Error("Cannot resolve a safe ancestor for write path: " + candidate);
      }
      ancestor = parent;
    }
  }
}
function normalizeRelativePath(root, candidate) {
  return relative(root, resolveInside(root, candidate)).split("\\").join("/");
}
function databaseFingerprint(connection) {
  try {
    const url = new URL(connection);
    const descriptor = [
      url.protocol.replace(":", ""),
      url.hostname || "local",
      url.port || "default",
      url.pathname.replace(/^\/+/, "") || "default",
      url.username || "default"
    ].join("|");
    return {
      fingerprint: createHash("sha256").update(descriptor).digest("hex"),
      descriptor: [
        url.protocol.replace(":", ""),
        url.hostname || "local",
        url.port || "default",
        url.pathname.replace(/^\/+/, "") || "default",
        url.username || "default"
      ].join(":")
    };
  } catch {
    const descriptor = connection.replace(/:[^:@/\s]+@/, ":[REDACTED]@");
    return {
      fingerprint: createHash("sha256").update(descriptor).digest("hex"),
      descriptor: redactSecrets(descriptor)
    };
  }
}
function boundedText(value, maxBytes) {
  const bytes = Buffer.byteLength(value, "utf8");
  if (bytes <= maxBytes) return { text: value, truncated: false };
  const buffer = Buffer.from(value, "utf8").subarray(0, maxBytes);
  return { text: buffer.toString("utf8") + "\n[output truncated]", truncated: true };
}
function safeIdentifier(value, label) {
  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(value)) {
    throw new Error(label + " must contain only letters, digits, and underscores and cannot start with a digit.");
  }
  return value;
}

// servers/drupal-testing/src/runtime/artifacts.ts
var RUN_ID_PATTERN = /^(?:test|quality)-[0-9a-f-]{36}$/;
var ArtifactStore = class {
  constructor(projectRoot, config) {
    this.projectRoot = projectRoot;
    this.config = config;
    this.root = resolveInside(projectRoot, config.artifact_dir);
  }
  projectRoot;
  config;
  root;
  async initialize() {
    await resolveSafeWritePath(this.projectRoot, this.config.artifact_dir);
    await mkdir(this.root, { recursive: true });
    await this.cleanupExpired();
  }
  async createRun(kind) {
    await this.initialize();
    const testRunId = kind + "-" + randomUUID();
    const directory = resolveInside(this.root, testRunId);
    await mkdir(directory, { recursive: false });
    return { test_run_id: testRunId, directory };
  }
  async writeText(testRunId, name, content) {
    const directory = this.runDirectory(testRunId);
    const safeName = basename(name);
    const bounded = boundedText(redactSecrets(content), this.config.max_run_bytes);
    const path = resolveInside(directory, safeName);
    await writeFile(path, bounded.text, "utf8");
    return {
      relative_path: relative2(this.root, path).split("\\").join("/"),
      truncated: bounded.truncated
    };
  }
  async writeJson(testRunId, name, value) {
    const serialized = JSON.stringify(value, null, 2) + "\n";
    const result = await this.writeText(testRunId, name, serialized);
    return result.relative_path;
  }
  async writeManifest(manifest2) {
    return this.writeJson(manifest2.test_run_id, "manifest.json", manifest2);
  }
  async readManifest(testRunId) {
    const path = resolveInside(this.runDirectory(testRunId), "manifest.json");
    return JSON.parse(await readFile2(path, "utf8"));
  }
  async collect(testRunId, includeOutput, maxChars) {
    const directory = this.runDirectory(testRunId);
    const manifest2 = await this.readManifest(testRunId);
    const entries = (await readdir(directory, { withFileTypes: true })).filter((entry) => entry.isFile()).sort((a, b) => a.name.localeCompare(b.name));
    const artifacts = [];
    for (const entry of entries) {
      const path = resolveInside(directory, entry.name);
      const bytes = await readFile2(path);
      const item = {
        name: entry.name,
        relative_path: relative2(this.root, path).split("\\").join("/"),
        size_bytes: bytes.byteLength,
        sha256: createHash2("sha256").update(bytes).digest("hex")
      };
      if (includeOutput && (entry.name === "stdout.log" || entry.name === "stderr.log")) {
        const bounded = boundedText(bytes.toString("utf8"), maxChars);
        item.excerpt = bounded.text;
        item.truncated = bounded.truncated;
      }
      artifacts.push(item);
    }
    const names = new Set(entries.map((entry) => entry.name));
    const optionalSources = [
      ["junit.xml", "PHPUnit JUnit XML"],
      ["watchdog.json", "watchdog evidence"],
      ["browser-trace.zip", "browser trace"],
      ["screenshots", "browser screenshots"],
      ["sql.log", "SQL instrumentation log"]
    ];
    return {
      manifest: manifest2,
      artifacts,
      unavailable_sources: optionalSources.filter(([name]) => !names.has(name)).map(([, label]) => label + " unavailable for this run")
    };
  }
  runDirectory(testRunId) {
    if (!RUN_ID_PATTERN.test(testRunId)) {
      throw new Error("Invalid test_run_id.");
    }
    return resolveInside(this.root, testRunId);
  }
  async cleanupExpired() {
    const cutoff = Date.now() - this.config.retention_days * 24 * 60 * 60 * 1e3;
    let entries;
    try {
      entries = await readdir(this.root, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (!entry.isDirectory() || !RUN_ID_PATTERN.test(entry.name)) continue;
      const path = resolve3(this.root, entry.name);
      try {
        const info = await stat2(path);
        if (info.mtimeMs < cutoff) {
          await rm(path, { recursive: true, force: true });
        }
      } catch {
      }
    }
  }
};

// servers/drupal-testing/src/runtime/environment.ts
import { access, readFile as readFile3 } from "node:fs/promises";
import { constants } from "node:fs";
import { resolve as resolve4 } from "node:path";
import { spawn } from "node:child_process";
async function exists(path) {
  try {
    await access(path, constants.F_OK);
    return true;
  } catch {
    return false;
  }
}
async function commandAvailable(command, args, cwd) {
  return await new Promise((resolveResult) => {
    let settled = false;
    const child = spawn(command, args, {
      cwd,
      env: process.env,
      shell: false,
      stdio: "ignore"
    });
    const timer = setTimeout(() => {
      child.kill("SIGTERM");
      if (!settled) {
        settled = true;
        resolveResult(false);
      }
    }, 5e3);
    timer.unref();
    child.on("error", () => {
      if (!settled) {
        settled = true;
        clearTimeout(timer);
        resolveResult(false);
      }
    });
    child.on("close", (code) => {
      if (!settled) {
        settled = true;
        clearTimeout(timer);
        resolveResult(code === 0);
      }
    });
  });
}
async function firstExisting(paths) {
  for (const path of paths) {
    if (await exists(path)) return path;
  }
  return void 0;
}
async function resolveExecutor(projectRoot, requested, config) {
  let executor;
  const choice = requested === "auto" ? config.default_executor : requested;
  if (choice !== "auto") {
    executor = choice;
  } else if (await exists(resolve4(projectRoot, ".lando.yml"))) {
    executor = "lando";
  } else if (await exists(resolve4(projectRoot, ".ddev"))) {
    executor = "ddev";
  } else {
    executor = "local";
  }
  if (!config.allowed_executors.includes(executor)) {
    throw new Error("Executor is not allowlisted by .drupal-testing.json: " + executor);
  }
  return executor;
}
async function readPhpunitEnvironment(projectRoot) {
  const file = await firstExisting([
    resolve4(projectRoot, "phpunit.xml"),
    resolve4(projectRoot, "phpunit.xml.dist"),
    resolve4(projectRoot, "web/core/phpunit.xml"),
    resolve4(projectRoot, "web/core/phpunit.xml.dist"),
    resolve4(projectRoot, "docroot/core/phpunit.xml"),
    resolve4(projectRoot, "docroot/core/phpunit.xml.dist")
  ]);
  if (!file) return {};
  const xml = await readFile3(file, "utf8");
  const values = {};
  const envPattern = /<env\s+name=["']([^"']+)["']\s+value=["']([^"']*)["'][^>]*>/g;
  let match;
  while ((match = envPattern.exec(xml)) !== null) {
    values[match[1]] = match[2];
  }
  return values;
}
async function inspectEnvironment(projectRoot, requestedExecutor, config) {
  const executor = await resolveExecutor(projectRoot, requestedExecutor, config);
  const phpunit = await firstExisting([
    resolve4(projectRoot, "vendor/bin/phpunit"),
    resolve4(projectRoot, "web/core/vendor/bin/phpunit"),
    resolve4(projectRoot, "docroot/core/vendor/bin/phpunit")
  ]);
  const autoloader = await firstExisting([
    resolve4(projectRoot, "vendor/autoload.php"),
    resolve4(projectRoot, "autoload.php")
  ]);
  const phpunitEnv = await readPhpunitEnvironment(projectRoot);
  const simpletestDb = process.env.SIMPLETEST_DB || phpunitEnv.SIMPLETEST_DB;
  const baseUrl = process.env.SIMPLETEST_BASE_URL || phpunitEnv.SIMPLETEST_BASE_URL;
  const webdriver = process.env.MINK_DRIVER_ARGS_WEBDRIVER || process.env.DRUPAL_TEST_WEBDRIVER_HOSTNAME || phpunitEnv.MINK_DRIVER_ARGS_WEBDRIVER || phpunitEnv.DRUPAL_TEST_WEBDRIVER_HOSTNAME;
  const db = simpletestDb ? databaseFingerprint(simpletestDb) : void 0;
  const dbAllowed = db ? config.allowed_test_db_fingerprints.includes(db.fingerprint) : false;
  const packageManager = await exists(resolve4(projectRoot, "pnpm-lock.yaml")) ? "pnpm" : await exists(resolve4(projectRoot, "yarn.lock")) ? "yarn" : await exists(resolve4(projectRoot, "package.json")) ? "npm" : void 0;
  const jsRunner = await firstExisting([
    resolve4(projectRoot, "node_modules/.bin/vitest"),
    resolve4(projectRoot, "node_modules/.bin/jest")
  ]);
  const phpRuntimeAvailable = executor === "local" ? await commandAvailable("php", ["--version"], projectRoot) : executor === "lando" ? await commandAvailable("lando", ["php", "--version"], projectRoot) : await commandAvailable("ddev", ["exec", "php", "--version"], projectRoot);
  const javascriptExecutorSupported = executor === "local";
  const prerequisites = {
    unit: [
      ["PHP runtime available through selected executor", phpRuntimeAvailable],
      ["PHPUnit executable", Boolean(phpunit)],
      ["Composer autoloader", Boolean(autoloader)]
    ],
    kernel: [
      ["PHP runtime available through selected executor", phpRuntimeAvailable],
      ["PHPUnit executable", Boolean(phpunit)],
      ["Composer autoloader", Boolean(autoloader)],
      ["SIMPLETEST_DB configured", Boolean(simpletestDb)],
      ["SIMPLETEST_DB fingerprint allowlisted", dbAllowed]
    ],
    functional: [
      ["PHP runtime available through selected executor", phpRuntimeAvailable],
      ["PHPUnit executable", Boolean(phpunit)],
      ["Composer autoloader", Boolean(autoloader)],
      ["SIMPLETEST_DB configured", Boolean(simpletestDb)],
      ["SIMPLETEST_DB fingerprint allowlisted", dbAllowed],
      ["SIMPLETEST_BASE_URL configured", Boolean(baseUrl)]
    ],
    functional_javascript: [
      ["PHP runtime available through selected executor", phpRuntimeAvailable],
      ["PHPUnit executable", Boolean(phpunit)],
      ["Composer autoloader", Boolean(autoloader)],
      ["SIMPLETEST_DB configured", Boolean(simpletestDb)],
      ["SIMPLETEST_DB fingerprint allowlisted", dbAllowed],
      ["SIMPLETEST_BASE_URL configured", Boolean(baseUrl)],
      ["WebDriver configured", Boolean(webdriver)]
    ],
    javascript: [
      ["Local executor selected for JavaScript v0.1", javascriptExecutorSupported],
      ["package.json present", await exists(resolve4(projectRoot, "package.json"))],
      ["JavaScript package manager detected", Boolean(packageManager)],
      ["Vitest or Jest executable", Boolean(jsRunner)]
    ]
  };
  const capabilities = Object.entries(prerequisites).map(([capability, checks]) => {
    const missing = checks.filter(([, ok]) => !ok).map(([name]) => name);
    return {
      capability,
      available: missing.length === 0,
      status: missing.length === 0 ? "AVAILABLE" : "BLOCKED",
      prerequisites: checks.map(([name]) => name),
      missing,
      executor
    };
  });
  const qualityCandidates = [
    ["phpcs", ["vendor/bin/phpcs"]],
    ["phpstan", ["vendor/bin/phpstan"]],
    ["drupal_check", ["vendor/bin/drupal-check"]],
    ["rector", ["vendor/bin/rector"]],
    ["twig_cs", ["vendor/bin/twig-cs-fixer"]],
    ["eslint", ["node_modules/.bin/eslint"]],
    ["stylelint", ["node_modules/.bin/stylelint"]]
  ];
  const qualityAnalyzers = await Promise.all(
    qualityCandidates.map(async ([check, candidates]) => {
      const executable = await firstExisting(candidates.map((candidate) => resolve4(projectRoot, candidate)));
      return executable ? { check, configured: true, executable: executable.slice(projectRoot.length + 1) } : { check, configured: false, missing: candidates.join(" or ") };
    })
  );
  qualityAnalyzers.push(
    { check: "composer_validate", configured: await exists(resolve4(projectRoot, "composer.json")), executable: "composer" },
    { check: "composer_audit", configured: await exists(resolve4(projectRoot, "composer.lock")), executable: "composer" }
  );
  return {
    executor,
    capabilities,
    quality_analyzers: qualityAnalyzers,
    ...db ? {
      test_db: {
        configured: true,
        allowed: dbAllowed,
        fingerprint: db.fingerprint,
        descriptor: db.descriptor
      }
    } : {},
    base_url_configured: Boolean(baseUrl),
    webdriver_configured: Boolean(webdriver),
    package_manager: packageManager,
    warnings: db && !dbAllowed ? ["Database-backed tests are blocked until this test DB fingerprint is allowlisted."] : []
  };
}

// servers/drupal-testing/src/runtime/runner.ts
import { access as access2 } from "node:fs/promises";
import { constants as constants2 } from "node:fs";
import { relative as relative3, resolve as resolve5 } from "node:path";
import { spawn as spawn2 } from "node:child_process";
async function exists2(path) {
  try {
    await access2(path, constants2.F_OK);
    return true;
  } catch {
    return false;
  }
}
function displayCommand(command, args) {
  return redactSecrets([command, ...args].map((part) => JSON.stringify(part)).join(" "));
}
function wrapPhpExecutable(executor, projectRoot, executable, args) {
  const relativeExecutable = relative3(projectRoot, executable).split("\\").join("/");
  if (executor === "lando") {
    const commandArgs = ["php", relativeExecutable, ...args];
    return {
      command: "lando",
      args: commandArgs,
      cwd: projectRoot,
      display: displayCommand("lando", commandArgs)
    };
  }
  if (executor === "ddev") {
    const commandArgs = ["exec", "php", relativeExecutable, ...args];
    return {
      command: "ddev",
      args: commandArgs,
      cwd: projectRoot,
      display: displayCommand("ddev", commandArgs)
    };
  }
  return {
    command: executable,
    args,
    cwd: projectRoot,
    display: displayCommand(executable, args)
  };
}
function wrapComposerCommand(executor, projectRoot, args) {
  if (executor === "lando") {
    return {
      command: "lando",
      args: ["composer", ...args],
      cwd: projectRoot,
      display: displayCommand("lando", ["composer", ...args])
    };
  }
  if (executor === "ddev") {
    return {
      command: "ddev",
      args: ["composer", ...args],
      cwd: projectRoot,
      display: displayCommand("ddev", ["composer", ...args])
    };
  }
  return {
    command: "composer",
    args,
    cwd: projectRoot,
    display: displayCommand("composer", args)
  };
}
function wrapNodeExecutable(executor, projectRoot, executable, args) {
  if (executor !== "local") {
    throw new Error("JavaScript executables require executor=local in v0.1; container tool names are project-specific.");
  }
  return {
    command: executable,
    args,
    cwd: projectRoot,
    display: displayCommand(executable, args)
  };
}
async function runProcess(spec, timeoutMs, maxOutputBytes) {
  const started = Date.now();
  return await new Promise((resolveResult) => {
    let stdout = "";
    let stderr = "";
    let stdoutTruncated = false;
    let stderrTruncated = false;
    let timedOut = false;
    let settled = false;
    const child = spawn2(spec.command, spec.args, {
      cwd: spec.cwd,
      env: process.env,
      shell: false,
      stdio: ["ignore", "pipe", "pipe"]
    });
    const append = (current, chunk, output) => {
      const combined = current + chunk.toString("utf8");
      const bounded = boundedText(combined, maxOutputBytes);
      if (output === "stdout") stdoutTruncated ||= bounded.truncated;
      else stderrTruncated ||= bounded.truncated;
      return bounded.text;
    };
    child.stdout?.on("data", (chunk) => {
      stdout = append(stdout, chunk, "stdout");
    });
    child.stderr?.on("data", (chunk) => {
      stderr = append(stderr, chunk, "stderr");
    });
    let spawnError;
    child.on("error", (error) => {
      spawnError = error.message;
    });
    const timer = setTimeout(() => {
      timedOut = true;
      child.kill("SIGTERM");
      setTimeout(() => child.kill("SIGKILL"), 2e3).unref();
    }, timeoutMs);
    timer.unref();
    child.on("close", (code, signal) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolveResult({
        exit_code: code,
        signal,
        timed_out: timedOut,
        stdout: redactSecrets(stdout),
        stderr: redactSecrets(stderr),
        stdout_truncated: stdoutTruncated,
        stderr_truncated: stderrTruncated,
        duration_ms: Date.now() - started,
        ...spawnError ? { spawn_error: spawnError } : {}
      });
    });
  });
}
function classifyOutcome(result) {
  if (result.timed_out) return "TIMEOUT";
  if (result.spawn_error) return "ENVIRONMENT_ERROR";
  if (result.signal) return "PROCESS_CRASH";
  if (result.exit_code === 0) return "PASSED";
  const output = (result.stdout + "\n" + result.stderr).toLowerCase();
  if (/parse error|syntax error|typeerror:|cannot compile|compilation failed|ts\d{4}:/.test(output)) {
    return "COMPILE_ERROR";
  }
  if (/simpletest_db|bootstrap.*failed|database connection|failed to connect|base url|webdriver/.test(output)) {
    return "BOOTSTRAP_ERROR";
  }
  if (/assertionfailederror|failures!|tests:\s+\d+ failed|failed asserting|expect\(.*\).*received/.test(output)) {
    return "ASSERTION_FAILED";
  }
  return "ENVIRONMENT_ERROR";
}
async function gitCommit(projectRoot) {
  const result = await runProcess(
    {
      command: "git",
      args: ["rev-parse", "HEAD"],
      cwd: projectRoot,
      display: "git rev-parse HEAD"
    },
    5e3,
    1024
  );
  return result.exit_code === 0 ? result.stdout.trim() : void 0;
}
async function buildTestCommand(args) {
  if (args.level === "javascript") {
    if (args.executor !== "local") {
      throw new Error("JavaScript test execution requires executor=local in v0.1.");
    }
    const script = args.package_script || "test";
    if (!args.config.allowed_package_scripts.includes(script)) {
      throw new Error("Package script is not allowlisted: " + script);
    }
    const packageManager = await exists2(resolve5(args.projectRoot, "pnpm-lock.yaml")) ? "pnpm" : await exists2(resolve5(args.projectRoot, "yarn.lock")) ? "yarn" : "npm";
    const commandArgs2 = packageManager === "yarn" ? [script] : ["run", script];
    if (args.test_path) {
      commandArgs2.push("--", normalizeRelativePath(args.projectRoot, args.test_path));
    }
    return wrapNodeExecutable(args.executor, args.projectRoot, packageManager, commandArgs2);
  }
  const phpunitCandidates = [
    resolve5(args.projectRoot, "vendor/bin/phpunit"),
    resolve5(args.projectRoot, "web/core/vendor/bin/phpunit"),
    resolve5(args.projectRoot, "docroot/core/vendor/bin/phpunit")
  ];
  let phpunit;
  for (const candidate of phpunitCandidates) {
    if (await exists2(candidate)) {
      phpunit = candidate;
      break;
    }
  }
  if (!phpunit) throw new Error("PHPUnit executable was not found.");
  const commandArgs = ["--colors=never", "--do-not-cache-result"];
  if (args.configuration) {
    commandArgs.push("--configuration", normalizeRelativePath(args.projectRoot, args.configuration));
  }
  if (args.testsuite) commandArgs.push("--testsuite", args.testsuite);
  if (args.group) commandArgs.push("--group", args.group);
  if (args.filter) commandArgs.push("--filter", args.filter);
  if (args.test_path) commandArgs.push(normalizeRelativePath(args.projectRoot, args.test_path));
  if (!args.testsuite && !args.filter && !args.test_path && !args.group) {
    throw new Error("A structured test selector is required: test_path, filter, testsuite, or group.");
  }
  return wrapPhpExecutable(args.executor, args.projectRoot, phpunit, commandArgs);
}
async function executeRecordedRun(args) {
  const store = new ArtifactStore(args.projectRoot, args.config);
  const run = await store.createRun(args.kind);
  const startedAt = (/* @__PURE__ */ new Date()).toISOString();
  let result;
  if (args.blockedReason || !args.command) {
    result = {
      exit_code: null,
      signal: null,
      timed_out: false,
      stdout: "",
      stderr: args.blockedReason || "Execution command unavailable.",
      stdout_truncated: false,
      stderr_truncated: false,
      duration_ms: 0,
      spawn_error: args.blockedReason || "Execution command unavailable."
    };
  } else {
    result = await runProcess(
      args.command,
      resolveTimeout(args.config, args.timeoutMs),
      args.config.max_output_bytes
    );
  }
  const stdoutArtifact = await store.writeText(run.test_run_id, "stdout.log", result.stdout);
  const stderrArtifact = await store.writeText(run.test_run_id, "stderr.log", result.stderr);
  const outcome = classifyOutcome(result);
  const failureOutput = outcome === "PASSED" ? void 0 : boundedText((result.stderr || result.stdout || args.blockedReason || "").trim(), 8e3).text;
  const commitHash = await gitCommit(args.projectRoot);
  const command = args.command || {
    command: "[blocked]",
    args: [],
    display: "[blocked before execution]",
    cwd: args.projectRoot
  };
  const manifest2 = {
    schema_version: "1.0",
    test_run_id: run.test_run_id,
    ...args.validationRunId ? { validation_run_id: args.validationRunId } : {},
    kind: args.kind,
    project_root: args.projectRoot,
    ...commitHash ? { commit_hash: commitHash } : {},
    runner: args.runner,
    ...args.level ? { test_level: args.level } : {},
    ...args.selector ? { selector: args.selector } : {},
    ...args.qualityCheck ? { quality_check: args.qualityCheck } : {},
    executor: args.executor,
    command: {
      executable: command.command,
      args: command.args.map(redactSecrets),
      display: command.display
    },
    started_at: startedAt,
    finished_at: (/* @__PURE__ */ new Date()).toISOString(),
    duration_ms: result.duration_ms,
    exit_code: result.exit_code,
    signal: result.signal,
    execution_outcome: outcome,
    environment: args.environment,
    artifacts: [stdoutArtifact.relative_path, stderrArtifact.relative_path, "manifest.json"],
    warnings: [
      ...args.warnings || [],
      ...stdoutArtifact.truncated ? ["stdout artifact was truncated"] : [],
      ...stderrArtifact.truncated ? ["stderr artifact was truncated"] : []
    ],
    ...failureOutput ? { failure_details: failureOutput } : {}
  };
  await store.writeManifest(manifest2);
  return manifest2;
}
async function executeTest(args) {
  const inspection = await inspectEnvironment(args.projectRoot, args.requestedExecutor, args.config);
  const executor = await resolveExecutor(args.projectRoot, args.requestedExecutor, args.config);
  const capability = inspection.capabilities.find((item) => item.capability === args.level);
  const selector = {
    test_path: args.test_path,
    filter: args.filter,
    testsuite: args.testsuite,
    group: args.group,
    configuration: args.configuration,
    package_script: args.package_script
  };
  let command;
  let blockedReason;
  if (!capability?.available) {
    blockedReason = "Test capability blocked: " + (capability?.missing.join(", ") || "unknown prerequisite");
  } else {
    try {
      command = await buildTestCommand({
        projectRoot: args.projectRoot,
        config: args.config,
        executor,
        level: args.level,
        test_path: args.test_path,
        filter: args.filter,
        testsuite: args.testsuite,
        group: args.group,
        configuration: args.configuration,
        package_script: args.package_script
      });
    } catch (error) {
      blockedReason = error instanceof Error ? error.message : String(error);
    }
  }
  return executeRecordedRun({
    projectRoot: args.projectRoot,
    config: args.config,
    kind: "test",
    runner: args.level === "javascript" ? "javascript-package-script" : "phpunit",
    executor,
    command,
    level: args.level,
    selector,
    validationRunId: args.validation_run_id,
    timeoutMs: args.timeout_ms,
    environment: {
      capability,
      test_db: inspection.test_db,
      base_url_configured: inspection.base_url_configured,
      webdriver_configured: inspection.webdriver_configured
    },
    blockedReason,
    warnings: inspection.warnings
  });
}

// servers/drupal-testing/src/runtime/quality.ts
var QUALITY_CHECKS = [
  "phpcs",
  "phpstan",
  "drupal_check",
  "rector",
  "twig_cs",
  "eslint",
  "stylelint",
  "composer_validate",
  "composer_audit"
];
async function exists3(path) {
  try {
    await access3(path, constants3.F_OK);
    return true;
  } catch {
    return false;
  }
}
async function vendorBinary(projectRoot, name) {
  const path = resolve6(projectRoot, "vendor/bin", name);
  return await exists3(path) ? path : void 0;
}
async function nodeBinary(projectRoot, name) {
  const path = resolve6(projectRoot, "node_modules/.bin", name);
  return await exists3(path) ? path : void 0;
}
async function buildQualityCommand(args) {
  const paths = args.paths.map((path) => normalizeRelativePath(args.projectRoot, path));
  if (args.check === "composer_validate") {
    return wrapComposerCommand(args.executor, args.projectRoot, ["validate", "--no-check-publish"]);
  }
  if (args.check === "composer_audit") {
    if (!args.allowNetwork) {
      throw new Error("composer_audit is network-sensitive and requires allow_network=true plus project policy approval.");
    }
    return wrapComposerCommand(args.executor, args.projectRoot, ["audit", "--locked"]);
  }
  const phpTools = {
    phpcs: { binary: "phpcs", args: ["--report=json", ...paths] },
    phpstan: { binary: "phpstan", args: ["analyse", "--error-format=json", ...paths] },
    drupal_check: { binary: "drupal-check", args: [...paths] },
    rector: { binary: "rector", args: ["process", "--dry-run", ...paths] },
    twig_cs: { binary: "twig-cs-fixer", args: ["lint", ...paths] }
  };
  const phpTool = phpTools[args.check];
  if (phpTool) {
    const binary = await vendorBinary(args.projectRoot, phpTool.binary);
    if (!binary) throw new Error("Quality executable not found: vendor/bin/" + phpTool.binary);
    return wrapPhpExecutable(args.executor, args.projectRoot, binary, phpTool.args);
  }
  const nodeTools = {
    eslint: "eslint",
    stylelint: "stylelint"
  };
  const nodeTool = nodeTools[args.check];
  if (nodeTool) {
    const binary = await nodeBinary(args.projectRoot, nodeTool);
    if (!binary) throw new Error("Quality executable not found: node_modules/.bin/" + nodeTool);
    return wrapNodeExecutable(args.executor, args.projectRoot, binary, paths);
  }
  throw new Error("Unsupported quality check: " + args.check);
}
function normalizeFindingPath(projectRoot, value) {
  const normalized = value.split("\\").join("/");
  return normalized.startsWith(projectRoot.split("\\").join("/") + "/") ? normalized.slice(projectRoot.length + 1) : normalized.replace(/^\.\//, "");
}
function findingsFromJson(check, projectRoot, value) {
  if (Array.isArray(value)) {
    const findings = [];
    for (const item of value) {
      if (item && typeof item === "object" && Array.isArray(item.messages)) {
        const record2 = item;
        for (const message of record2.messages) {
          findings.push({
            check,
            file_path: typeof record2.filePath === "string" ? normalizeFindingPath(projectRoot, record2.filePath) : void 0,
            line: typeof message.line === "number" ? message.line : void 0,
            column: typeof message.column === "number" ? message.column : void 0,
            severity: message.severity === 1 ? "warning" : "error",
            message: String(message.message || "Quality finding")
          });
        }
      }
    }
    return findings;
  }
  if (!value || typeof value !== "object") return [];
  const record = value;
  if (record.files && typeof record.files === "object") {
    const findings = [];
    for (const [filePath, fileValue] of Object.entries(record.files)) {
      const fileRecord = fileValue;
      const messages = Array.isArray(fileRecord.messages) ? fileRecord.messages : [];
      for (const messageValue of messages) {
        const message = messageValue;
        findings.push({
          check,
          file_path: normalizeFindingPath(projectRoot, filePath),
          line: typeof message.line === "number" ? message.line : void 0,
          column: typeof message.column === "number" ? message.column : void 0,
          severity: String(message.type || message.severity || "").toLowerCase().includes("warning") ? "warning" : "error",
          message: String(message.message || "Quality finding")
        });
      }
    }
    return findings;
  }
  return [];
}
function parseFindings(check, projectRoot, stdout, stderr) {
  const combined = [stdout, stderr].filter(Boolean).join("\n");
  for (const candidate of [stdout, stderr, combined]) {
    try {
      const parsed = findingsFromJson(check, projectRoot, JSON.parse(candidate));
      if (parsed.length) return parsed;
    } catch {
    }
  }
  const findings = [];
  const linePattern = /^(.+?):(\d+)(?::(\d+))?\s*[:\-]\s*(.+)$/gm;
  let match;
  while ((match = linePattern.exec(combined)) !== null) {
    findings.push({
      check,
      file_path: normalizeFindingPath(projectRoot, match[1]),
      line: Number(match[2]),
      column: match[3] ? Number(match[3]) : void 0,
      severity: /\bwarn(?:ing)?\b/i.test(match[4]) ? "warning" : "error",
      message: match[4].trim()
    });
  }
  return findings;
}
function overlaps(line, ranges) {
  return line !== void 0 && ranges.some((range) => line >= range.start && line <= range.end);
}
async function runQualityChecks(args) {
  const executor = await resolveExecutor(args.projectRoot, args.requestedExecutor, args.config);
  const changedMap = new Map(
    args.changedLines.map((item) => [normalizeRelativePath(args.projectRoot, item.path), item.ranges])
  );
  const allFindings = [];
  const testRuns = [];
  const warnings = [];
  for (const check of [...new Set(args.checks)]) {
    let command;
    let blockedReason;
    try {
      command = await buildQualityCommand({
        projectRoot: args.projectRoot,
        executor,
        check,
        paths: args.paths,
        allowNetwork: args.allowNetwork && args.config.allow_network_checks
      });
    } catch (error) {
      blockedReason = error instanceof Error ? error.message : String(error);
    }
    const manifest2 = await executeRecordedRun({
      projectRoot: args.projectRoot,
      config: args.config,
      kind: "quality",
      runner: check,
      executor,
      command,
      qualityCheck: check,
      validationRunId: args.validationRunId,
      timeoutMs: args.timeoutMs,
      environment: {
        allow_network: args.allowNetwork && args.config.allow_network_checks,
        requested_paths: args.paths
      },
      blockedReason
    });
    const collected = await new ArtifactStore(args.projectRoot, args.config).collect(manifest2.test_run_id, true, args.config.max_output_bytes);
    const stdout = collected.artifacts.find((item) => item.name === "stdout.log")?.excerpt || "";
    const stderr = collected.artifacts.find((item) => item.name === "stderr.log")?.excerpt || "";
    const findings = parseFindings(check, args.projectRoot, stdout, stderr);
    allFindings.push(...findings);
    const qualityStatus = blockedReason ? "BLOCKED" : findings.length > 0 ? "FINDINGS" : manifest2.execution_outcome === "PASSED" ? "CLEAN" : "ERROR";
    testRuns.push({
      test_run_id: manifest2.test_run_id,
      check,
      execution_outcome: manifest2.execution_outcome,
      quality_status: qualityStatus,
      exit_code: manifest2.exit_code
    });
    if (blockedReason) warnings.push(check + ": " + blockedReason);
  }
  const newOrChanged = [];
  const affectedExisting = [];
  const unscoped = [];
  for (const finding of allFindings) {
    if (!finding.file_path || !changedMap.has(finding.file_path)) {
      unscoped.push(finding);
      continue;
    }
    const ranges = changedMap.get(finding.file_path);
    if (overlaps(finding.line, ranges)) newOrChanged.push(finding);
    else affectedExisting.push(finding);
  }
  if (!args.changedLines.length && allFindings.length) {
    warnings.push("No changed-line metadata was supplied; findings cannot be classified as new or changed.");
  }
  return {
    test_runs: testRuns,
    new_or_changed_findings: newOrChanged,
    affected_existing_findings: affectedExisting,
    unscoped_findings: unscoped,
    warnings
  };
}

// servers/drupal-testing/src/contracts/types.ts
var TEST_LEVELS = [
  "unit",
  "kernel",
  "functional",
  "functional_javascript",
  "javascript"
];

// servers/drupal-testing/src/contracts/schemas.ts
var ProjectRootField = z5.string().min(1).describe(
  "Absolute path to the Drupal project root. Required for every drupal-testing tool."
);
var ExecutorField = z5.enum(["auto", "local", "lando", "ddev"]).optional().default("auto");
var InspectEnvironmentSchema = z5.object({
  project_root: ProjectRootField,
  executor: ExecutorField
});
var DiscoverTestsSchema = z5.object({
  project_root: ProjectRootField,
  include_contrib: z5.boolean().optional().default(false),
  levels: z5.array(z5.enum(TEST_LEVELS)).optional(),
  module: z5.string().optional(),
  limit: z5.number().int().min(1).max(5e3).optional().default(500)
});
var ChangedLineRangeSchema = z5.object({
  start: z5.number().int().min(1),
  end: z5.number().int().min(1)
}).refine((value) => value.end >= value.start, {
  message: "end must be greater than or equal to start"
});
var ChangesetItemSchema = z5.object({
  path: z5.string().min(1),
  status: z5.string().optional(),
  surfaces: z5.array(z5.string()).optional().default([]),
  changed_symbols: z5.array(z5.string()).optional().default([]),
  changed_lines: z5.array(ChangedLineRangeSchema).optional().default([])
});
var ReferenceEdgeSchema = z5.object({
  source: z5.string().min(1),
  target: z5.string().min(1),
  edge_type: z5.string().min(1),
  confidence: z5.number().min(0).max(1).optional(),
  evidence: z5.string().optional()
});
var SelectTestsSchema = z5.object({
  project_root: ProjectRootField,
  changeset: z5.array(ChangesetItemSchema).min(1),
  reference_edges: z5.array(ReferenceEdgeSchema).optional().default([]),
  include_contrib: z5.boolean().optional().default(false),
  discovery_limit: z5.number().int().min(1).max(5e3).optional().default(1e3)
});
var RequirementSchema = z5.object({
  id: z5.string().min(1),
  revision: z5.number().int().min(1),
  source: z5.string().min(1),
  expected_behavior: z5.string().min(1),
  actor: z5.string().optional()
});
var ScaffoldSkeletonSchema = z5.object({
  project_root: ProjectRootField,
  requirement: RequirementSchema,
  level: z5.enum(TEST_LEVELS),
  module_name: z5.string().min(1),
  class_name: z5.string().min(1),
  modules: z5.array(z5.string()).optional().default([]),
  dependencies: z5.array(z5.string()).optional().default([]),
  mocks: z5.array(z5.string()).optional().default([]),
  write: z5.boolean().optional().default(false),
  output_path: z5.string().optional(),
  overwrite: z5.boolean().optional().default(false)
}).refine((value) => !value.write || Boolean(value.output_path), {
  message: "output_path is required when write=true",
  path: ["output_path"]
});
var ScaffoldFixturesSchema = z5.object({
  project_root: ProjectRootField,
  entity_type: z5.string().min(1),
  bundle: z5.string().optional(),
  fields: z5.record(z5.string(), z5.unknown()).optional().default({}),
  account: z5.object({
    roles: z5.array(z5.string()).optional().default([]),
    permissions: z5.array(z5.string()).optional().default([]),
    values: z5.record(z5.string(), z5.unknown()).optional().default({})
  }).optional(),
  content_model_evidence: z5.array(z5.record(z5.string(), z5.unknown())).optional().default([]),
  unresolved_dependencies: z5.array(z5.string()).optional().default([])
});
var RunTestSchema = z5.object({
  project_root: ProjectRootField,
  executor: ExecutorField,
  test_level: z5.enum(TEST_LEVELS),
  test_path: z5.string().optional(),
  filter: z5.string().optional(),
  testsuite: z5.string().optional(),
  group: z5.string().optional(),
  configuration: z5.string().optional(),
  package_script: z5.string().optional(),
  validation_run_id: z5.string().optional(),
  timeout_ms: z5.number().int().min(1e3).max(36e5).optional()
});
var RunQualityChecksSchema = z5.object({
  project_root: ProjectRootField,
  executor: ExecutorField,
  checks: z5.array(z5.enum(QUALITY_CHECKS)).min(1),
  paths: z5.array(z5.string()).optional().default([]),
  changed_lines: z5.array(z5.object({
    path: z5.string().min(1),
    ranges: z5.array(ChangedLineRangeSchema)
  })).optional().default([]),
  allow_network: z5.boolean().optional().default(false),
  validation_run_id: z5.string().optional(),
  timeout_ms: z5.number().int().min(1e3).max(36e5).optional()
});
var CollectArtifactsSchema = z5.object({
  project_root: ProjectRootField,
  test_run_id: z5.string().min(1),
  include_output: z5.boolean().optional().default(false),
  max_chars: z5.number().int().min(100).max(1e5).optional().default(1e4)
});

// servers/drupal-testing/src/runtime/discovery.ts
import { createHash as createHash3 } from "node:crypto";
import { readdir as readdir2, readFile as readFile4 } from "node:fs/promises";
import { relative as relative5, resolve as resolve7 } from "node:path";
var SKIP_DIRS = /* @__PURE__ */ new Set([
  ".git",
  ".idea",
  ".vscode",
  "dist",
  "build",
  "coverage",
  "node_modules",
  "vendor",
  ".agent-forge"
]);
async function walk(root, maxFiles) {
  const files = [];
  const pending = [root];
  while (pending.length > 0 && files.length < maxFiles) {
    const current = pending.pop();
    let entries;
    try {
      entries = await readdir2(current, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
      const path = resolve7(current, entry.name);
      if (entry.isDirectory()) {
        if (!SKIP_DIRS.has(entry.name)) pending.push(path);
      } else if (entry.isFile()) {
        files.push(path);
        if (files.length >= maxFiles) break;
      }
    }
  }
  return files;
}
function testId(parts) {
  return createHash3("sha256").update(parts.join("|")).digest("hex").slice(0, 24);
}
function inferModule(filePath) {
  const match = filePath.match(/(?:modules|themes|profiles)\/(?:custom|contrib)\/([^/]+)/);
  return match?.[1];
}
function inferPhpLevel(filePath, content) {
  if (filePath.includes("/FunctionalJavascript/") || /WebDriverTestBase/.test(content)) {
    return "functional_javascript";
  }
  if (filePath.includes("/Functional/") || /BrowserTestBase/.test(content)) {
    return "functional";
  }
  if (filePath.includes("/Kernel/") || /KernelTestBase/.test(content)) {
    return "kernel";
  }
  return "unit";
}
function parsePhpTest(projectRoot, file, content) {
  const relativePath = relative5(projectRoot, file).split("\\").join("/");
  const classMatch = content.match(/\bclass\s+([A-Za-z_][A-Za-z0-9_]*)\s+extends\s+([A-Za-z_\\][A-Za-z0-9_\\]*)/);
  if (!classMatch) return void 0;
  const namespace = content.match(/\bnamespace\s+([^;]+);/)?.[1]?.trim();
  const methods = [...content.matchAll(/\bpublic\s+function\s+(test[A-Za-z0-9_]*)\s*\(/g)].map((match) => match[1]);
  const annotationGroups = [...content.matchAll(/@group\s+([A-Za-z0-9_.-]+)/g)].map((match) => match[1]);
  const attributeGroups = [...content.matchAll(/#\[Group\(['"]([^'"]+)['"]\)\]/g)].map((match) => match[1]);
  const module = inferModule(relativePath);
  const level = inferPhpLevel(relativePath, content);
  const associations = [
    { type: "path", value: relativePath, evidence: "test file path" }
  ];
  if (module) {
    associations.push({
      type: "module",
      value: module,
      evidence: "module inferred from Drupal extension path"
    });
  }
  return {
    test_id: testId(["phpunit", relativePath, namespace || "", classMatch[1]]),
    runner: "phpunit",
    level,
    file_path: relativePath,
    class_name: classMatch[1],
    namespace,
    methods,
    groups: [.../* @__PURE__ */ new Set([...annotationGroups, ...attributeGroups])],
    module,
    source_associations: associations
  };
}
function parseJavascriptTest(projectRoot, file, content) {
  const relativePath = relative5(projectRoot, file).split("\\").join("/");
  const methods = [...content.matchAll(/\b(?:it|test)\s*\(\s*['"]([^'"]+)['"]/g)].map((match) => match[1]);
  const groups = [...content.matchAll(/\bdescribe\s*\(\s*['"]([^'"]+)['"]/g)].map((match) => match[1]);
  const module = inferModule(relativePath);
  const associations = [
    { type: "path", value: relativePath, evidence: "test file path" }
  ];
  if (module) {
    associations.push({
      type: "module",
      value: module,
      evidence: "module inferred from Drupal extension path"
    });
  }
  return {
    test_id: testId(["javascript", relativePath]),
    runner: "javascript",
    level: "javascript",
    file_path: relativePath,
    methods,
    groups,
    module,
    source_associations: associations
  };
}
function isContribPath(path) {
  return /(?:^|\/)(?:modules|themes|profiles)\/contrib\//.test(path);
}
function isTestFile(path) {
  return /Test\.php$/.test(path) || /\.(?:test|spec)\.[cm]?[jt]sx?$/.test(path);
}
async function discoverTests(projectRoot, options) {
  const candidates = (await walk(projectRoot, Math.max(options.limit * 20, 2e3))).filter((file) => isTestFile(relative5(projectRoot, file).split("\\").join("/")));
  const tests = [];
  for (const file of candidates) {
    const relativePath = relative5(projectRoot, file).split("\\").join("/");
    if (!options.include_contrib && isContribPath(relativePath)) continue;
    let parsed;
    const content = await readFile4(file, "utf8");
    if (file.endsWith(".php")) {
      parsed = parsePhpTest(projectRoot, file, content);
    } else {
      parsed = parseJavascriptTest(projectRoot, file, content);
    }
    if (!parsed) continue;
    if (options.levels?.length && !options.levels.includes(parsed.level)) continue;
    if (options.module && parsed.module !== options.module) continue;
    tests.push(parsed);
    if (tests.length >= options.limit) break;
  }
  tests.sort((a, b) => a.file_path.localeCompare(b.file_path));
  return {
    tests,
    scanned_files: candidates.length,
    truncated: tests.length >= options.limit && candidates.length > tests.length
  };
}

// servers/drupal-testing/src/runtime/scaffolding.ts
import { access as access4, mkdir as mkdir2, writeFile as writeFile2 } from "node:fs/promises";
import { constants as constants4 } from "node:fs";
import { dirname as dirname2 } from "node:path";
function phpEscape(value) {
  return value.replace(/\\/g, "\\\\").replace(/'/g, "\\'");
}
function phpValue(value, indent = 0) {
  if (value === null || value === void 0) return "NULL";
  if (typeof value === "boolean") return value ? "TRUE" : "FALSE";
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  if (typeof value === "string") return "'" + phpEscape(value) + "'";
  if (Array.isArray(value)) {
    return "[" + value.map((item) => phpValue(item, indent + 2)).join(", ") + "]";
  }
  if (typeof value === "object") {
    const padding = " ".repeat(indent + 2);
    const closing = " ".repeat(indent);
    const entries = Object.entries(value).map(([key, item]) => padding + "'" + phpEscape(key) + "' => " + phpValue(item, indent + 2));
    return entries.length ? "[\n" + entries.join(",\n") + ",\n" + closing + "]" : "[]";
  }
  return "NULL";
}
function phpBaseClass(level) {
  switch (level) {
    case "kernel":
      return {
        importLine: "use Drupal\\KernelTests\\KernelTestBase;",
        baseClass: "KernelTestBase",
        directory: "Kernel"
      };
    case "functional":
      return {
        importLine: "use Drupal\\Tests\\BrowserTestBase;",
        baseClass: "BrowserTestBase",
        directory: "Functional"
      };
    case "functional_javascript":
      return {
        importLine: "use Drupal\\FunctionalJavascriptTests\\WebDriverTestBase;",
        baseClass: "WebDriverTestBase",
        directory: "FunctionalJavascript"
      };
    case "unit":
    default:
      return {
        importLine: "use Drupal\\Tests\\UnitTestCase;",
        baseClass: "UnitTestCase",
        directory: "Unit"
      };
  }
}
function scaffoldTestSkeleton(args) {
  const moduleName = safeIdentifier(args.module_name, "module_name");
  const className = safeIdentifier(args.class_name, "class_name");
  const description = args.requirement.expected_behavior.replace(/\s+/g, " ").trim();
  if (args.level === "javascript") {
    const lines2 = [
      "import { describe, expect, it } from 'vitest';",
      "",
      "describe('" + args.requirement.id.replace(/'/g, "\\'") + "', () => {",
      "  it('" + description.replace(/'/g, "\\'") + "', () => {",
      "    // Arrange and act using the requirement's explicit actor and fixtures.",
      "    const actual = undefined;",
      "",
      "    // Replace this placeholder with the requirement-level assertion.",
      "    expect(actual).toBeDefined();",
      "  });",
      "});",
      ""
    ];
    return {
      proposed_content: lines2.join("\n"),
      suggested_relative_path: "web/modules/custom/" + moduleName + "/js/tests/" + className + ".test.ts",
      resolved_dependencies: args.dependencies,
      unresolved_dependencies: args.mocks,
      confidence: args.mocks.length ? 0.55 : 0.7,
      requires_human_review: true
    };
  }
  const base = phpBaseClass(args.level);
  const namespace = "Drupal\\Tests\\" + moduleName + "\\" + base.directory;
  const moduleLine = args.level === "unit" ? [] : [
    "",
    "  /**",
    "   * {@inheritdoc}",
    "   */",
    "  protected static $modules = " + phpValue([...new Set(args.modules)]) + ";"
  ];
  const lines = [
    "<?php",
    "",
    "declare(strict_types=1);",
    "",
    "namespace " + namespace + ";",
    "",
    base.importLine,
    "",
    "/**",
    " * Covers requirement " + args.requirement.id + " revision " + args.requirement.revision + ".",
    " *",
    " * Source: " + args.requirement.source.replace(/\*\//g, "* /"),
    " * Expected: " + description.replace(/\*\//g, "* /"),
    " *",
    " * @group " + moduleName,
    " */",
    "final class " + className + " extends " + base.baseClass + " {",
    ...moduleLine,
    "",
    "  /**",
    "   * Verifies the ledger-backed requirement behavior.",
    "   */",
    "  public function testRequirementBehavior(): void {",
    "    // Arrange the actor and fixtures described by the requirement.",
    "",
    "    // Act on the mapped implementation behavior.",
    "",
    "    $this->fail('Replace this placeholder with the requirement-level assertion.');",
    "  }",
    "",
    "}",
    ""
  ];
  return {
    proposed_content: lines.join("\n"),
    suggested_relative_path: "web/modules/custom/" + moduleName + "/tests/src/" + base.directory + "/" + className + ".php",
    resolved_dependencies: [.../* @__PURE__ */ new Set([...args.dependencies, ...args.modules])],
    unresolved_dependencies: args.mocks,
    confidence: args.mocks.length ? 0.6 : 0.8,
    requires_human_review: true
  };
}
async function writeScaffold(projectRoot, relativePath, content, overwrite) {
  const outputPath = await resolveSafeWritePath(projectRoot, relativePath);
  if (!overwrite) {
    try {
      await access4(outputPath, constants4.F_OK);
      throw new Error("Refusing to overwrite existing scaffold: " + relativePath);
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
  }
  await mkdir2(dirname2(outputPath), { recursive: true });
  await writeFile2(outputPath, content, { encoding: "utf8", flag: overwrite ? "w" : "wx" });
  return outputPath;
}
function scaffoldFixtureCode(args) {
  safeIdentifier(args.entity_type, "entity_type");
  if (args.bundle) safeIdentifier(args.bundle, "bundle");
  const values = { ...args.fields };
  if (args.bundle && values.type === void 0 && values.bundle === void 0) {
    values.type = args.bundle;
  }
  const lines = [
    "$storage = \\Drupal::entityTypeManager()->getStorage('" + phpEscape(args.entity_type) + "');",
    "$entity = $storage->create(" + phpValue(values) + ");",
    "$entity->save();"
  ];
  if (args.account) {
    const accountValues = {
      status: 1,
      ...args.account.values || {},
      roles: args.account.roles || []
    };
    lines.push(
      "",
      "$account = \\Drupal::entityTypeManager()->getStorage('user')->create(" + phpValue(accountValues) + ");",
      "$account->save();"
    );
    if (args.account.permissions?.length) {
      lines.push("// Requested permissions must be provided through reviewed role configuration: " + args.account.permissions.join(", "));
    }
  }
  const evidenceResolved = args.content_model_evidence.map((item) => typeof item.id === "string" ? item.id : void 0).filter((item) => Boolean(item));
  return {
    fixture_code: lines.join("\n") + "\n",
    resolved_dependencies: evidenceResolved,
    unresolved_dependencies: args.unresolved_dependencies,
    confidence: args.unresolved_dependencies.length ? 0.55 : evidenceResolved.length ? 0.85 : 0.65,
    requires_human_review: args.unresolved_dependencies.length > 0 || evidenceResolved.length === 0
  };
}

// servers/drupal-testing/src/runtime/selection.ts
function inferModule2(path) {
  return path.match(/(?:modules|themes|profiles)\/(?:custom|contrib)\/([^/]+)/)?.[1];
}
function normalizedTokens(value) {
  return value.replace(/\\/g, "/").split(/[^A-Za-z0-9_]+/).map((token) => token.toLowerCase()).filter((token) => token.length >= 3);
}
function selectTests(tests, changeset, referenceEdges) {
  const selected = /* @__PURE__ */ new Map();
  const changedModules = /* @__PURE__ */ new Set();
  const unsupportedDynamic = referenceEdges.filter(
    (edge) => edge.edge_type === "dynamic" || edge.confidence !== void 0 && edge.confidence < 0.5
  );
  for (const change of changeset) {
    const module = inferModule2(change.path);
    if (module) changedModules.add(module);
    const evidenceTokens = /* @__PURE__ */ new Set([
      ...normalizedTokens(change.path),
      ...change.changed_symbols.flatMap(normalizedTokens),
      ...referenceEdges.filter((edge) => edge.source === change.path || edge.target === change.path).flatMap((edge) => [...normalizedTokens(edge.source), ...normalizedTokens(edge.target)])
    ]);
    for (const test of tests) {
      const reasons = /* @__PURE__ */ new Set();
      let confidence = 0;
      if (module && test.module === module) {
        reasons.add("same Drupal extension: " + module);
        confidence = Math.max(confidence, 0.75);
      }
      const testTokens = /* @__PURE__ */ new Set([
        ...normalizedTokens(test.file_path),
        ...normalizedTokens(test.class_name || ""),
        ...test.methods.flatMap(normalizedTokens)
      ]);
      const shared = [...evidenceTokens].filter((token) => testTokens.has(token));
      if (shared.length) {
        reasons.add("matching changed symbol/path tokens: " + shared.slice(0, 5).join(", "));
        confidence = Math.max(confidence, 0.9);
      }
      const directEdge = referenceEdges.some((edge) => {
        const edgeTokens = /* @__PURE__ */ new Set([...normalizedTokens(edge.source), ...normalizedTokens(edge.target)]);
        return [...testTokens].some((token) => edgeTokens.has(token));
      });
      if (directEdge) {
        reasons.add("supported reference edge intersects the test");
        confidence = Math.max(confidence, 0.85);
      }
      if (reasons.size > 0) {
        const existing = selected.get(test.test_id);
        if (existing) {
          reasons.forEach((reason) => existing.reasons.add(reason));
          existing.confidence = Math.max(existing.confidence, confidence);
        } else {
          selected.set(test.test_id, { test, reasons, confidence });
        }
      }
    }
  }
  const costByLevel = {
    unit: "low",
    javascript: "low",
    kernel: "medium",
    functional: "high",
    functional_javascript: "very_high"
  };
  const focusedTests = [...selected.values()].map(({ test, reasons, confidence }) => ({
    test_id: test.test_id,
    file_path: test.file_path,
    level: test.level,
    rationale: [...reasons].sort(),
    confidence,
    estimated_cost: costByLevel[test.level]
  })).sort((a, b) => b.confidence - a.confidence || a.file_path.localeCompare(b.file_path));
  const fallbackSuites = [...changedModules].sort().map((module) => ({
    module,
    test_ids: tests.filter((test) => test.module === module).map((test) => test.test_id).sort(),
    rationale: "Module-level fallback for changed Drupal extension."
  })).filter((suite) => suite.test_ids.length > 0);
  const coveredModules = new Set(
    focusedTests.map((selectedTest) => tests.find((test) => test.test_id === selectedTest.test_id)?.module).filter((module) => Boolean(module))
  );
  const affectedWithoutTests = changeset.filter((change) => {
    const module = inferModule2(change.path);
    if (module) return !coveredModules.has(module) && !fallbackSuites.some((suite) => suite.module === module);
    return !focusedTests.some((test) => test.rationale.some((reason) => reason.includes("matching changed")));
  }).map((change) => ({
    path: change.path,
    surfaces: change.surfaces,
    reason: "No discovered test could be linked by module, symbol/path token, or supported reference edge."
  }));
  return {
    focused_tests: focusedTests,
    fallback_suites: fallbackSuites,
    affected_surfaces_without_tests: affectedWithoutTests,
    unsupported_dynamic_references: unsupportedDynamic
  };
}

// servers/drupal-testing/src/tools/testingTools.ts
var testingTools = [
  {
    name: "inspect_test_environment",
    description: "Capability matrix for Unit/Kernel/Functional/JS + quality tools + safe test DB fingerprint. Returns exact missing prerequisites; does not infer a Drupal runtime rung. Use before run_test. Do NOT use as a Drupal site health summary (\u2192 debug_environment_summary / debug_runtime_health).",
    inputSchema: InspectEnvironmentSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadTestingConfig(projectRoot);
      const inspection = await inspectEnvironment(projectRoot, args.executor, config);
      return buildEnvelope({
        summary: "Inspected " + inspection.capabilities.length + " independent test capabilities.",
        data: [inspection],
        source: "mixed",
        warnings: inspection.warnings
      });
    }
  },
  {
    name: "discover_tests",
    description: "Discover PHPUnit and JavaScript tests with stable IDs, levels, groups, methods, and explicit module/path associations. Custom code is scanned by default; contrib is opt-in.",
    inputSchema: DiscoverTestsSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const result = await discoverTests(projectRoot, {
        include_contrib: args.include_contrib,
        levels: args.levels,
        module: args.module,
        limit: args.limit
      });
      return buildEnvelope({
        summary: "Discovered " + result.tests.length + " tests across " + result.scanned_files + " candidate files.",
        data: result.tests,
        total: result.tests.length,
        limit: args.limit,
        source: "codebase",
        warnings: result.truncated ? ["Discovery results were truncated by limit."] : void 0
      });
    }
  },
  {
    name: "select_tests_for_changeset",
    description: "Deterministic focused test selection from normalized changeset + optional reference_edges. Reports unsupported dynamic references and surfaces without known tests. Use AFTER classify_changeset (\xB1 trace_code_references). Do NOT use without changeset evidence and do not invent edges.",
    inputSchema: SelectTestsSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const discovery = await discoverTests(projectRoot, {
        include_contrib: args.include_contrib,
        limit: args.discovery_limit
      });
      const result = selectTests(
        discovery.tests,
        args.changeset,
        args.reference_edges
      );
      const warnings = [
        ...discovery.truncated ? ["Test discovery was truncated before selection."] : [],
        ...result.unsupported_dynamic_references.length ? ["Unsupported or low-confidence dynamic references limit selection completeness."] : []
      ];
      return buildEnvelope({
        summary: "Selected " + result.focused_tests.length + " focused tests; " + result.affected_surfaces_without_tests.length + " changed items have no known coverage.",
        data: [{
          ...result,
          discovery: {
            discovered_tests: discovery.tests.length,
            scanned_files: discovery.scanned_files,
            truncated: discovery.truncated
          }
        }],
        source: "codebase",
        warnings
      });
    }
  },
  {
    name: "scaffold_test_skeleton",
    description: "Generate a deterministic ledger-backed PHPUnit or JavaScript test skeleton. Preview is the default; writing requires write=true and an explicit project-scoped output_path.",
    inputSchema: ScaffoldSkeletonSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const proposal = scaffoldTestSkeleton({
        requirement: args.requirement,
        level: args.level,
        module_name: args.module_name,
        class_name: args.class_name,
        modules: args.modules,
        dependencies: args.dependencies,
        mocks: args.mocks
      });
      let writtenPath;
      if (args.write) {
        writtenPath = await writeScaffold(
          projectRoot,
          args.output_path,
          proposal.proposed_content,
          args.overwrite
        );
      }
      return buildEnvelope({
        summary: args.write ? "Wrote reviewed test skeleton to the explicit project-scoped path." : "Generated test skeleton preview; no file was written.",
        data: [{
          ...proposal,
          write_performed: Boolean(writtenPath),
          ...writtenPath ? { written_path: writtenPath } : {}
        }],
        source: "codebase",
        warnings: proposal.requires_human_review ? ["Generated scaffolding requires human review before execution."] : void 0
      });
    }
  },
  {
    name: "scaffold_test_fixtures",
    description: "Generate fixture code from normalized drupal-content-model evidence. This tool never calls another MCP server and never creates live Drupal content.",
    inputSchema: ScaffoldFixturesSchema.shape,
    handler: async (args) => {
      await resolveProjectRoot(args.project_root);
      const proposal = scaffoldFixtureCode({
        entity_type: args.entity_type,
        bundle: args.bundle,
        fields: args.fields,
        account: args.account,
        content_model_evidence: args.content_model_evidence,
        unresolved_dependencies: args.unresolved_dependencies
      });
      return buildEnvelope({
        summary: "Generated fixture code proposal without creating live content.",
        data: [proposal],
        source: "mixed",
        warnings: proposal.requires_human_review ? ["Fixture proposal contains unresolved or unverified content-model dependencies."] : void 0
      });
    }
  },
  {
    name: "run_test",
    description: "Execute one allowlisted structured test target; returns technical outcome + test_run_id only. Use after scaffold/select. Do NOT use for VALID_RED/GREEN verdicts (\u2192 skill dev-testcode) or quality analyzers (\u2192 run_quality_checks).",
    inputSchema: RunTestSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadTestingConfig(projectRoot);
      const manifest2 = await executeTest({
        projectRoot,
        config,
        requestedExecutor: args.executor,
        level: args.test_level,
        test_path: args.test_path,
        filter: args.filter,
        testsuite: args.testsuite,
        group: args.group,
        configuration: args.configuration,
        package_script: args.package_script,
        validation_run_id: args.validation_run_id,
        timeout_ms: args.timeout_ms
      });
      return buildEnvelope({
        summary: "Test run " + manifest2.test_run_id + " completed with technical outcome " + manifest2.execution_outcome + ".",
        data: [manifest2],
        source: "mixed",
        warnings: manifest2.warnings
      });
    }
  },
  {
    name: "run_quality_checks",
    description: "Allowlisted read-only quality analyzers (no autofix). Findings classified against caller-supplied changed_lines; unscoped findings remain explicit. Use for static findings scoped to changed_lines. Do NOT use for PHPUnit execution (\u2192 run_test).",
    inputSchema: RunQualityChecksSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadTestingConfig(projectRoot);
      const result = await runQualityChecks({
        projectRoot,
        config,
        requestedExecutor: args.executor,
        checks: args.checks,
        paths: args.paths,
        changedLines: args.changed_lines,
        allowNetwork: args.allow_network,
        validationRunId: args.validation_run_id,
        timeoutMs: args.timeout_ms
      });
      return buildEnvelope({
        summary: "Completed " + result.test_runs.length + " quality runner executions; found " + result.new_or_changed_findings.length + " new/changed findings.",
        data: [result],
        source: "mixed",
        warnings: result.warnings
      });
    }
  },
  {
    name: "collect_test_artifacts",
    description: "Collect the bounded artifact manifest for exactly one test_run_id. Arbitrary artifact paths are not accepted; unavailable instrumentation sources are reported explicitly.",
    inputSchema: CollectArtifactsSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadTestingConfig(projectRoot);
      const result = await new ArtifactStore(projectRoot, config).collect(
        args.test_run_id,
        args.include_output,
        args.max_chars
      );
      return buildEnvelope({
        summary: "Collected " + result.artifacts.length + " artifacts for " + args.test_run_id + ".",
        data: [result],
        source: "mixed",
        warnings: result.unavailable_sources
      });
    }
  }
];

// servers/drupal-testing/src/index.ts
var currentDirectory = dirname3(fileURLToPath(import.meta.url));
var manifest = parseManifest(
  JSON.parse(readFileSync(resolve8(currentDirectory, "../server.manifest.json"), "utf8"))
);
var server = createMcpServer({
  manifest,
  tools: testingTools
});
startServer(server).catch((error) => {
  console.error("[drupal-testing] Fatal startup error:", error);
  process.exit(1);
});
