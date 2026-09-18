export class IndexMetaRepo {
    db;
    constructor(db) {
        this.db = db;
    }
    get(projectPath) {
        return this.db
            .prepare('SELECT * FROM index_meta WHERE project_path = ?')
            .get(projectPath);
    }
    /**
     * Records the backend that produced this index. Idempotent: re-recording the
     * same backend only bumps updated_at, so created_at keeps marking when the
     * current vector space was established.
     */
    upsert(meta) {
        const now = Date.now();
        this.db
            .prepare(`INSERT INTO index_meta (project_path, embed_backend, embed_model, vector_dim, created_at, updated_at)
         VALUES (@project_path, @embed_backend, @embed_model, @vector_dim, @now, @now)
         ON CONFLICT(project_path) DO UPDATE SET
          embed_backend = excluded.embed_backend,
          embed_model   = excluded.embed_model,
          vector_dim    = excluded.vector_dim,
          updated_at    = excluded.updated_at`)
            .run({ ...meta, now });
    }
    clear(projectPath) {
        this.db.prepare('DELETE FROM index_meta WHERE project_path = ?').run(projectPath);
    }
}
