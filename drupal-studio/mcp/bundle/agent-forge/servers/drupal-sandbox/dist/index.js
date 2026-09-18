#!/usr/bin/env node

// servers/drupal-sandbox/src/index.ts
import { readFileSync } from "node:fs";
import { dirname, resolve as resolve5 } from "node:path";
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

// servers/drupal-sandbox/src/tools/sandboxTools.ts
import { randomUUID } from "node:crypto";

// servers/drupal-sandbox/src/config.ts
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
var DEFAULT_CONFIG = {
  enabled: false,
  artifact_dir: ".agent-forge/artifacts/drupal-sandbox",
  retention_days: 7,
  allowed_targets: []
};
async function loadSandboxConfig(projectRoot) {
  const configPath = resolve(projectRoot, ".drupal-sandbox.json");
  let raw = {};
  try {
    raw = JSON.parse(await readFile(configPath, "utf8"));
  } catch (error) {
    const code = error.code;
    if (code !== "ENOENT") {
      throw new Error("Invalid .drupal-sandbox.json: " + (error instanceof Error ? error.message : String(error)));
    }
    return { ...DEFAULT_CONFIG };
  }
  const targets = Array.isArray(raw.allowed_targets) ? raw.allowed_targets.filter((t) => t && typeof t.id === "string").map((t) => ({
    id: String(t.id),
    class: ["local", "disposable", "shared", "production"].includes(t.class) ? t.class : "shared",
    uri: typeof t.uri === "string" ? t.uri : void 0,
    database_key: typeof t.database_key === "string" ? t.database_key : void 0,
    note: typeof t.note === "string" ? t.note : void 0
  })) : [];
  return {
    enabled: raw.enabled === true,
    artifact_dir: typeof raw.artifact_dir === "string" && raw.artifact_dir.trim() ? raw.artifact_dir : DEFAULT_CONFIG.artifact_dir,
    retention_days: typeof raw.retention_days === "number" && Number.isFinite(raw.retention_days) ? Math.min(365, Math.max(1, Math.floor(raw.retention_days))) : DEFAULT_CONFIG.retention_days,
    allowed_targets: targets
  };
}

// servers/drupal-sandbox/src/contracts/schemas.ts
import { z as z5 } from "zod";
var ProjectRootField = z5.string().min(1).describe("Absolute path to the Drupal project root. Required for every drupal-sandbox tool.");
var CreateSnapshotSchema = z5.object({
  project_root: ProjectRootField,
  target: z5.string().min(1).describe("Allowlisted target id from .drupal-sandbox.json (must be local/disposable class)."),
  label: z5.string().optional().describe("Optional human label recorded on the snapshot metadata.")
});
var CreateDisposableCloneSchema = z5.object({
  project_root: ProjectRootField,
  target: z5.string().min(1).describe("Allowlisted disposable target id. HARD-gated: requires enabled:true."),
  sandbox_id: z5.string().optional().describe("Optional explicit sandbox id; generated when omitted."),
  from_snapshot_id: z5.string().optional().describe("Existing snapshot id to seed the clone. When omitted, a fresh baseline snapshot is taken.")
});
var RestoreDisposableCloneSchema = z5.object({
  project_root: ProjectRootField,
  sandbox_id: z5.string().min(1).describe("Sandbox id previously created by this service. HARD-gated."),
  snapshot_id: z5.string().min(1).describe("Snapshot id (owned by this service) to restore into the clone.")
});
var DestroyDisposableCloneSchema = z5.object({
  project_root: ProjectRootField,
  sandbox_id: z5.string().min(1).describe("Sandbox id to destroy. HARD-gated."),
  confirm_target: z5.string().min(1).describe("Explicit confirmation: must equal the sandbox target fingerprint (from inspect_sandbox_state).")
});
var InspectSandboxStateSchema = z5.object({
  project_root: ProjectRootField,
  sandbox_id: z5.string().optional().describe("Restrict to one sandbox id. Omit to list all sandboxes and snapshots.")
});

// servers/drupal-sandbox/src/driver.ts
import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import { stat } from "node:fs/promises";
import { join, relative, resolve as resolve2 } from "node:path";
import { promisify } from "node:util";
var execFileAsync = promisify(execFile);
var SandboxDriver = class {
  constructor(rootDir) {
    this.rootDir = rootDir;
  }
  rootDir;
  environment = null;
  detectEnvironment() {
    if (this.environment) return this.environment;
    if (existsSync(join(this.rootDir, ".lando.yml"))) this.environment = "lando";
    else if (existsSync(join(this.rootDir, ".ddev"))) this.environment = "ddev";
    else this.environment = "local";
    return this.environment;
  }
  async drush(args) {
    const env = this.detectEnvironment();
    try {
      let stdout = "";
      let stderr = "";
      if (env === "lando") {
        ({ stdout, stderr } = await execFileAsync("lando", ["drush", ...args], {
          cwd: this.rootDir,
          maxBuffer: 20 * 1024 * 1024,
          timeout: 3e5
        }));
      } else if (env === "ddev") {
        ({ stdout, stderr } = await execFileAsync("ddev", ["drush", ...args], {
          cwd: this.rootDir,
          maxBuffer: 20 * 1024 * 1024,
          timeout: 3e5
        }));
      } else {
        const vendorDrush = resolve2(this.rootDir, "vendor/bin/drush");
        const drushCmd = existsSync(vendorDrush) ? vendorDrush : "drush";
        ({ stdout, stderr } = await execFileAsync(drushCmd, args, {
          cwd: this.rootDir,
          maxBuffer: 20 * 1024 * 1024,
          timeout: 3e5
        }));
      }
      return { ok: true, stdout, stderr, detail: "ok" };
    } catch (error) {
      return { ok: false, stdout: "", stderr: "", detail: error?.stderr?.toString?.() || error?.message || String(error) };
    }
  }
  /**
   * Write an opaque, gzipped SQL dump of the target database to `dumpPath`. Uses
   * `drush sql:dump --result-file --gzip`; the file content is never read back or returned.
   */
  async dumpToArtifact(dumpPath, databaseKey) {
    const args = ["sql:dump", "--gzip", `--result-file=${dumpPath}`];
    if (databaseKey) args.push(`--database=${databaseKey}`);
    const res = await this.drush(args);
    if (!res.ok) return { ok: false, detail: `drush sql:dump failed: ${res.detail}` };
    const candidate = existsSync(dumpPath) ? dumpPath : existsSync(`${dumpPath}.gz`) ? `${dumpPath}.gz` : null;
    if (!candidate) return { ok: false, detail: "drush sql:dump reported success but no dump file was found." };
    const size = (await stat(candidate)).size;
    return { ok: true, detail: `Opaque dump written (${size} bytes).`, bytes: size };
  }
  /** Import an opaque dump into the disposable database key (drop first, then load). */
  async restoreFromArtifact(dumpPath, databaseKey) {
    if (!databaseKey) return { ok: false, detail: "DRIVER_UNSUPPORTED: target has no database_key for an isolated clone." };
    if (!existsSync(dumpPath) && !existsSync(`${dumpPath}.gz`)) {
      return { ok: false, detail: `Snapshot dump not found at ${dumpPath}.` };
    }
    const actualDump = existsSync(dumpPath) ? dumpPath : `${dumpPath}.gz`;
    const drop = await this.drush(["sql:drop", "-y", `--database=${databaseKey}`]);
    if (!drop.ok) return { ok: false, detail: `drush sql:drop (${databaseKey}) failed: ${drop.detail}` };
    const load = await this.drush(["sql:query", "-y", `--database=${databaseKey}`, `--file=${actualDump}`]);
    if (!load.ok) return { ok: false, detail: `drush sql:query import (${databaseKey}) failed: ${load.detail}` };
    return { ok: true, detail: `Restored disposable clone database '${databaseKey}' from opaque dump.` };
  }
  /** Drop all tables in the disposable database key. */
  async dropDisposable(databaseKey) {
    if (!databaseKey) return { ok: false, detail: "DRIVER_UNSUPPORTED: target has no database_key for an isolated clone." };
    const res = await this.drush(["sql:drop", "-y", `--database=${databaseKey}`]);
    if (!res.ok) return { ok: false, detail: `drush sql:drop (${databaseKey}) failed: ${res.detail}` };
    return { ok: true, detail: `Dropped disposable clone database '${databaseKey}'.` };
  }
  relativeArtifact(absPath) {
    return relative(this.rootDir, absPath);
  }
};

// servers/drupal-sandbox/src/safety.ts
import { createHash } from "node:crypto";
import { realpath, stat as stat2 } from "node:fs/promises";
import { isAbsolute, relative as relative2, resolve as resolve3 } from "node:path";
async function resolveProjectRoot(input) {
  if (!input || !isAbsolute(input)) {
    throw new Error("project_root must be an absolute path.");
  }
  const canonical = await realpath(input);
  const info = await stat2(canonical);
  if (!info.isDirectory()) {
    throw new Error("project_root must resolve to a directory.");
  }
  return canonical;
}
function resolveInside(root, candidate) {
  const absolute = isAbsolute(candidate) ? resolve3(candidate) : resolve3(root, candidate);
  const rel = relative2(root, absolute);
  if (rel === ".." || rel.startsWith("../") || isAbsolute(rel)) {
    throw new Error("Path escapes project_root: " + candidate);
  }
  return absolute;
}
function targetFingerprint(target) {
  const descriptor = [target.id, target.class, target.uri ?? "", target.database_key ?? ""].join("|");
  return createHash("sha256").update(descriptor).digest("hex").slice(0, 32);
}
function resolveTarget(config, targetId) {
  const target = config.allowed_targets.find((t) => t.id === targetId);
  if (!target) {
    return {
      ok: false,
      code: "TARGET_NOT_ALLOWLISTED",
      message: `Target '${targetId}' is not present in allowed_targets.`
    };
  }
  if (target.class === "shared" || target.class === "production") {
    return {
      ok: false,
      target,
      fingerprint: targetFingerprint(target),
      code: "TARGET_CLASS_PROHIBITED",
      message: `Target '${targetId}' is class '${target.class}'. Only local/disposable targets are eligible.`
    };
  }
  return { ok: true, target, fingerprint: targetFingerprint(target) };
}
function requireMutationGate(config, targetId) {
  if (!config.enabled) {
    return {
      ok: false,
      code: "SANDBOX_DISABLED",
      message: "drupal-sandbox mutation tools are disabled. Set enabled:true in .drupal-sandbox.json (a separate, explicit decision) to allow disposable-clone mutations."
    };
  }
  return resolveTarget(config, targetId);
}

// servers/drupal-sandbox/src/state.ts
import { mkdir, readFile as readFile2, readdir, writeFile, rm } from "node:fs/promises";
import { resolve as resolve4 } from "node:path";
var SandboxStateStore = class {
  dir;
  constructor(projectRoot, artifactDir) {
    this.dir = resolveInside(projectRoot, artifactDir);
  }
  metaDir() {
    return resolve4(this.dir, "state");
  }
  dumpsDir() {
    return resolve4(this.dir, "snapshots");
  }
  async ensureDirs() {
    await mkdir(this.metaDir(), { recursive: true });
    await mkdir(this.dumpsDir(), { recursive: true });
    return { dumps: this.dumpsDir() };
  }
  dumpPathFor(snapshotId) {
    return resolve4(this.dumpsDir(), `${snapshotId}.sql.gz`);
  }
  async writeSnapshot(record) {
    await this.ensureDirs();
    await writeFile(resolve4(this.metaDir(), `snapshot-${record.snapshot_id}.json`), JSON.stringify(record, null, 2));
  }
  async writeSandbox(record) {
    await this.ensureDirs();
    await writeFile(resolve4(this.metaDir(), `sandbox-${record.sandbox_id}.json`), JSON.stringify(record, null, 2));
  }
  async getSnapshot(snapshotId) {
    return this.readRecord(`snapshot-${snapshotId}.json`);
  }
  async getSandbox(sandboxId) {
    return this.readRecord(`sandbox-${sandboxId}.json`);
  }
  async list() {
    const sandboxes = [];
    const snapshots = [];
    let files = [];
    try {
      files = await readdir(this.metaDir());
    } catch {
      return { sandboxes, snapshots };
    }
    for (const file of files) {
      const record = await this.readRecord(file);
      if (!record) continue;
      if (record.kind === "sandbox") sandboxes.push(record);
      else if (record.kind === "snapshot") snapshots.push(record);
    }
    return { sandboxes, snapshots };
  }
  async removeSnapshotDump(snapshotId) {
    await rm(this.dumpPathFor(snapshotId), { force: true });
  }
  async readRecord(fileName) {
    try {
      return JSON.parse(await readFile2(resolve4(this.metaDir(), fileName), "utf8"));
    } catch {
      return null;
    }
  }
};
function isExpired(createdAt, retentionDays) {
  const created = Date.parse(createdAt);
  if (Number.isNaN(created)) return false;
  const ageMs = Date.now() - created;
  return ageMs > retentionDays * 24 * 60 * 60 * 1e3;
}

// servers/drupal-sandbox/src/tools/sandboxTools.ts
function gateEnvelope(summary, payload, warning) {
  return buildEnvelope({ summary, data: [payload], source: "database", warnings: [warning] });
}
var sandboxTools = [
  {
    name: "create_snapshot",
    description: "Write an opaque, gzipped database dump of an allowlisted local/disposable target to the protected artifact area. Never returns or reads SQL contents. Available without the mutation gate because it does not mutate a live clone, but shared/production targets are always rejected.",
    inputSchema: CreateSnapshotSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadSandboxConfig(projectRoot);
      const decision = resolveTarget(config, args.target);
      if (!decision.ok || !decision.target) {
        return gateEnvelope(
          `Snapshot refused: ${decision.code}`,
          { status: decision.code, target: args.target },
          decision.message ?? "Target not eligible."
        );
      }
      const store = new SandboxStateStore(projectRoot, config.artifact_dir);
      await store.ensureDirs();
      const snapshotId = `snap_${randomUUID().slice(0, 12)}`;
      const dumpPath = store.dumpPathFor(snapshotId);
      const driver = new SandboxDriver(projectRoot);
      const dump = await driver.dumpToArtifact(dumpPath, decision.target.database_key);
      if (!dump.ok) {
        return gateEnvelope(
          "Snapshot failed",
          { status: "DRIVER_ERROR", target: args.target },
          dump.detail
        );
      }
      const record = {
        kind: "snapshot",
        snapshot_id: snapshotId,
        target_id: decision.target.id,
        target_fingerprint: decision.fingerprint,
        dump_path: driver.relativeArtifact(dumpPath),
        label: args.label,
        created_at: (/* @__PURE__ */ new Date()).toISOString(),
        retention_days: config.retention_days,
        owner: "drupal-sandbox"
      };
      await store.writeSnapshot(record);
      return buildEnvelope({
        summary: `Created opaque snapshot ${snapshotId} for target '${decision.target.id}'.`,
        data: [{ ...record, dump_bytes: dump.bytes }],
        source: "database"
      });
    }
  },
  {
    name: "create_disposable_clone",
    description: "Create an isolated disposable clone identified by sandbox_id. HARD-gated: refuses unless .drupal-sandbox.json sets enabled:true AND the target is allowlisted and local/disposable class. Seeds from an existing snapshot or a fresh baseline.",
    inputSchema: CreateDisposableCloneSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadSandboxConfig(projectRoot);
      const gate = requireMutationGate(config, args.target);
      if (!gate.ok || !gate.target) {
        return gateEnvelope(
          `create_disposable_clone refused: ${gate.code}`,
          { status: gate.code, target: args.target },
          gate.message ?? "Mutation gate closed."
        );
      }
      if (!gate.target.database_key) {
        return gateEnvelope(
          "create_disposable_clone unsupported",
          { status: "DRIVER_UNSUPPORTED", target: args.target },
          "Target has no database_key; an isolated clone requires a dedicated disposable database connection."
        );
      }
      const store = new SandboxStateStore(projectRoot, config.artifact_dir);
      await store.ensureDirs();
      const driver = new SandboxDriver(projectRoot);
      let baselineId = args.from_snapshot_id;
      if (baselineId) {
        const existing = await store.getSnapshot(baselineId);
        if (!existing || existing.owner !== "drupal-sandbox") {
          return gateEnvelope(
            "create_disposable_clone refused",
            { status: "SNAPSHOT_NOT_OWNED", snapshot_id: baselineId },
            "from_snapshot_id is not a snapshot created by this sandbox service."
          );
        }
      } else {
        baselineId = `snap_${randomUUID().slice(0, 12)}`;
        const dumpPath = store.dumpPathFor(baselineId);
        const dump = await driver.dumpToArtifact(dumpPath, void 0);
        if (!dump.ok) {
          return gateEnvelope("create_disposable_clone failed", { status: "DRIVER_ERROR" }, dump.detail);
        }
        await store.writeSnapshot({
          kind: "snapshot",
          snapshot_id: baselineId,
          target_id: gate.target.id,
          target_fingerprint: gate.fingerprint,
          dump_path: driver.relativeArtifact(dumpPath),
          label: "baseline for clone",
          created_at: (/* @__PURE__ */ new Date()).toISOString(),
          retention_days: config.retention_days,
          owner: "drupal-sandbox"
        });
      }
      const dumpAbs = store.dumpPathFor(baselineId);
      const restore = await driver.restoreFromArtifact(dumpAbs, gate.target.database_key);
      if (!restore.ok) {
        return gateEnvelope("create_disposable_clone failed", { status: "DRIVER_ERROR" }, restore.detail);
      }
      const sandboxId = args.sandbox_id || `sbx_${randomUUID().slice(0, 12)}`;
      const now = (/* @__PURE__ */ new Date()).toISOString();
      const record = {
        kind: "sandbox",
        sandbox_id: sandboxId,
        target_id: gate.target.id,
        target_fingerprint: gate.fingerprint,
        database_key: gate.target.database_key,
        baseline_snapshot_id: baselineId,
        created_at: now,
        updated_at: now,
        retention_days: config.retention_days,
        status: "active",
        owner: "drupal-sandbox"
      };
      await store.writeSandbox(record);
      return buildEnvelope({
        summary: `Created disposable clone ${sandboxId} (target '${gate.target.id}').`,
        data: [{ ...record, driver_detail: restore.detail }],
        source: "database"
      });
    }
  },
  {
    name: "restore_disposable_clone",
    description: "Restore a disposable clone from a snapshot. HARD-gated. Only restores a sandbox and snapshot both created and fingerprinted by this sandbox service.",
    inputSchema: RestoreDisposableCloneSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadSandboxConfig(projectRoot);
      const store = new SandboxStateStore(projectRoot, config.artifact_dir);
      const sandbox = await store.getSandbox(args.sandbox_id);
      if (!sandbox || sandbox.owner !== "drupal-sandbox") {
        return gateEnvelope(
          "restore refused",
          { status: "SANDBOX_NOT_OWNED", sandbox_id: args.sandbox_id },
          "Sandbox id is not owned by this sandbox service."
        );
      }
      const gate = requireMutationGate(config, sandbox.target_id);
      if (!gate.ok || !gate.target) {
        return gateEnvelope(
          `restore refused: ${gate.code}`,
          { status: gate.code, target: sandbox.target_id },
          gate.message ?? "Mutation gate closed."
        );
      }
      if (gate.fingerprint !== sandbox.target_fingerprint) {
        return gateEnvelope(
          "restore refused",
          { status: "FINGERPRINT_MISMATCH", sandbox_id: args.sandbox_id },
          "Target fingerprint no longer matches the sandbox; refusing to restore."
        );
      }
      const snapshot = await store.getSnapshot(args.snapshot_id);
      if (!snapshot || snapshot.owner !== "drupal-sandbox" || snapshot.target_fingerprint !== sandbox.target_fingerprint) {
        return gateEnvelope(
          "restore refused",
          { status: "SNAPSHOT_NOT_OWNED", snapshot_id: args.snapshot_id },
          "Snapshot is not owned by this service or does not match the sandbox target."
        );
      }
      const driver = new SandboxDriver(projectRoot);
      const result = await driver.restoreFromArtifact(store.dumpPathFor(snapshot.snapshot_id), sandbox.database_key ?? "");
      if (!result.ok) {
        return gateEnvelope("restore failed", { status: "DRIVER_ERROR", sandbox_id: args.sandbox_id }, result.detail);
      }
      sandbox.updated_at = (/* @__PURE__ */ new Date()).toISOString();
      await store.writeSandbox(sandbox);
      return buildEnvelope({
        summary: `Restored sandbox ${sandbox.sandbox_id} from snapshot ${snapshot.snapshot_id}.`,
        data: [{ ...sandbox, driver_detail: result.detail }],
        source: "database"
      });
    }
  },
  {
    name: "destroy_disposable_clone",
    description: "Destroy a disposable clone. HARD-gated and requires explicit target confirmation (confirm_target must equal the sandbox target fingerprint). Only removes clones owned by this service.",
    inputSchema: DestroyDisposableCloneSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadSandboxConfig(projectRoot);
      const store = new SandboxStateStore(projectRoot, config.artifact_dir);
      const sandbox = await store.getSandbox(args.sandbox_id);
      if (!sandbox || sandbox.owner !== "drupal-sandbox") {
        return gateEnvelope(
          "destroy refused",
          { status: "SANDBOX_NOT_OWNED", sandbox_id: args.sandbox_id },
          "Sandbox id is not owned by this sandbox service."
        );
      }
      const gate = requireMutationGate(config, sandbox.target_id);
      if (!gate.ok || !gate.target) {
        return gateEnvelope(
          `destroy refused: ${gate.code}`,
          { status: gate.code, target: sandbox.target_id },
          gate.message ?? "Mutation gate closed."
        );
      }
      if (args.confirm_target !== sandbox.target_fingerprint) {
        return gateEnvelope(
          "destroy refused",
          { status: "CONFIRMATION_REQUIRED", sandbox_id: args.sandbox_id, expected: sandbox.target_fingerprint },
          "confirm_target must equal the sandbox target fingerprint (see inspect_sandbox_state)."
        );
      }
      const driver = new SandboxDriver(projectRoot);
      const result = await driver.dropDisposable(sandbox.database_key ?? "");
      if (!result.ok) {
        return gateEnvelope("destroy failed", { status: "DRIVER_ERROR", sandbox_id: args.sandbox_id }, result.detail);
      }
      sandbox.status = "destroyed";
      sandbox.updated_at = (/* @__PURE__ */ new Date()).toISOString();
      await store.writeSandbox(sandbox);
      return buildEnvelope({
        summary: `Destroyed disposable clone ${sandbox.sandbox_id}.`,
        data: [{ ...sandbox, driver_detail: result.detail }],
        source: "database"
      });
    }
  },
  {
    name: "inspect_sandbox_state",
    description: "Report ownership, target fingerprint, timestamps, retention, and restore eligibility for sandboxes and snapshots. Read-only; available without the mutation gate. Use before restore/destroy to get confirm_target fingerprint. Do NOT use for Drupal state API keys (\u2192 debug_state_system) or site health (\u2192 debug_runtime_health).",
    inputSchema: InspectSandboxStateSchema.shape,
    handler: async (args) => {
      const projectRoot = await resolveProjectRoot(args.project_root);
      const config = await loadSandboxConfig(projectRoot);
      const store = new SandboxStateStore(projectRoot, config.artifact_dir);
      const { sandboxes, snapshots } = await store.list();
      const decorateSnapshot = (s) => ({
        ...s,
        expired: isExpired(s.created_at, s.retention_days)
      });
      const decorateSandbox = (s) => ({
        ...s,
        expired: isExpired(s.created_at, s.retention_days),
        restore_eligible: s.status === "active" && snapshots.some((snap) => snap.target_fingerprint === s.target_fingerprint)
      });
      const filteredSandboxes = args.sandbox_id ? sandboxes.filter((s) => s.sandbox_id === args.sandbox_id) : sandboxes;
      return buildEnvelope({
        summary: `Sandbox state: ${filteredSandboxes.length} sandbox(es), ${snapshots.length} snapshot(s). enabled=${config.enabled}.`,
        data: [
          {
            enabled: config.enabled,
            artifact_dir: config.artifact_dir,
            allowed_targets: config.allowed_targets.map((t) => ({ id: t.id, class: t.class })),
            sandboxes: filteredSandboxes.map(decorateSandbox),
            snapshots: snapshots.map(decorateSnapshot)
          }
        ],
        source: "database"
      });
    }
  }
];

// servers/drupal-sandbox/src/index.ts
var currentDirectory = dirname(fileURLToPath(import.meta.url));
var manifest = parseManifest(
  JSON.parse(readFileSync(resolve5(currentDirectory, "../server.manifest.json"), "utf8"))
);
var server = createMcpServer({
  manifest,
  tools: sandboxTools
});
startServer(server).catch((error) => {
  console.error("[drupal-sandbox] Fatal startup error:", error);
  process.exit(1);
});
