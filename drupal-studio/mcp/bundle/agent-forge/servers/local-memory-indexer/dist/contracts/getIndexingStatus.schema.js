import { z } from 'zod';
export const getIndexingStatusInputShape = {
    run_id: z
        .string()
        .optional()
        .describe('Specific run_id from start_indexing.'),
    project_path: z.string().optional().describe('With run_id omitted: latest run for this project path.'),
};
export const GetIndexingStatusInputSchema = z.object(getIndexingStatusInputShape);
/** Plain JSON Schema for §4.3. */
export const GET_INDEXING_STATUS_JSON_SCHEMA = {
    type: 'object',
    properties: {
        run_id: { type: 'string', description: 'Specific run_id from start_indexing.' },
        project_path: { type: 'string', description: 'With run_id omitted: latest run for this project path.' },
    },
};
