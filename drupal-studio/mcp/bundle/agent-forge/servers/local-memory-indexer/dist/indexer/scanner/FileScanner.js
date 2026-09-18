import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { fileURLToPath } from 'node:url';
import { FilterRules } from './FilterRules.js';
/**
 * Fallback worker count when the caller passes none.
 *
 * A quarter of the logical CPUs, never the whole machine: each worker is a
 * thread doing recursive readdir + stat, and saturating every hyperthread is an
 * all-core burst that buys little (the work is syscall-bound) while being enough
 * to trip thermal shutdown on a constrained laptop. Kept local rather than read
 * from config so this file stays importable as a worker entry point.
 */
function defaultScanWorkers() {
    return Math.max(2, Math.floor(os.cpus().length / 4));
}
if (!isMainThread) {
    const { subtrees, projectRoot, maxFileSizeKb, includeGlobs, excludeGlobs } = workerData;
    const rules = new FilterRules(projectRoot, { maxFileSizeKb, includeGlobs, excludeGlobs });
    const results = [];
    function walk(dir) {
        let entries;
        try {
            entries = fs.readdirSync(dir, { withFileTypes: true });
        }
        catch {
            return;
        }
        for (const entry of entries) {
            const full = path.join(dir, entry.name);
            if (entry.isSymbolicLink())
                continue;
            if (entry.isDirectory()) {
                // Skip hidden dirs and common noise dirs early
                if (entry.name.startsWith('.') || entry.name === 'node_modules' || entry.name === '__pycache__')
                    continue;
                // Prune excluded / gitignored subtrees (dir-level rules only — never include_globs).
                if (rules.shouldSkipDir(full))
                    continue;
                walk(full);
            }
            else if (entry.isFile()) {
                let stat;
                try {
                    stat = fs.statSync(full, { bigint: true });
                }
                catch {
                    continue;
                }
                const size = Number(stat.size);
                if (rules.shouldSkip(full, size))
                    continue;
                const mtime_ns = stat.mtimeNs ?? BigInt(stat.mtimeMs) * 1000000n;
                results.push({ file_path: full, size_bytes: size, mtime_ns });
            }
        }
    }
    for (const subtreeRoot of subtrees) {
        walk(subtreeRoot);
    }
    parentPort.postMessage(results);
}
// ── Main-thread scanner ───────────────────────────────────────────────────────
export async function scanProject(projectRoot, opts = {}) {
    // Collect top-level subdirectories to shard across workers.
    let topEntries;
    try {
        topEntries = fs.readdirSync(projectRoot, { withFileTypes: true });
    }
    catch {
        return [];
    }
    const subtrees = [];
    const rules = new FilterRules(projectRoot, opts);
    for (const entry of topEntries) {
        if (!entry.isDirectory())
            continue;
        if (entry.name.startsWith('.') || entry.name === 'node_modules' || entry.name === '__pycache__')
            continue;
        const full = path.join(projectRoot, entry.name);
        // Prune excluded / gitignored top-level dirs (dir-level rules only — the
        // include allowlist gates files, never directories — see shouldSkipDir).
        if (rules.shouldSkipDir(full))
            continue;
        subtrees.push(full);
    }
    // Files directly in projectRoot are processed by a synthetic shard.
    const rootFiles = [];
    for (const entry of topEntries) {
        if (!entry.isFile())
            continue;
        const full = path.join(projectRoot, entry.name);
        let stat;
        try {
            stat = fs.statSync(full, { bigint: true });
        }
        catch {
            continue;
        }
        const size = Number(stat.size);
        if (rules.shouldSkip(full, size))
            continue;
        const mtime_ns = stat.mtimeNs ?? BigInt(stat.mtimeMs) * 1000000n;
        rootFiles.push({ file_path: full, size_bytes: size, mtime_ns });
    }
    if (subtrees.length === 0)
        return rootFiles;
    const workerCount = Math.min(opts.workerCount ?? defaultScanWorkers(), subtrees.length);
    const workerScript = fileURLToPath(import.meta.url);
    const workerInput = {
        projectRoot,
        maxFileSizeKb: opts.maxFileSizeKb ?? 512,
        includeGlobs: opts.includeGlobs,
        excludeGlobs: opts.excludeGlobs,
    };
    // Distribute subtrees across worker pool.
    const shards = Array.from({ length: workerCount }, () => []);
    subtrees.forEach((sub, i) => shards[i % workerCount].push(sub));
    const results = await Promise.all(shards.map((shard) => processShard(workerScript, shard, workerInput)));
    return [rootFiles, ...results].flat();
}
function processShard(workerScript, subtrees, base) {
    return new Promise((resolve, reject) => {
        if (subtrees.length === 0) {
            resolve([]);
            return;
        }
        const worker = new Worker(workerScript, {
            workerData: { ...base, subtrees },
        });
        worker.on('message', (files) => {
            resolve(files);
        });
        worker.on('error', reject);
        worker.on('exit', (code) => {
            if (code !== 0)
                reject(new Error(`Scanner worker exited with code ${code}`));
        });
    });
}
