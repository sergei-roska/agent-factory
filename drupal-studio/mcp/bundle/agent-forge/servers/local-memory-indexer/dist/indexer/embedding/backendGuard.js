import { IndexMetaRepo } from '../../storage/repositories/IndexMetaRepo.js';
import { readExistingChunksTable } from '../../storage/lancedb.js';
import { IndexerError, ErrorCode } from '../../errors/codes.js';
import { describeBackend, nominalVectorDim, resolveEmbedModelFor, } from './EmbeddingBackendFactory.js';
function descriptorFor(_backend = 'openrouter') {
    const model = resolveEmbedModelFor();
    const dim = nominalVectorDim(model);
    return dim === undefined ? { backend: 'openrouter', model } : { backend: 'openrouter', model, vector_dim: dim };
}
function describeExisting(facts) {
    if (facts.meta) {
        return `${facts.meta.embed_backend} / ${facts.meta.embed_model} / dim ${facts.meta.vector_dim} / ${facts.vectorCount} vectors`;
    }
    if (facts.legacyUnknownProvenance) {
        return `unknown backend (index predates provenance tracking) / dim ${facts.vectorDim ?? 'unknown'} / ${facts.vectorCount} vectors`;
    }
    return 'none';
}
export async function readExistingIndexFacts(db, projectPath) {
    const meta = new IndexMetaRepo(db).get(projectPath);
    const table = await readExistingChunksTable(projectPath);
    return {
        meta,
        vectorDim: meta?.vector_dim ?? table.vectorDim,
        vectorCount: table.rowCount,
        legacyUnknownProvenance: !meta && table.rowCount > 0,
    };
}
function mismatch(requested, facts, reason) {
    return new IndexerError(ErrorCode.BACKEND_INDEX_MISMATCH, `${reason} Existing index: ${describeExisting(facts)}. Requested: ${describeBackend(requested.model)}. ` +
        'Vector spaces from different embedding models are not comparable, so they cannot be mixed in one index. ' +
        'To switch backends, run delete_project_index for this project, ' +
        'then start_indexing.', {
        existing_backend: facts.meta?.embed_backend ?? (facts.legacyUnknownProvenance ? 'unknown' : null),
        existing_model: facts.meta?.embed_model ?? null,
        existing_vector_dim: facts.vectorDim ?? null,
        existing_vector_count: facts.vectorCount,
        requested_backend: requested.backend,
        requested_model: requested.model,
        requested_vector_dim: requested.vector_dim ?? null,
        recovery: 'delete_project_index',
    });
}
/**
 * Gates an embedding run against the index's existing provenance.
 *
 * OpenRouter is now the only and default backend - no confirmation is needed.
 * Throws BACKEND_INDEX_MISMATCH if the index was built with an incompatible backend
 * or dimension.
 */
export async function gateBackendAgainstIndex(db, projectPath) {
    const requested = descriptorFor('openrouter');
    const facts = await readExistingIndexFacts(db, projectPath);
    const existingBackend = facts.meta?.embed_backend;
    // Reject if index was built with a different backend (incompatible vector space).
    // 'gemini' and 'openrouter' are compatible if the model was google/gemini-embedding-2.
    const isCompatible = !existingBackend ||
        existingBackend === 'openrouter' ||
        existingBackend === 'gemini'; // legacy indexes built with Gemini backend
    if (!isCompatible) {
        throw mismatch(requested, facts, `Index was built with "${existingBackend}", not "openrouter".`);
    }
    // Legacy index: dimension check.
    if (facts.legacyUnknownProvenance) {
        const expected = requested.vector_dim;
        if (expected !== undefined && facts.vectorDim !== undefined && expected !== facts.vectorDim) {
            throw mismatch(requested, facts, `Existing index has ${facts.vectorDim}-dimensional vectors, incompatible with openrouter (${expected}).`);
        }
    }
    return { kind: 'ok', requested, existing: facts };
}
/**
 * Second, authoritative provenance check - run after preflight, once the real
 * model and vector dimension are known.
 */
export async function assertPreflightMatchesIndex(db, projectPath, actual) {
    const facts = await readExistingIndexFacts(db, projectPath);
    const requested = {
        backend: actual.backend,
        model: actual.model,
        vector_dim: actual.vectorDim,
    };
    // Authoritative dimension check: the table's own schema, whether or not
    // provenance was recorded, plus the recorded dimension when it exists.
    const indexDim = facts.meta?.vector_dim ?? (facts.vectorCount > 0 ? facts.vectorDim : undefined);
    if (indexDim !== undefined && indexDim !== actual.vectorDim) {
        throw mismatch(requested, facts, `Index holds ${indexDim}-dimensional vectors but "${actual.backend}" now produces ${actual.vectorDim}.`);
    }
    if (facts.meta && facts.meta.embed_model !== actual.model) {
        throw mismatch(requested, facts, `Index was built with model "${facts.meta.embed_model}" but this run would use "${actual.model}".`);
    }
}
/** Records which backend produced the vectors now in the index. */
export function recordIndexProvenance(db, projectPath, backend, model, vectorDim) {
    new IndexMetaRepo(db).upsert({
        project_path: projectPath,
        embed_backend: backend,
        embed_model: model,
        vector_dim: vectorDim,
    });
}
