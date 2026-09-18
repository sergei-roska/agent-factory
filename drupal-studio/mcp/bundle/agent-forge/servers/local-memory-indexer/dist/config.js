import { cpus, homedir } from 'node:os';
import { resolve } from 'node:path';
import { SCHEMA_VERSION, DEFAULT_ENRICH_MODEL, DEFAULT_MAX_FILE_SIZE_KB, DEFAULT_CHUNK_MAX_LINES, LOCK_TTL_MS, } from './constants.js';
import { resolveOpenRouterApiKey } from './indexer/embedding/openrouterApiKey.js';
/**
 * Default CPU budget for the discovery phase: a quarter of the logical CPUs,
 * i.e. half the physical cores on a hyperthreaded machine. Deliberately
 * conservative — see the field docs above.
 */
export function defaultCpuBudget() {
    return Math.max(2, Math.floor(cpus().length / 4));
}
export function getConfig() {
    return {
        dataRoot: resolve(process.env['LOCAL_VECTOR_SEARCH_DATA_ROOT'] ??
            `${homedir()}/.agent-forge/local-memory-search`),
        defaultProjectPath: resolve(process.env['LOCAL_VECTOR_SEARCH_DEFAULT_PROJECT'] ?? process.cwd()),
        openrouterBaseUrl: process.env['OPENROUTER_BASE_URL'] ?? 'https://openrouter.ai/api/v1',
        embedModel: process.env['EMBED_MODEL'],
        embedDimension: process.env['EMBED_DIMENSION'] ? Number(process.env['EMBED_DIMENSION']) : undefined,
        openrouterApiKey: resolveOpenRouterApiKey(),
        enrichModel: process.env['ENRICH_MODEL'] ?? DEFAULT_ENRICH_MODEL,
        maxFileSizeKb: Number(process.env['MAX_FILE_SIZE_KB'] ?? DEFAULT_MAX_FILE_SIZE_KB),
        chunkMaxLines: DEFAULT_CHUNK_MAX_LINES,
        lockTtlMs: LOCK_TTL_MS,
        schemaVersion: SCHEMA_VERSION,
        enrichConcurrency: Number(process.env['ENRICH_CONCURRENCY'] ?? 4),
        scanWorkers: Number(process.env['SCAN_WORKERS'] ?? defaultCpuBudget()),
        hashConcurrency: Number(process.env['HASH_CONCURRENCY'] ?? defaultCpuBudget()),
    };
}
